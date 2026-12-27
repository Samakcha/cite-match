"""Find in-text citations, in numeric styles ([1], [2-4]) and author-year styles (Smith, 2020)."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .document import split_sentences
from .models import Citation
from .names import YEAR

# ---- numeric -------------------------------------------------------------------------------------

BRACKETS = re.compile(r"\[(\d{1,3}(?:\s*[,;–-]\s*\d{1,3})*)\](?!\()")  # "[1](url)" is a Markdown link
CONFIDENCE_INTERVAL = re.compile(r"\bCI\W{0,3}$")  # "95% CI [12, 45]" is not a citation

# ---- author-year ---------------------------------------------------------------------------------

YEARS = rf"{YEAR}(?:\s*,\s*{YEAR})*"
PARENTHESES = re.compile(rf"\(([^()]*{YEAR}[^()]*)\)")
ONLY_YEARS = re.compile(rf"^\s*({YEARS})\s*(?:[,:]\s*(?:pp?\.|para\.|\d).*)?$")
AUTHORS_THEN_YEARS = re.compile(rf"^(?P<authors>[^\d]+?),?\s+(?P<years>{YEARS})(?![\w-])")
LEAD_IN = re.compile(
    r"^(?:but see|see also|see|e\.g\.|i\.e\.|cf\.|for example|for a review|reviewed in|as cited in)[,:\s]+",
    re.IGNORECASE,
)

CAPITAL = "A-ZÀ-ÖØ-ÞĀĂĄĆČĎĐĒĘĚĞĪİŁŃŇŌŐŘŚŞŠŤŪŮŰŹŻŽ"
PARTICLE = r"(?:van|von|de|der|den|del|della|di|da|la|le|al|el|bin|ten|ter)\s+"
NAME = rf"(?:{PARTICLE})*[{CAPITAL}][\w'’-]*"
JOIN = r"(?:,?\s+(?:and|&)\s+|,\s+|\s+(?:of|for|on)\s+(?:the\s+)?|\s+)"
AUTHORS_AT_END = re.compile(rf"(?<![\w'’-])({NAME}(?:{JOIN}{NAME})*(?:,?\s+et al\.?)?)\s*$")

# Capitalized words that can sit right before a year without being an author.
SENTENCE_STARTERS = re.compile(
    r"^(?:In|As|The|While|Although|However|Both|Since|Like|Unlike|After|Following|When|Whereas|Similarly|"
    r"Moreover|Furthermore|Additionally|Recently|Later|Thus|Then|Also|And|But|By|For|From|Here),?\s+"
)
NOT_AUTHORS = re.compile(
    r"^(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Spring|Summer|Autumn|Fall|Winter|Table|Figure|Fig|Version|Section|Chapter|Study|Since|In|The)\b"
)


def find_numeric(paragraphs: list[str]) -> list[Citation]:
    return [
        Citation(label=f"[{number}]", sentence=sentence, paragraph=index, number=number)
        for index, sentence in _sentences(paragraphs)
        for match in BRACKETS.finditer(sentence)
        if not CONFIDENCE_INTERVAL.search(sentence[: match.start()])
        for number in _expand(match[1])
    ]


def _expand(inside: str) -> list[int]:
    """'1, 3-5' -> [1, 3, 4, 5]"""
    numbers: list[int] = []
    for part in re.split(r"[,;]", inside):
        ends = [int(n) for n in re.split(r"[–-]", part)]
        numbers.extend(range(ends[0], ends[-1] + 1))
    return [n for n in numbers if n > 0]


def find_author_year(paragraphs: list[str]) -> list[Citation]:
    citations = []
    for index, sentence in _sentences(paragraphs):
        for match in PARENTHESES.finditer(sentence):
            if years := ONLY_YEARS.match(match[1]):  # narrative: Smith (2020)
                found = _authors_before(sentence[: match.start()])
                pairs = [(found, years[1])] if found else []
            else:  # parenthetical: (Smith, 2020; Lee, 2021)
                pairs = list(_pairs_inside(match[1]))
            for authors, years_text in pairs:
                for year in re.findall(YEAR, years_text):
                    citations.append(
                        Citation(
                            label=f"{authors}, {year}",
                            sentence=sentence,
                            paragraph=index,
                            authors=authors,
                            year=year,
                        )
                    )
    return citations


def _authors_before(text: str) -> str | None:
    match = AUTHORS_AT_END.search(text[-150:])
    if not match:
        return None
    authors = re.sub(r"['’]s?$", "", SENTENCE_STARTERS.sub("", match[1]))  # "Smith's (2020) view"
    return None if NOT_AUTHORS.match(authors) else authors


def _pairs_inside(inside: str) -> Iterator[tuple[str, str]]:
    for part in inside.split(";"):
        part = part.strip()
        while lead_in := LEAD_IN.match(part):
            part = part[lead_in.end() :]
        match = AUTHORS_THEN_YEARS.match(part)
        if match and re.match(NAME, part) and not NOT_AUTHORS.match(part):
            yield match["authors"].strip(), match["years"]


def _sentences(paragraphs: list[str]) -> Iterator[tuple[int, str]]:
    for index, paragraph in enumerate(paragraphs):
        for sentence in split_sentences(paragraph):
            yield index, sentence
