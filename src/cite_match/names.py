"""Compare author names the way a reader would: ignoring case, accents and punctuation."""

from __future__ import annotations

import re
import unicodedata

YEAR = r"(?:(?:1[6-9]|20)\d\d[a-z]?|n\.d\.)"


def normalize(name: str) -> str:
    """'Müller-Lyer,' and 'Muller Lyer' both become 'muller lyer'."""
    name = re.sub(r"\[.*?\]", "", name)  # "World Health Organization [WHO]"
    name = re.sub(r"['’]s\b", "", name)
    name = re.sub(r",? Jr\b\.?", "", name)
    decomposed = unicodedata.normalize("NFKD", name)
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]|_", " ", without_accents.casefold()).split())


def starts_with_name(authors: str, name: str) -> bool:
    """Whether a reference's authors start with this name. 'smith j lee k' starts with 'smith'."""
    return bool(name) and f"{authors} ".startswith(f"{name} ")


def is_abbreviation_of(name: str, authors: str) -> bool:
    """Whether a name as printed, like 'WHO', abbreviates 'world health organization'."""
    words = [w for w in authors.split() if w not in {"of", "for", "and", "the", "on", "in"}]
    return name.isupper() and len(name) > 2 and "".join(w[0] for w in words).startswith(name.lower())


def contains_name(authors: str, name: str) -> bool:
    return f" {name} " in f" {authors} "


def split_authors(authors: str) -> tuple[str, str | None]:
    """First and second author of an in-text citation. 'Smith & Lee' -> ('smith', 'lee')."""
    without_et_al = re.sub(r",?\s*et\.? al\.?", "", authors)
    parts = [normalize(p) for p in re.split(r",|&|\band\b", without_et_al)]
    parts = [p for p in parts if p]
    return (parts[0] if parts else ""), (parts[1] if len(parts) > 1 else None)
