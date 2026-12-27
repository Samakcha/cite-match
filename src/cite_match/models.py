"""The small data types the other modules pass around."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Reference:
    """One entry in the reference list."""

    text: str
    number: int  # the printed number, or the position in the list if it has none
    author: str | None  # first author, normalized for comparison
    second_author: str | None
    year: str | None  # may carry a letter: "2020a"
    doi: str | None


@dataclass(frozen=True)
class Citation:
    """One in-text citation. "[1, 3]" gives two of these."""

    label: str  # how it reads in the draft, e.g. "[3]" or "Smith et al., 2020"
    sentence: str
    paragraph: int  # index into Draft.paragraphs
    number: int | None = None  # set for numeric styles
    authors: str | None = None  # set for author-year styles
    year: str | None = None


@dataclass(frozen=True)
class Draft:
    paragraphs: list[str]
    reference_lines: list[str]


@dataclass(frozen=True)
class Problem:
    """A citation we could not tie to exactly one reference."""

    citation: str
    sentence: str
    hint: str = ""


@dataclass(frozen=True)
class Batch:
    """One paragraph plus only the references it cites, ready to paste into a claim checker."""

    paragraph: int
    text: str
    references_without_doi: list[str]


@dataclass
class Report:
    style: str  # "numeric" or "author-year"
    citation_count: int
    reference_count: int
    missing: list[Problem] = field(default_factory=list)
    ambiguous: list[Problem] = field(default_factory=list)
    uncited: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)
    batches: list[Batch] = field(default_factory=list)
