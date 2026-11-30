"""Connection to the Postgres database (Neon) that stores chunks and vectors."""

import os

import psycopg
from dotenv import load_dotenv


def get_database_url() -> str:
    """Read DATABASE_URL from .env (or the environment). Fails loudly if missing."""
    load_dotenv()
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return url


def connect() -> psycopg.Connection:
    return psycopg.connect(get_database_url())


def check_database() -> dict[str, str]:
    """Prove the connection works: server version, and whether pgvector is available."""
    with connect() as conn:
        version = conn.execute("SHOW server_version").fetchone()[0]
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        vector_version = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()[0]
    return {"postgres": version, "pgvector": vector_version}


if __name__ == "__main__":
    print(check_database())
