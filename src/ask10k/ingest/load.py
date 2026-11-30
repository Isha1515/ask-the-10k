"""Download, parse, chunk and store the latest 10-K for one or more companies.

Run from the project folder:
    uv run python -m ask10k.ingest.load AAPL
    uv run python -m ask10k.ingest.load            (all ten companies)
"""

import json
import sys

from ask10k.ingest.chunk import chunk_filing
from ask10k.ingest.download import COMPANIES, download_10k
from ask10k.ingest.parse import html_to_text
from ask10k.store import store_filing


def load_company(ticker: str) -> int:
    path = download_10k(ticker)  # uses the cache when the file is already there
    filing = json.loads((path.parent / "filing.json").read_text(encoding="utf-8"))
    text = html_to_text(path.read_text(encoding="utf-8", errors="replace"))
    chunks = chunk_filing(text)
    return store_filing(ticker, filing, chunks)


if __name__ == "__main__":
    tickers = sys.argv[1:] or list(COMPANIES)
    for ticker in tickers:
        count = load_company(ticker)
        print(f"{ticker}: stored {count} chunks")
