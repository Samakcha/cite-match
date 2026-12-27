import pytest

from cite_match.document import DraftError, split_draft, split_sentences


@pytest.mark.parametrize(
    "heading",
    [
        "References",
        "## References",
        "**References**",
        "REFERENCES:",
        "7. References",
        "Works Cited",
        "Bibliography",
    ],
)
def test_finds_the_reference_heading(heading):
    draft = split_draft(f"Body [1].\n\n{heading}\n\n[1] Entry.")
    assert draft.paragraphs == ["Body [1]."]
    assert draft.reference_lines == ["[1] Entry."]


def test_uses_the_last_heading_and_stops_at_the_next_section():
    text = "Contents\n\nReferences\n\nBody [1].\n\n## References\n\n[1] Entry.\n\n## Appendix\n\nMore text."
    assert split_draft(text).reference_lines == ["[1] Entry."]


def test_joins_wrapped_lines_only_when_blank_lines_separate_paragraphs():
    assert split_draft("One\nline.\n\nTwo.\n\nReferences\nX").paragraphs == ["One line.", "Two."]
    assert split_draft("One.\nTwo.\nReferences\nX").paragraphs == ["One.", "Two."]


@pytest.mark.parametrize("text", ["No list here [1].", "Body [1].\n\nReferences\n\n"])
def test_explains_an_unusable_draft(text):
    with pytest.raises(DraftError):
        split_draft(text)


def test_does_not_split_sentences_at_abbreviations():
    text = "Shown by Smith et al. Later work agreed. See e.g. Lee."
    assert split_sentences(text) == ["Shown by Smith et al. Later work agreed.", "See e.g. Lee."]
