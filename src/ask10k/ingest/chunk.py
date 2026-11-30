"""Split a parsed 10-K into chunks ready for indexing."""

import re
from dataclasses import dataclass

from ask10k.ingest.parse import heading_text, is_real_heading

MAX_WORDS = 500  # words per chunk; roughly 650 tokens. We'll measure and adjust later.

ITEM_PARTS = re.compile(r"^Item\s+(\d+[A-Za-z]?)\.\s*(.*)$", re.IGNORECASE)


@dataclass
class Section:
    item: str  # e.g. "1A"
    title: str  # e.g. "Risk Factors"
    paragraphs: list[str]  # one entry per non-empty line of the section body


@dataclass
class Chunk:
    item: str
    title: str
    number: int  # position of this chunk within its section, starting at 0
    text: str


def split_sections(text: str) -> list[Section]:
    """Cut the filing into sections, one per real Item heading."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if is_real_heading(line)]

    sections = []
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        match = ITEM_PARTS.match(heading_text(lines[start]))
        paragraphs = [line.strip() for line in lines[start + 1 : end] if line.strip()]
        sections.append(Section(item=match.group(1), title=match.group(2), paragraphs=paragraphs))
    return sections


def chunk_section(section: Section, max_words: int = MAX_WORDS) -> list[str]:
    """Pack whole paragraphs into chunks of up to max_words words. Never cut a paragraph."""
    chunks: list[str] = []
    current: list[str] = []
    count = 0
    for paragraph in section.paragraphs:
        words = len(paragraph.split())
        if current and count + words > max_words:
            chunks.append("\n".join(current))
            current, count = [], 0
        current.append(paragraph)
        count += words
    if current:
        chunks.append("\n".join(current))
    return chunks


def chunk_filing(text: str, max_words: int = MAX_WORDS) -> list[Chunk]:
    chunks = []
    for section in split_sections(text):
        for number, body in enumerate(chunk_section(section, max_words)):
            chunks.append(Chunk(item=section.item, title=section.title, number=number, text=body))
    return chunks
