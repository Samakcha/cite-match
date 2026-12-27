import pytest

from cite_match.citations import find_author_year, find_numeric, find_round_numeric


@pytest.mark.parametrize(
    ("text", "numbers"),
    [
        ("Shown [1].", [1]),
        ("Shown [1, 3-5].", [1, 3, 4, 5]),
        ("Shown [2–4] and [7][8].", [2, 3, 4, 7, 8]),
        ("A [1](https://example.com) link.", []),
        ("Effect 20 (95% CI [12, 45]).", []),
        ("Scaled to [0.1, 0.9].", []),
        ("Pressure was 142 [130, 152] mmHg.", []),
        ("Reported in 2001 [1].", [1]),
        ("Not listed [12].", [12]),
    ],
)
def test_numeric(text, numbers):
    assert [c.number for c in find_numeric([text], set(range(1, 10)))] == numbers


def test_round_numeric_counts_only_listed_numbers():
    text = "Shown (1, 3-4) in 24 dogs (24)."
    assert [c.number for c in find_round_numeric([text], {1, 2, 3, 4})] == [1, 3, 4]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Shown (Smith, 2020).", [("Smith", "2020")]),
        ("Shown (Smith 2020).", [("Smith", "2020")]),
        ("Shown (Smith & Lee, 2020a, 2021).", [("Smith & Lee", "2020a"), ("Smith & Lee", "2021")]),
        ("Shown (see Smith, 2020; but see Lee et al., 2019).", [("Smith", "2020"), ("Lee et al.", "2019")]),
        ("Shown (Smith, 2020, p. 14).", [("Smith", "2020")]),
        ("Shown (e.g., van der Berg, 2019).", [("van der Berg", "2019")]),
        ("Shown (Smith et al., 2021a,b).", [("Smith et al.", "2021a"), ("Smith et al.", "2021b")]),
        ("Shown (Smith 1994, Lee et al. 2014).", [("Smith", "1994"), ("Lee et al.", "2014")]),
        ("Shown (rooks: Smith, 2020; for a general case Lee, 2019).", [("Smith", "2020"), ("Lee", "2019")]),
        ("Shown [Smith, 2020].", [("Smith", "2020")]),
        ("Finally, Smith (2020) agreed.", [("Smith", "2020")]),
        ("Smith (2020) agreed.", [("Smith", "2020")]),
        ("In Smith and Lee (2020, p. 3), it held.", [("Smith and Lee", "2020")]),
        (
            "According to Smith et al. (2019, 2020), yes.",
            [("Smith et al.", "2019"), ("Smith et al.", "2020")],
        ),
        ("Smith, Jones, and Lee (2020) agreed.", [("Smith, Jones, and Lee", "2020")]),
        ("Smith's (2020) view.", [("Smith", "2020")]),
        ("The World Health Organization (2022) said.", [("World Health Organization", "2022")]),
        ("Data from March (2020) and Table 3 (2020).", []),
        ("A drop (n = 20, 2020) in spring (2021).", []),
        ("It rose (from 2019 to 2020).", []),
        ("Funded by the Foundation (G201721).", []),
        ("Shown (Pernice‐Duca et. al., 2010).", [("Pernice‐Duca et. al.", "2010")]),
    ],
)
def test_author_year(text, expected):
    assert [(c.authors, c.year) for c in find_author_year([text])] == expected
