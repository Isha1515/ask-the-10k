"""Parse a 10-K HTML filing into items and sections."""

import re
from html.parser import HTMLParser

# "Item", a number, an optional letter, a dot, then the title.
HEADING_PATTERN = re.compile(r"^Item\s+\d+[A-Za-z]?\.\s*\S.*$", re.IGNORECASE)

# The hidden block at the top of inline XBRL files holds machine data, not text for readers.
HIDDEN_XBRL_HEADER = re.compile(r"<ix:header>.*?</ix:header>", re.DOTALL | re.IGNORECASE)

PAGE_NUMBER = re.compile(r"\d+(-\d+)?")  # "6" or a range like "9-31"

BLOCK_TAGS = {"p", "div", "tr", "br", "h1", "h2", "h3", "h4", "li"}


def row_cells(line: str) -> list[str]:
    """Split a line written from a table row, e.g. ' | Item 1. | Business | 6', into its cells."""
    return [cell.strip() for cell in line.split("|") if cell.strip()]


def heading_text(line: str) -> str:
    """The line as one string, with table cells joined by spaces: 'Item 1. Business 6'."""
    return " ".join(row_cells(line))


PART_HEADING = re.compile(r"^PART\s+(I{1,3}|IV)$", re.IGNORECASE)


def part_name(line: str) -> str | None:
    """'PART III' -> 'Part III'. Returns None for any other line."""
    match = PART_HEADING.match(heading_text(line))
    return f"Part {match.group(1).upper()}" if match else None


def is_real_heading(line: str) -> bool:
    """True if the line is an Item heading, not a table-of-contents row.

    A table-of-contents row ends with a page number, e.g. 'Item 1. | Business | 6', so we reject
    rows whose last cell is a page number or a page range. Real headings don't end that way.
    """
    cells = row_cells(line)
    if not cells:
        return False
    if len(cells) > 1 and PAGE_NUMBER.fullmatch(cells[-1]):
        return False
    return bool(HEADING_PATTERN.match(" ".join(cells)))


class _TextExtractor(HTMLParser):
    """Collects the visible text of an HTML page: one line per row or paragraph."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip_depth = 0  # > 0 while inside <script> or <style>
        self.cell_depth = 0  # > 0 while inside a <td> or <th>

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style"):
            self.skip_depth += 1
        elif tag in ("td", "th"):
            self.cell_depth += 1
            self.parts.append(" | ")
        elif tag in BLOCK_TAGS:
            # Inside a cell, a line break would split the row, so use a space instead.
            self.parts.append(" " if self.cell_depth else "\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self.skip_depth:
            self.skip_depth -= 1
        elif tag in ("td", "th") and self.cell_depth:
            self.cell_depth -= 1

    def handle_data(self, data: str) -> None:
        # Line breaks inside the HTML source are formatting, not paragraphs. Only tags end lines.
        if not self.skip_depth:
            self.parts.append(data.replace("\n", " ").replace("\r", " "))


def html_to_text(html: str) -> str:
    """Turn a 10-K HTML filing into plain text: one paragraph per line, cells split by '|'."""
    html = HIDDEN_XBRL_HEADER.sub("", html)
    extractor = _TextExtractor()
    extractor.feed(html)
    text = "".join(extractor.parts)
    text = re.sub(r"[ \t\xa0]+", " ", text)  # collapse runs of spaces
    text = re.sub(r"\n\s*\n+", "\n", text)  # drop empty lines
    return text.strip()
