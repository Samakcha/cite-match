# cite-match

Paste a draft with its reference list. `cite-match` finds every citation that has no reference and every
reference that is never cited, then packs each paragraph with just the references it cites.

```text
Cited but not in the list (2)
  Brandt, 2021               No reference by this author.
  Okafor & Lindqvist, 2019   Closest entry: Okafor, C., & Lindqvist, E. (2018). ...
In the list but never cited (1)
  Pereira, S. (2015). Dreaming and creativity. ...
```

## Why

AnswerThis's own guide to citation checkers lists
[five ways a citation can fail](https://answerthis.io/blog/ai-citation-checker-for-research-papers). Its public
pages describe checks for four: existence, details, retractions and claim support. The fifth is consistency: a
source cited in the text but missing from the list, or listed but never cited. The guide sends readers to
another tool for that.

The claim-support check, *Check my citations*, also asks for
[a paragraph with its references pasted in](https://answerthis.io/guide/steps-to-check-your-citations-using-answerthis).
For a whole draft, someone has to pick out the right references for every paragraph by hand.

This project covers both steps. It was built from public pages only (read on 27 December 2026), without access
to the app, so some of it may already exist there.

## Run it

Needs Python 3.10 or newer.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn cite_match.api:app     # open http://127.0.0.1:8000
pytest
```

Paste [examples/draft_author_year.md](examples/draft_author_year.md) to see it work. The example drafts and their
references are made up, with errors planted on purpose.

The API is one endpoint: `POST /api/check` with `{"text": "..."}` returns the report as JSON. A draft that
cannot be checked returns 422 with the reason.

## How it works

```text
draft -> document.py -> references.py -> checker.py -> Report -> api.py -> index.html
                    \-> citations.py  -/     (names.py compares author names)
```

| File            | Job                                                                         |
| --------------- | --------------------------------------------------------------------------- |
| `document.py`   | Splits the draft into paragraphs, sentences and a tidied reference list.    |
| `references.py` | Reads number, authors, year and DOI from each reference.                    |
| `citations.py`  | Finds citations: `[1]`, `[2-4]`, `(1, 2)`, `(Smith, 2020)`, `Smith (2020)`. |
| `names.py`      | Compares names, ignoring case and accents. Knows WHO = World Health Organization. |
| `checker.py`    | Matches both directions, adds hints, and builds the per-paragraph batches.  |
| `api.py`        | The endpoint and the demo page.                                             |

Design choices:

- **No LLM.** Matching a citation to a list has one right answer, so plain rules are faster, free and give the
  same result every time. It leaves the LLM for the question that needs one: does the paper support the claim?
- **It says when it is unsure.** Two possible references is "ambiguous", and an entry it cannot read is
  "could not read". Neither is reported as an error in the draft.
- **Hints, not just flags.** A wrong year is the likeliest typo, so a missing citation shows the closest entry
  by the same author.

## Accuracy on published papers

I tested it on open-access papers from PubMed Central, whose XML records which reference each citation points
to. Half the papers were used to find and fix bugs. These results are from the other half, which was not used
for tuning:

| Citation style          | Papers | Cited references it matched |
| ----------------------- | ------ | --------------------------- |
| `[1]`                   | 382    | 20,714 of 20,886 (99.2%)    |
| `(1)`                   | 65     | 3,144 of 3,187 (98.7%)      |
| `(Smith, 2020)`         | 124    | 7,436 of 7,729 (96.2%)      |

Two of the 65 `(1)` papers were rejected as unreadable, and their references are not in the counts.

In the author-year papers it flagged 309 of 11,926 citations as missing from the list. I read 45 of those:
about a third were false alarms, mostly species names such as "Kirby, 1837" or an extra word caught before the
author. Treat a flag as something to look at, not a verdict.

That text was rebuilt from the XML. I also copied five papers straight from the Frontiers (2), MDPI, PLOS and
PubMed Central websites: every reference was matched and nothing was wrongly flagged as missing. Other sites
and PDFs may lay out their lists differently.

## Limits

- Text and Markdown only. PDF and Word files need a text-extraction step first.
- No superscript numbers, footnote styles (Chicago notes) or author-page styles (MLA).
- In `(1)` style, a number that is not in the list is ignored rather than flagged, because round brackets hold
  many other numbers.

## License

MIT
