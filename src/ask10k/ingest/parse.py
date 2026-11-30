"""Parse a 10-K HTML filing into items and sections."""

import re

# "Item", a number, an optional letter, a dot, then the title.
HEADING_PATTERN = re.compile(r"^Item\s+\d+[A-Za-z]?\.\s+\S.*$")

def is_real_heading(line: str) -> bool:
    """True if the line is an Item heading, not a table-of-contents row.

    Table-of-contents rows are table cells joined with ' | ', e.g. 'Item 1A. | Risk Factors | 5'.
    Real headings never contain '|'. Short sections (e.g. 'Not applicable.') still count.
    """
    stripped = line.strip()
    return bool(HEADING_PATTERN.match(stripped)) and "|" not in stripped