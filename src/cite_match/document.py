"""Split a pasted draft into body paragraphs and reference-list lines."""

from __future__ import annotations

import re

from .models import Draft

REFERENCES_HEADING = re.compile(
    r"^[#* \t]*(?:\d+\.?[ \t]+)?"
    r"(?:references|reference list|bibliography|works cited|literature cited)[*: \t]*$",
    re.IGNORECASE | re.MULTILINE,
)
NEXT_HEADING = re.compile(
    r"^(?:#+\s+\S|appendix|supplementary|acknowledg|disclaimer|article metrics|summary$).*$",
    re.IGNORECASE | re.MULTILINE,
)

# Journal websites add these links to every reference, and they get copied along with it.
LINK_NAME = r"(?:doi|crossref|pubmed(?: abstract|/ncbi)?|pmc free article|google scholar|scilit|view article)"
LINKS_IN_BRACKETS = re.compile(rf"\[{LINK_NAME}\]", re.IGNORECASE)
LINKS_ONLY = re.compile(rf"(?:{LINK_NAME}|view reference in article|[ \t])+", re.IGNORECASE)
NUMBER_ONLY = re.compile(r"(\d{1,3})\.?")

# A sentence ends at . ! or ? followed by a capital, unless the dot belongs to an abbreviation.
SENTENCE_BREAK = re.compile(r"(?<=[.!?])(?<!et al\.)(?<!e\.g\.)(?<!i\.e\.)(?<!cf\.)(?<!vs\.)\s+(?=[A-Z])")


class DraftError(ValueError):
    """The draft cannot be checked. The message says what to fix."""


def split_draft(text: str) -> Draft:
    text = text.replace("\r\n", "\n").replace("\u00a0", " ")
    headings = list(REFERENCES_HEADING.finditer(text))
    if not headings:
        raise DraftError('No "References" or "Bibliography" heading found. Put one on its own line.')
    heading = headings[-1]  # a contents page may mention it earlier

    references = text[heading.end() :]
    if after := NEXT_HEADING.search(references):
        references = references[: after.start()]
    reference_lines = _tidy_reference_lines(references)
    if not reference_lines:
        raise DraftError("The reference list is empty.")

    paragraphs = [p for p in split_blocks(text[: heading.start()]) if not p.startswith("#")]
    return Draft(paragraphs=paragraphs, reference_lines=reference_lines)


def _tidy_reference_lines(references: str) -> list[str]:
    """Undo what copying from a journal website adds: link names, and numbers on a line of their own."""
    lines = [LINKS_IN_BRACKETS.sub("", line).rstrip() for line in references.strip().splitlines()]
    lines = [line for line in lines if not LINKS_ONLY.fullmatch(line)]
    if not lines or not NUMBER_ONLY.fullmatch(lines[0]):
        return lines

    joined: list[str] = []
    number = ""
    for line in filter(None, lines):
        if label := NUMBER_ONLY.fullmatch(line):
            number = f"{label[1]}. "
        else:
            joined.append(number + line)
            number = ""
    return joined


def split_blocks(text: str) -> list[str]:
    """Blank lines separate blocks. If there are none, every line is its own block."""
    text = text.strip()
    separator = r"\n\s*\n" if re.search(r"\n\s*\n", text) else r"\n"
    return [" ".join(block.split()) for block in re.split(separator, text) if block.strip()]


def split_sentences(paragraph: str) -> list[str]:
    return SENTENCE_BREAK.split(paragraph)
