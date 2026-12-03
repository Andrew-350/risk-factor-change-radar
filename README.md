# Risk Factor Change Radar

Annual-report redlines can be long without being useful. This project tests a more practical question: can specific risk language surface the edits an insurance analyst should open first?

![Comparison of edit-size ranking and specific-risk-language ranking](results/ranking-comparison.png)

## Why this is useful

Sorting disclosure changes by word count rewards large rewrites, including routine cleanup and broad wording changes. Analysts care more about edits that identify a loss mechanism, technology, counterparty, market, or event that can be investigated. A better shortlist reduces reading time while preserving links to the original filings.

## What the project found

Across Travelers' and Allstate's FY2023–FY2024 risk factors:

- **10 of 10** edits prioritized by specific risk language gave the reviewer a concrete reason to follow up;
- **8 of 10** edits ranked only by redline size met the same standard; and
- eight edits appeared in both top-ten lists.

The relevance ranking promoted Travelers' emerging-claims language and Allstate's run-off reinsurance counterparty language. A large Allstate rewrite about disruptive events ranked highly by size but mostly removed COVID-specific detail and broadened existing language.

This is a same-sample result, not a claim that the rule will generalize unchanged. Its value is the transparent workflow and the more decision-oriented review queue.

## What I built

The Python pipeline segments Item 1A into heading-led factors, aligns each insurer's factors across years, flags structural splits and moves for review, computes token-level changes, and ranks the same comparisons two ways. Every reviewed result retains both filing accessions, source URLs, line spans, before-and-after excerpts, and a separate exposure-evidence status.

Key outputs:

- [`results/ranking_review.csv`](results/ranking_review.csv) — the reviewed union of both top-ten lists;
- [`data/filings.csv`](data/filings.csv) — the four pinned filing identities and source links;
- `radar.py` — the full segmentation, alignment, diff, and ranking pipeline; and
- `publish_results.py` — independent checks and visual generation from the reviewed queue.

## Reproduce the published result

The repository includes the reviewed summary data, so a fresh clone can validate the reported counts without redistributing filing text:

```powershell
python -B publish_results.py
```

A full rebuild requires four locally prepared Item 1A reader files at the paths in [`data/filings.csv`](data/filings.csv):

```powershell
python -B radar.py
python -B publish_results.py --queue outputs/review_queue.csv
```

The analysis uses the Python standard library. Regenerating the PNG also requires Pillow and local Georgia and Segoe UI fonts.

## Scope

The study covers four filings, two issuers, one year-over-year period, and one reviewer. The ranking vocabulary was developed on the same sample. It prioritizes disclosure edits for review; it does not measure legal materiality, predict losses, or prove that exposure changed.

See [METHODS.md](METHODS.md) for source provenance, alignment details, audit results, and limitations.
