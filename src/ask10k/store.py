"""Store chunks and their metadata in Postgres."""

import datetime as dt

import psycopg

from ask10k.db import connect
from ask10k.ingest.chunk import Chunk

CREATE_CHUNKS = """
CREATE TABLE IF NOT EXISTS chunks (
    id          BIGSERIAL PRIMARY KEY,
    ticker      TEXT NOT NULL,
    report_date DATE NOT NULL,
    fiscal_year INT  NOT NULL,
    accession   TEXT NOT NULL,
    part        TEXT,
    item        TEXT NOT NULL,
    title       TEXT NOT NULL,
    chunk_no    INT  NOT NULL,
    word_count  INT  NOT NULL,
    text        TEXT NOT NULL,
    UNIQUE (accession, item, chunk_no)
)
"""

# Tables created before part/fiscal_year existed get the new columns here. Safe to run every time.
ADD_COLUMNS = """
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS fiscal_year INT;
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS part TEXT;
"""

INSERT_CHUNK = """
INSERT INTO chunks
    (ticker, report_date, fiscal_year, accession, part, item, title, chunk_no, word_count, text)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def create_table(conn: psycopg.Connection) -> None:
    conn.execute(CREATE_CHUNKS)
    conn.execute(ADD_COLUMNS)


def replace_filing(
    conn: psycopg.Connection, ticker: str, filing: dict[str, str], chunks: list[Chunk]
) -> int:
    """Delete any old chunks for this filing, then insert the new ones. Safe to run twice."""
    report_date = dt.date.fromisoformat(filing["report_date"])
    conn.execute("DELETE FROM chunks WHERE accession = %s", (filing["accession"],))
    rows = [
        (
            ticker,
            report_date,
            report_date.year,  # fiscal year = year the period ends, true for our ten companies
            filing["accession"],
            c.part,
            c.item,
            c.title,
            c.number,
            len(c.text.split()),
            c.text,
        )
        for c in chunks
    ]
    conn.cursor().executemany(INSERT_CHUNK, rows)
    return len(rows)


def store_filing(ticker: str, filing: dict[str, str], chunks: list[Chunk]) -> int:
    """Write one filing's chunks in a single transaction: all of it or nothing."""
    with connect() as conn:
        create_table(conn)
        return replace_filing(conn, ticker, filing, chunks)
