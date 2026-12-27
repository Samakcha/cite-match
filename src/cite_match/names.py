"""Compare author names the way a reader would: ignoring case, accents and punctuation."""

from __future__ import annotations

import re
import unicodedata

YEAR = r"(?:(?:1[6-9]|20)\d\d[a-z]?|n\.d\.)"


def normalize(name: str) -> str:
    """'Müller-Lyer,' and 'Muller Lyer' both become 'muller lyer'."""
    name = re.sub(r"\[.*?\]", "", name)  # "World Health Organization [WHO]"
    name = re.sub(r"['’]s\b", "", name)
    decomposed = unicodedata.normalize("NFKD", name)
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]|_", " ", without_accents.casefold()).split())


def acronym(name: str) -> str:
    """'world health organization' -> 'who'. Empty for single-word names."""
    words = [w for w in name.split() if w not in {"of", "for", "and", "the", "on", "in"}]
    return "".join(w[0] for w in words) if len(words) > 1 else ""


def split_authors(authors: str) -> tuple[str, str | None]:
    """First and second author of an in-text citation. 'Smith & Lee' -> ('smith', 'lee')."""
    without_et_al = re.sub(r",?\s*et al\.?", "", authors)
    parts = [normalize(p) for p in re.split(r",|&|\band\b", without_et_al)]
    parts = [p for p in parts if p]
    return (parts[0] if parts else ""), (parts[1] if len(parts) > 1 else None)
