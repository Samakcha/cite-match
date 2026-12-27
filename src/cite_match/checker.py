"""Compare the in-text citations with the reference list, in both directions."""

from __future__ import annotations

from collections import defaultdict

from .citations import find_author_year, find_numeric, find_round_numeric
from .document import DraftError, split_draft
from .models import Batch, Citation, Problem, Reference, Report
from .names import contains_name, is_abbreviation_of, normalize, split_authors, starts_with_name
from .references import is_numbered, parse_references


def check_draft(text: str) -> Report:
    draft = split_draft(text)
    references = parse_references(draft.reference_lines)
    style, citations = _find_citations(draft.paragraphs, references, is_numbered(draft.reference_lines))
    report = Report(style=style, citation_count=len(citations), reference_count=len(references))

    cited: set[int] = set()  # indexes into `references`
    cited_in_paragraph: dict[int, set[int]] = defaultdict(set)
    seen_problems: set[tuple[str, str]] = set()

    matches_by_label: dict[str, list[int]] = {}  # the same source is often cited many times
    for citation in citations:
        if citation.label not in matches_by_label:
            matches_by_label[citation.label] = _match(citation, references)
        matches = matches_by_label[citation.label]
        cited.update(matches)  # an ambiguous citation still means its candidates are not "uncited"
        cited_in_paragraph[citation.paragraph].update(matches)
        if len(matches) == 1 or (citation.label, citation.sentence) in seen_problems:
            continue
        seen_problems.add((citation.label, citation.sentence))
        if matches:
            hint = "Could be: " + " | ".join(references[i].text for i in matches)
            report.ambiguous.append(Problem(citation.label, citation.sentence, hint))
        else:
            report.missing.append(Problem(citation.label, citation.sentence, _hint(citation, references)))

    for index, reference in enumerate(references):
        if style == "author-year" and not (reference.authors and reference.year):
            report.unreadable.append(reference.text)
        elif index not in cited:
            report.uncited.append(reference.text)

    report.duplicates = _duplicates(references)
    report.batches = [
        _batch(index, draft.paragraphs[index], [references[i] for i in sorted(found)], style)
        for index, found in sorted(cited_in_paragraph.items())
        if found
    ]
    return report


def _find_citations(
    paragraphs: list[str], references: list[Reference], numbered_list: bool
) -> tuple[str, list[Citation]]:
    """Pick the style the draft actually uses. Numbered lists sometimes go with author-year text."""
    listed = {r.number for r in references}
    author_year = find_author_year(paragraphs)
    numeric = find_numeric(paragraphs, listed)
    if numeric and (numbered_list or not author_year):
        return "numeric", numeric
    round_numeric = find_round_numeric(paragraphs, listed) if numbered_list else []
    cited = {c.number for c in round_numeric}
    if len(round_numeric) > len(author_year) and 2 * len(cited) >= len(listed):  # else stray numbers
        return "numeric", round_numeric
    if author_year:
        return "author-year", author_year
    raise DraftError(
        "No in-text citations found. Supported forms: [1], [2-4], (1, 2), (Smith, 2020), Smith (2020). "
        "Superscript numbers are not supported."
    )


def _match(citation: Citation, references: list[Reference]) -> list[int]:
    if citation.number is not None:
        return [i for i, r in enumerate(references) if r.number == citation.number]

    same_author = _same_author(citation, references)
    exact = [i for i in same_author if references[i].year == citation.year]
    # Some lists print "2016" twice where the text says 2016a and 2016b.
    return exact or [i for i in same_author if references[i].year == (citation.year or "")[:4]]


def _same_author(citation: Citation, references: list[Reference]) -> list[int]:
    first, second = split_authors(citation.authors or "")
    whole_name = normalize(citation.authors or "")  # group authors can contain "and"
    return [
        i
        for i, reference in enumerate(references)
        if reference.authors
        and (
            starts_with_name(reference.authors, whole_name)
            or is_abbreviation_of(citation.authors or "", reference.authors)
            or starts_with_name(reference.authors, first)
            and (second is None or contains_name(reference.authors, second))
        )
    ]


def _hint(citation: Citation, references: list[Reference]) -> str:
    if citation.number is not None:
        return f"The list has no reference {citation.number}."
    if near := _same_author(citation, references):
        return "Closest entry: " + " | ".join(references[i].text for i in near)
    return "No reference by this author."


def _duplicates(references: list[Reference]) -> list[str]:
    by_doi: dict[str, list[Reference]] = defaultdict(list)
    for reference in references:
        if reference.doi:
            by_doi[reference.doi].append(reference)
    return [
        f"{doi} is listed {len(same)} times: " + " | ".join(r.text for r in same)
        for doi, same in by_doi.items()
        if len(same) > 1
    ]


def _batch(index: int, paragraph: str, references: list[Reference], style: str) -> Batch:
    lines = [f"[{r.number}] {r.text}" if style == "numeric" else r.text for r in references]
    return Batch(
        paragraph=index + 1,
        text=f"Check the citations in this paragraph. {paragraph}\n\nReferences\n" + "\n".join(lines),
        references_without_doi=[r.text for r in references if not r.doi],
    )
