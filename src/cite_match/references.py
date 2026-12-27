"""Read the reference list into Reference objects."""

from __future__ import annotations

import re

from .document import split_blocks
from .models import Reference
from .names import YEAR, normalize

NUMBER_LABEL = re.compile(r"^\s*(?:\[(\d{1,3})\]|(\d{1,3})[.)])\s+")
DOI = re.compile(r"\b10\.\d{4,9}/\S+")
YEAR_IN_PARENTHESES = re.compile(rf"\(({YEAR})[^()]*\)")
ANY_YEAR = re.compile(rf"(?<![\w/.-])({YEAR})(?![\w/-])")
SURNAME_BEFORE_INITIALS = re.compile(r"([^\W\d_][^,.&()]*), (?:[^\W\d_]\.[ -]?)+")


def is_numbered(lines: list[str]) -> bool:
    filled = [line for line in lines if line.strip()]
    return bool(filled) and NUMBER_LABEL.match(filled[0]) is not None


def parse_references(lines: list[str]) -> list[Reference]:
    if not is_numbered(lines):
        return [_parse_entry(text, n) for n, text in enumerate(split_blocks("\n".join(lines)), start=1)]

    entries: list[tuple[int, str]] = []
    for line in lines:
        if label := NUMBER_LABEL.match(line):
            entries.append((int(label[1] or label[2]), line[label.end() :].strip()))
        elif line.strip():  # a long reference that wrapped onto the next line
            number, text = entries[-1]
            entries[-1] = (number, f"{text} {line.strip()}")
    return [_parse_entry(text, number) for number, text in entries]


def _parse_entry(text: str, number: int) -> Reference:
    doi = DOI.search(text)
    text_without_links = re.sub(r"https?://\S+", "", DOI.sub("", text))
    year = YEAR_IN_PARENTHESES.search(text_without_links) or ANY_YEAR.search(text_without_links)
    author, second_author = _parse_authors(text_without_links[: year.start()]) if year else (None, None)
    return Reference(
        text=text,
        number=number,
        author=author,
        second_author=second_author,
        year=year[1] if year else None,
        doi=doi[0].rstrip(".,;)]").lower() if doi else None,
    )


def _parse_authors(before_year: str) -> tuple[str | None, str | None]:
    """'Smith, J., & Lee, K. ' -> ('smith', 'lee'). Group authors have no comma and are kept whole."""
    first = before_year.split(",")[0]
    first = re.sub(r"\s+[A-Z]{1,3}\.?\s*$", "", first)  # "Smith JA" in Vancouver-style names
    surnames = SURNAME_BEFORE_INITIALS.findall(re.sub(r"\band\b", "&", before_year))
    second = normalize(surnames[1]) if len(surnames) > 1 else None
    return normalize(first) or None, second
