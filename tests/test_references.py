import pytest

from cite_match.references import parse_references


@pytest.mark.parametrize(
    ("entry", "author", "second", "year"),
    [
        ("Smith, J. (2020). Title.", "smith", None, "2020"),
        ("Smith, J. A., & Lee, K. (2020a). Title.", "smith", "lee", "2020a"),
        ("Smith, J. and Lee, K., 2020. Title. Journal.", "smith", "lee", "2020"),
        ("van der Berg, A. (2019). Title.", "van der berg", None, "2019"),
        ("Müller-Lyer, F. (1889). Title.", "muller lyer", None, "1889"),
        ("World Health Organization. (2022). Title.", "world health organization", None, "2022"),
        ("Smith JA, Lee K. Title. Journal. 2020;5:1-9.", "smith", None, "2020"),
        ("Orwell, G. (2003). 1984 and after. Press.", "orwell", None, "2003"),
        ("Smith, J. (2020, March 4). Title.", "smith", None, "2020"),
        ("Smith, J. (n.d.). Title.", "smith", None, "n.d."),
    ],
)
def test_reads_author_and_year(entry, author, second, year):
    [reference] = parse_references([entry])
    assert (reference.author, reference.second_author, reference.year) == (author, second, year)


def test_ignores_years_inside_links():
    [reference] = parse_references(["Smith, J. Title. https://doi.org/10.1000/abc.2011.5"])
    assert reference.year is None
    assert reference.doi == "10.1000/abc.2011.5"


@pytest.mark.parametrize("label", ["[{}] ", "{}. ", "{}) "])
def test_reads_numbered_lists_with_wrapped_lines(label):
    lines = [label.format(1) + "First entry", "    wrapped.", "", label.format(2) + "Second."]
    assert [(r.number, r.text) for r in parse_references(lines)] == [
        (1, "First entry wrapped."),
        (2, "Second."),
    ]


def test_unnumbered_entries_are_numbered_by_position():
    assert [r.number for r in parse_references(["A, B. (2001). X.", "C, D. (2002). Y."])] == [1, 2]
