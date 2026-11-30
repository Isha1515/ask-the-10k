import os

import pytest

from ask10k.db import check_database


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL not set")
def test_database_has_pgvector():
    info = check_database()
    assert info["pgvector"]
