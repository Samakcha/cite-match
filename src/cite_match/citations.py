"""Find in-text citations, in numeric styles ([1], [2-4]) and author-year styles (Smith, 2020)."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .document import split_sentences
from .models import Citation
from .names import YEAR

# ---- numeric -------------------------------------------------------------------------------------

DASH = "‐‑–−-"
NUMBERS = rf"(\d{{1,3}}(?:\s*[,;{DASH}]\s*\d{{1,3}})*)"
BRACKETS = re.compile(rf"\[{NUMBERS}\](?!\()")  # "[1](url)" is a Markdown link
ROUND_BRACKETS = re.compile(rf"\({NUMBERS}\)")
NUMBER_BEFORE = re.compile(r"\d\s*$")  # "142 [130, 152]" is a range of values
CONFIDENCE_INTERVAL = re.compile(r"\bCI\W{0,3}$")  # "95% CI [12, 45]" is not a citation

# ---- author-year ---------------------------------------------------------------------------------

LETTERS = r"(?:\s*,\s*[a-z]\b(?!\.))*"  # "2021a,b"
YEARS = rf"(?<![\w.]){YEAR}{LETTERS}(?:\s*,\s*{YEAR}{LETTERS})*(?![\w-])"
BRACKETED = re.compile(rf"[(\[]([^()\[\]]*{YEAR}[^()\[\]]*)[)\]]")
ONLY_YEARS = re.compile(rf"^\s*({YEARS})\s*(?:[,:]\s*(?:pp?\.|para\.|\d).*)?$")
ABBREVIATION = re.compile(r"\s*(?:\([A-Z]{2,}\)|\[[A-Z]{2,}\])")  # "World Health Organization [WHO]"

CAPITAL = "A-ZÀ-ÖØ-ÞĀĂĄĆČĎĐĒĘĚĞĪİŁŃŇŌŐŘŚŞŠŤŪŮŰŹŻŽ"
PARTICLE = r"(?:van|von|de|der|den|del|della|di|da|la|le|al|el|bin|ten|ter)\s+"
NAME = rf"(?:{PARTICLE})*[{CAPITAL}][\w'’‐‑-]*"
JOIN = r"(?:,?\s+(?:and|&)\s+|,\s+|\s+(?:of|for|on)\s+(?:the\s+)?|\s+)"
AUTHORS_AT_END = re.compile(rf"(?<![\w'’‐‑-])({NAME}(?:{JOIN}{NAME})*(?:,?\s+et\.? al\.?)?)[.,]?\s*$")

# Capitalized words that can sit right before a year without being an author.
SENTENCE_STARTERS = re.compile(
    r"^(?:In|As|The|While|Although|However|Both|Since|Like|Unlike|After|Following|When|Whereas|Similarly|"
    r"Moreover|Furthermore|Additionally|Recently|Later|Thus|Then|Also|And|But|By|For|From|Here|Finally|"
    r"Conversely|Specifically|Notably|Consequently|Previously|Subsequently|Interestingly|Importantly|Indeed|"
    r"Therefore|Hence|Nevertheless|Nonetheless|Overall|Firstly|Secondly|Thirdly|First|Second|Third|Lastly),?\s+"
)
NOT_AUTHORS = re.compile(
    r"^(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Spring|Summer|Autumn|Fall|Winter|Table|Figure|Fig|Version|Section|Chapter|Study|Since|In|The)\b"
)


def find_numeric(paragraphs: list[str], listed: set[int]) -> list[Citation]:
    """Citations like [1] or [2-4]. `listed` holds the numbers in the reference list."""
    citations = []
    for index, sentence in _sentences(paragraphs):
        for match in BRACKETS.finditer(sentence):
            before, numbers = sentence[: match.start()], _expand(match[1])
            is_value_range = NUMBER_BEFORE.search(before) and not listed >= set(numbers)
            if CONFIDENCE_INTERVAL.search(before) or is_value_range:
                continue
            citations += [Citation(f"[{n}]", sentence, index, number=n) for n in numbers]
    return citations


def find_round_numeric(paragraphs: list[str], listed: set[int]) -> list[Citation]:
    """Citations like (1) or (2-4). Round brackets hold other numbers too, so only listed ones count."""
    return [
        Citation(f"({number})", sentence, index, number=number)
        for index, sentence in _sentences(paragraphs)
        for match in ROUND_BRACKETS.finditer(sentence)
        if listed >= set(numbers := _expand(match[1]))
        for number in numbers
    ]


def _expand(inside: str) -> list[int]:
    """'1, 3-5' -> [1, 3, 4, 5]"""
    numbers: list[int] = []
    for part in re.split(r"[,;]", inside):
        ends = [int(n) for n in re.split(f"[{DASH}]", part)]
        numbers.extend(range(ends[0], ends[-1] + 1))
    return [n for n in numbers if n > 0]


def find_author_year(paragraphs: list[str]) -> list[Citation]:
    return [
        Citation(f"{authors}, {year}", sentence, index, authors=authors, year=year)
        for index, sentence in _sentences(paragraphs)
        for authors, years in _authors_and_years(ABBREVIATION.sub("", sentence))
        for year in _expand_years(years)
    ]


def _authors_and_years(sentence: str) -> Iterator[tuple[str, str]]:
    for bracketed in BRACKETED.finditer(sentence):
        inside = bracketed[1]
        if years := ONLY_YEARS.match(inside):  # narrative: Smith (2020)
            if authors := _authors_before(sentence[: bracketed.start()]):
                yield authors, years[1]
            continue
        start = 0  # parenthetical: (see Smith, 2020; Lee, 2021)
        for years in re.finditer(YEARS, inside):
            if authors := _authors_before(inside[start : years.start()]):
                yield authors, years[0]
            start = years.end()


def _authors_before(text: str) -> str | None:
    match = AUTHORS_AT_END.search(text[-150:])
    if not match:
        return None
    authors = re.sub(r"['’]s?$", "", SENTENCE_STARTERS.sub("", match[1]))  # "Smith's (2020) view"
    return None if NOT_AUTHORS.match(authors) else authors


def _expand_years(years: str) -> list[str]:
    """'2019, 2021a,b' -> ['2019', '2021a', '2021b']"""
    expanded: list[str] = []
    for item in re.findall(rf"{YEAR}|\b[a-z]\b", years):
        expanded.append(expanded[-1][:4] + item if len(item) == 1 else item)
    return expanded


def _sentences(paragraphs: list[str]) -> Iterator[tuple[int, str]]:
    for index, paragraph in enumerate(paragraphs):
        for sentence in split_sentences(paragraph):
            yield index, sentence
