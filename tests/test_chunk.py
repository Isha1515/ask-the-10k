"""Chunks must always fit the embedding model's token limit."""

from ask10k.ingest.chunk import MAX_TOKENS, count_tokens, split_to_token_limit


def test_short_text_is_not_split():
    text = "Net sales increased 8% compared with the prior year."
    assert split_to_token_limit(text) == [text]


def test_long_table_is_split_under_limit_and_keeps_rows():
    rows = [f"| Product {i} | {i * 1000:,} | {i * 3:.1f}% |" for i in range(400)]
    text = "\n".join(rows)
    assert count_tokens(text) > MAX_TOKENS  # the test is meaningful only if it starts too long

    pieces = split_to_token_limit(text)

    assert len(pieces) > 1
    assert all(count_tokens(p) <= MAX_TOKENS for p in pieces)
    # Splitting at line breaks means no table row is cut in half.
    assert [row for p in pieces for row in p.split("\n")] == rows


def test_single_long_line_is_split_by_words():
    text = " ".join(["revenue"] * 900)
    pieces = split_to_token_limit(text)
    assert len(pieces) > 1
    assert all(count_tokens(p) <= MAX_TOKENS for p in pieces)
    assert " ".join(pieces).split() == text.split()
