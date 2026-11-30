"""Split a parsed 10-K into chunks ready for indexing."""

import re
from dataclasses import dataclass
from functools import lru_cache

from transformers import AutoTokenizer

from ask10k.ingest.parse import heading_text, is_real_heading, part_name

EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # must match index/vectors.py

# Words per chunk. bge-small reads at most 512 tokens, and filings average ~1.5 tokens per word
# (numbers and tables use more). 300 words keeps almost every chunk under the limit.
MAX_WORDS = 300

# Hard limit in tokens, with a margin under the model's 512 (it also adds [CLS] and [SEP]).
# Word counts can't guarantee this because tables use many tokens per word, so chunks over
# this limit get split again (see split_to_token_limit).
MAX_TOKENS = 500

ITEM_PARTS = re.compile(r"^Item\s+(\d+[A-Za-z]?)\.\s*(.*)$", re.IGNORECASE)

# The SEC defines which items belong to which part of the 10-K. This is more reliable than
# reading 'PART' lines from the text, because some filings repeat them as page headers.
ITEM_TO_PART = {
    **dict.fromkeys(["1", "1A", "1B", "1C", "2", "3", "4"], "Part I"),
    **dict.fromkeys(["5", "6", "7", "7A", "8", "9", "9A", "9B", "9C"], "Part II"),
    **dict.fromkeys(["10", "11", "12", "13", "14"], "Part III"),
    **dict.fromkeys(["15", "16"], "Part IV"),
}


@dataclass
class Section:
    part: str | None  # e.g. "Part II", or None if no part divider came before this item
    item: str  # e.g. "1A"
    title: str  # e.g. "Risk Factors"
    paragraphs: list[str]  # one entry per non-empty line of the section body


@dataclass
class Chunk:
    part: str | None
    item: str
    title: str
    number: int  # position of this chunk within its section, starting at 0
    text: str


def split_sections(text: str) -> list[Section]:
    """Cut the filing into sections, one per real Item heading.

    A section runs until the next item heading. 'PART' lines in the text are dropped, because
    they also appear as page headers. Each section's part comes from ITEM_TO_PART.
    """
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if is_real_heading(line)]

    sections = []
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        match = ITEM_PARTS.match(heading_text(lines[start]))
        item = match.group(1).upper()
        paragraphs = [
            line.strip()
            for line in lines[start + 1 : end]
            if line.strip() and part_name(line) is None
        ]
        sections.append(
            Section(
                part=ITEM_TO_PART.get(item),
                item=item,
                title=match.group(2),
                paragraphs=paragraphs,
            )
        )
    return sections


def split_long_paragraph(paragraph: str, max_words: int) -> list[str]:
    """Break one over-long paragraph at sentence ends, so each piece is at most max_words."""
    pieces: list[str] = []
    current: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
        if current and len(" ".join(current + [sentence]).split()) > max_words:
            pieces.append(" ".join(current))
            current = []
        current.append(sentence)
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_section(section: Section, max_words: int = MAX_WORDS) -> list[str]:
    """Pack whole paragraphs into chunks of up to max_words words.

    Paragraphs are never cut, except a paragraph longer than max_words, which is split at
    sentence ends first.
    """
    pieces: list[str] = []
    for paragraph in section.paragraphs:
        if len(paragraph.split()) > max_words:
            pieces.extend(split_long_paragraph(paragraph, max_words))
        else:
            pieces.append(paragraph)

    chunks: list[str] = []
    current: list[str] = []
    count = 0
    for paragraph in pieces:
        words = len(paragraph.split())
        if current and count + words > max_words:
            chunks.append("\n".join(current))
            current, count = [], 0
        current.append(paragraph)
        count += words
    if current:
        chunks.append("\n".join(current))
    return chunks


@lru_cache(maxsize=1)
def _tokenizer():
    return AutoTokenizer.from_pretrained(EMBED_MODEL)


def count_tokens(text: str) -> int:
    return len(_tokenizer()(text)["input_ids"])


def split_to_token_limit(text: str, max_tokens: int = MAX_TOKENS) -> list[str]:
    """Split a chunk in half, again and again, until every piece fits max_tokens.

    Splits at a line break when there is one (table rows and paragraphs stay whole), otherwise
    at the middle word. Each split makes both halves smaller, so this always ends.
    """
    if count_tokens(text) <= max_tokens:
        return [text]
    lines = text.split("\n")
    if len(lines) > 1:
        mid = len(lines) // 2
        halves = ["\n".join(lines[:mid]), "\n".join(lines[mid:])]
    else:
        words = text.split()
        mid = len(words) // 2
        halves = [" ".join(words[:mid]), " ".join(words[mid:])]
    return [piece for half in halves for piece in split_to_token_limit(half, max_tokens)]


def chunk_filing(text: str, max_words: int = MAX_WORDS) -> list[Chunk]:
    chunks = []
    for section in split_sections(text):
        bodies = [
            piece
            for body in chunk_section(section, max_words)
            for piece in split_to_token_limit(body)
        ]
        for number, body in enumerate(bodies):
            chunks.append(
                Chunk(
                    part=section.part,
                    item=section.item,
                    title=section.title,
                    number=number,
                    text=body,
                )
            )
    return chunks
