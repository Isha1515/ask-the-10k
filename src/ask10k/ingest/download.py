"""Download the latest 10-K filing for each company from SEC EDGAR.

Rules we follow (from CLAUDE.md and SEC's fair-access policy):
- every request carries a User-Agent with our name and email (SEC_USER_AGENT in .env);
- at most ~9 requests per second (we wait 0.12 s between requests);
- every file is cached under data/raw/ so we never download it twice.
"""

import json
import os
import time
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
MIN_INTERVAL_S = 0.12  # 1 / 0.12 = ~8.3 requests per second, under SEC's limit of 10

# Ticker -> (company name, SEC CIK). The CIK is the SEC ID for a company; URLs pad it to 10 digits.
COMPANIES: dict[str, tuple[str, int]] = {
    "AAPL": ("Apple", 320193),
    "MSFT": ("Microsoft", 789019),
    "NVDA": ("NVIDIA", 1045810),
    "AMZN": ("Amazon", 1018724),
    "GOOGL": ("Alphabet", 1652044),
    "META": ("Meta", 1326801),
    "TSLA": ("Tesla", 1318605),
    "NFLX": ("Netflix", 1065280),
    "KO": ("Coca-Cola", 21344),
    "JPM": ("JPMorgan Chase", 19617),
}

_last_request_at = 0.0


def _user_agent() -> str:
    load_dotenv()
    agent = os.getenv("SEC_USER_AGENT")
    if not agent:
        raise RuntimeError("SEC_USER_AGENT is not set in .env")
    return agent


def sec_get(url: str) -> bytes:
    """GET a SEC URL politely: identify ourselves and wait between requests."""
    global _last_request_at
    wait = MIN_INTERVAL_S - (time.monotonic() - _last_request_at)
    if wait > 0:
        time.sleep(wait)
    request = urllib.request.Request(url, headers={"User-Agent": _user_agent()})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    _last_request_at = time.monotonic()
    return body


def latest_10k(cik: int) -> dict[str, str]:
    """Find the most recent original 10-K (not 10-K/A) in the company's filing history."""
    url = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
    recent = json.loads(sec_get(url))["filings"]["recent"]
    for i, form in enumerate(recent["form"]):
        if form == "10-K":
            return {
                "accession": recent["accessionNumber"][i],
                "primary_document": recent["primaryDocument"][i],
                "filing_date": recent["filingDate"][i],
                "report_date": recent["reportDate"][i],
            }
    raise RuntimeError(f"No 10-K found for CIK {cik}")


def download_10k(ticker: str) -> Path:
    """Return the local path of the company's latest 10-K, downloading it only if not cached."""
    _, cik = COMPANIES[ticker]
    filing = latest_10k(cik)
    accession_folder = filing["accession"].replace("-", "")
    target = RAW_DIR / "sec" / ticker / filing["accession"] / filing["primary_document"]
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    url = (
        f"https://www.sec.gov/Archives/edgar/data/{cik}/"
        f"{accession_folder}/{filing['primary_document']}"
    )
    target.write_bytes(sec_get(url))
    # Save the filing metadata next to the document, so later steps know the fiscal year.
    (target.parent / "filing.json").write_text(json.dumps({"ticker": ticker, **filing}, indent=2))
    return target


if __name__ == "__main__":
    import sys

    tickers = sys.argv[1:] or list(COMPANIES)
    for t in tickers:
        path = download_10k(t)
        print(f"{t}: {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size / 1e6:.1f} MB)")
