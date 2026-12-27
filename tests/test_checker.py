from pathlib import Path

import pytest

from cite_match.checker import check_draft
from cite_match.document import DraftError

EXAMPLES = Path(__file__).parent.parent / "examples"


def check(body: str, *references: str):
    return check_draft(f"{body}\n\nReferences\n\n" + "\n\n".join(references))


def labels(problems):
    return [p.citation for p in problems]


def test_author_year_example_finds_every_planted_error():
    report = check_draft((EXAMPLES / "draft_author_year.md").read_text())
    assert labels(report.missing) == ["Brandt, 2021", "Okafor & Lindqvist, 2019"]
    assert [r.split(",")[0] for r in report.uncited] == ["Pereira"]
    assert not (report.ambiguous or report.duplicates or report.unreadable)


def test_numeric_example_finds_every_planted_error():
    report = check_draft((EXAMPLES / "draft_numeric.md").read_text())
    assert labels(report.missing) == ["[6]"]
    assert [r.split(",")[0] for r in report.uncited] == ["Dimitrov"]
    assert len(report.duplicates) == 1


def test_wrong_year_points_to_the_closest_entry():
    report = check("Shown (Smith, 2021).", "Smith, J. (2020). Title.")
    assert report.missing[0].hint == "Closest entry: Smith, J. (2020). Title."
    assert report.uncited == ["Smith, J. (2020). Title."]


def test_same_author_and_year_is_ambiguous_until_the_second_author_settles_it():
    references = ["Smith, J., & Lee, K. (2020). A.", "Smith, J., & Jones, P. (2020). B."]
    assert labels(check("Shown (Smith et al., 2020).", *references).ambiguous) == ["Smith et al., 2020"]

    settled = check("Shown (Smith & Lee, 2020).", *references)
    assert not settled.ambiguous
    assert settled.uncited == ["Smith, J., & Jones, P. (2020). B."]


def test_different_second_author_is_not_a_match():
    assert labels(check("Shown (Smith & Lee, 2020).", "Smith, J., & Jones, P. (2020). B.").missing)


@pytest.mark.parametrize(
    ("citation", "reference"),
    [
        ("(Muller, 2017)", "Müller, A. (2017). T."),
        ("(WHO, 2022)", "World Health Organization. (2022). T."),
        ("(World Health Organization [WHO], 2022)", "World Health Organization. (2022). T."),
        (
            "(Centers for Disease Control and Prevention, 2021)",
            "Centers for Disease Control and Prevention. (2021). T.",
        ),
    ],
)
def test_names_that_are_written_differently_still_match(citation, reference):
    report = check(f"Shown {citation}.", reference)
    assert not report.missing and not report.uncited


def test_author_year_text_with_a_numbered_list():
    report = check("Shown (Smith, 2020).", "1. Smith, J. (2020). T.")
    assert report.style == "author-year"
    assert not report.missing and not report.uncited


def test_entry_without_a_year_is_unreadable_not_uncited():
    report = check("Shown (Smith, 2020).", "Smith, J. (2020). T.", "Lee, K. Some website.")
    assert report.unreadable == ["Lee, K. Some website."]
    assert report.uncited == []


def test_batch_holds_only_the_references_its_paragraph_cites():
    report = check("One [1].\n\nTwo [2].", "[1] A, B. (2001). X. 10.1000/x\n[2] C, D. (2002). Y.")
    first, second = report.batches
    assert first.text.endswith("One [1].\n\nReferences\n[1] A, B. (2001). X. 10.1000/x")
    assert first.references_without_doi == []
    assert second.references_without_doi == ["C, D. (2002). Y."]


def test_draft_without_citations_is_explained():
    with pytest.raises(DraftError, match="No in-text citations"):
        check("Nothing cited here.", "Smith, J. (2020). T.")
