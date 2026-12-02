# Risk Factor Change Radar

Which annual-report edits give an insurance analyst a concrete reason to follow up? Across four filings, the relevance ranking surfaced 10 such edits in its top ten, compared with 8 when ranked by edit size. Read the [one-page case study](CASE_STUDY.md), open the [comparison visual](results/ranking-comparison.png), or inspect the [reviewed ranking data](results/ranking_review.csv).

The [execution plan](EXECUTION_PLAN.md) defines the business question, build steps, commands, hand-check criteria, and intended one-page portfolio deliverable. The [source provenance note](data/SOURCE_PROVENANCE.md) records the four filing identities, local inputs, hashes, retrieval steps, checks, and the remaining Allstate binary-file gap.

## Prepared data

The [filing manifest](data/filings.csv) pins Travelers and Allstate FY2023–FY2024 to their SEC accessions and links to the corresponding issuer PDFs. A full rebuild requires four locally prepared Item 1A reader files at the manifest paths under `data/raw/`. The repository includes the code, annotation inputs, and results without filing text. The source note gives the expected reader format, line ranges, and hashes. [Retrieval and extraction instructions](data/SOURCE_PROVENANCE.md)

The original run used issuer PDF copies for Travelers and issuer-PDF reader text for Allstate. The Allstate CDN denied binary downloads in the original environment.

## Rebuild

With Python 3.10 or newer, validate the published summaries directly from a fresh clone:

```powershell
python -B publish_results.py
```

After preparing the four local reader inputs, rerun the full analysis and export the reviewed results. The analysis itself uses the Python standard library and runs offline:

```powershell
python -B radar.py
python -B publish_results.py --queue outputs/review_queue.csv
```

If the Windows Python alias is unavailable and Codex's bundled Node is on PATH, this was the exact local alternative:

```powershell
$riskPython = (Get-Command node).Source -replace 'node\\bin\\node.exe$','python\python.exe'
& $riskPython -B radar.py
```

Use `radar.py --out-dir PATH` to place generated files in another directory. To regenerate the visual on Windows, install Pillow and run `python -B publish_results.py --fonts C:/Windows/Fonts`. Use a directory containing licensed local copies of Segoe UI and Georgia on other systems.

| File | Grain |
|---|---|
| `outputs/factors.csv` | One heading-led factor per filing, with reader text and normalized text |
| `outputs/factor_matches.csv` | Baseline alignment, including unmatched children and original diff counts |
| `outputs/review_queue.csv` and `outputs/raw_diff_ranking.csv` | The same changed comparisons after structural review, ranked two ways |
| `outputs/audit_20.csv`, `outputs/boundary_audit.csv` and `outputs/error_review.csv` | Bounded relation review, sampled starts, and structural overrides |

Queue rows retain both factor IDs, both accessions, SEC filing and reader URLs, both reader spans, exact quotes, review status, and exposure-evidence status. The reviewed highlights use compact excerpts. The other rows are candidates with full source spans and unassigned relevance labels.

## Limits and source rights

The study covers two issuers, one year-over-year comparison, and one reviewer. The ranking vocabulary was developed using these filings. Published summaries describe disclosure changes and reviewer judgments. Exposure evidence was outside the review. Filing text and PDFs are excluded from the repository. Source documents remain subject to the rights of their respective owners, and no third-party license is asserted.
