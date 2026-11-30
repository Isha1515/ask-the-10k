"""Load .env before any test runs, so DATABASE_URL is visible to skip checks."""

from dotenv import load_dotenv

load_dotenv()
