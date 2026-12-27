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
    r"^(?:#+\s+\S|(?:appendix|supplementary|acknowledg)).*$",
    re.IGNORECASE | re.MULTILINE,
)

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
    if not references.strip():
        raise DraftError("The reference list is empty.")

    paragraphs = [p for p in split_blocks(text[: heading.start()]) if not p.startswith("#")]
    return Draft(paragraphs=paragraphs, reference_lines=references.strip().splitlines())


def split_blocks(text: str) -> list[str]:
    """Blank lines separate blocks. If there are none, every line is its own block."""
    text = text.strip()
    separator = r"\n\s*\n" if re.search(r"\n\s*\n", text) else r"\n"
    return [" ".join(block.split()) for block in re.split(separator, text) if block.strip()]


def split_sentences(paragraph: str) -> list[str]:
    return SENTENCE_BREAK.split(paragraph)
