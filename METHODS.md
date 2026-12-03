# Methods and provenance

## Fixed sample

The analysis compares Travelers and Allstate Item 1A disclosures from FY2023 to FY2024. [`data/filings.csv`](data/filings.csv) records each issuer, CIK, accession, report date, SEC original, issuer-hosted copy, prepared input path, and reader-line range.

Travelers' issuer PDFs were downloaded and matched to their SEC filing identities. Allstate's issuer PDFs were readable through the web document reader but their CDN denied direct binary downloads, so the prepared Item 1A text and continuous reader-line provenance were retained while PDF hashes and page-layout checks remained unavailable.

Prepared Item 1A SHA-256 hashes:

- Travelers FY2023: `612e086ee87256cc9969a3fa760978f5bed140470f25c7227eb0c7db400a6099`
- Travelers FY2024: `d53446a1cbf3bafc03acafd164e7bc47106543783c186e1ff2d9546eebaba38c`
- Allstate FY2023: `978f9d52d2a7badeb49c78112b683fa317c02e8c18283ac584ec1f2196b8dcb9`
- Allstate FY2024: `82b1d4f6ade7e5139e58be71841c377e6f73e0707fda43affa30eb49651c3eec`

The source filings themselves are not redistributed in this repository.

For a full rebuild, prepare each Item 1A input at the path in the filing manifest as UTF-8 text with one reader record per line. Preserve the reader's original wrapping, numbering, blank records, and page furniture using `[web line N, page P] text` or `[web line N] text`. If a new extraction changes line wrapping or hashes, re-anchor the factor starts and repeat the boundary review before comparing exact counts.

## Workflow

1. Segment each Item 1A into heading-led factors while preserving the exact reader text and source locations.
2. Match factors within each issuer using 70% sublinear word TF-IDF and 30% character four-gram TF-IDF, with heading overlap and relative order used to resolve near-ties.
3. Review apparent additions, removals, splits, merges, and category moves rather than treating unmatched text as automatically new.
4. Compute token-level additions and reductions for the structurally reviewed comparisons.
5. Rank the same 50 changed comparisons by changed-token count and by a fixed vocabulary of specific mechanisms, technologies, parties, markets, and events, using change size as a secondary sort.
6. Review the union of both top-ten lists under one rubric: an edit is worth opening when it gives a specific reason to check a claim cost, reserve, policy term, counterparty, compliance obligation, or event.

The relevance rule does not use the worth-opening label as an input.

## Audit results

- The build recovered 22 factors from each Travelers filing, 34 from Allstate FY2023, and 38 from Allstate FY2024.
- A boundary audit reopened 20 factor starts—five per filing—and all 20 agreed with the prepared reader text.
- The automated relationship baseline matched 13 of 20 frozen audit units exactly. Manual structural review reconciled all 20, including six split-related cases and one category move.
- No whole-factor additions or removals were confirmed in the bounded review; apparent additions were existing topics that had been split or reorganized.
- Eight of the ten size-ranked edits and all ten relevance-ranked edits met the review rubric. Eight rows overlapped.
- All 24 source spans across the 12-row union were reopened against the local reader text. Both filing URLs and accessions were checked, and two builds produced identical reviewed CSV hashes.

## Interpretation and limits

The vocabulary and evaluation labels were developed on these four filings, so there is no held-out performance estimate. The rule still favors larger edits among rows containing a specific signal. The review assesses the usefulness of disclosure changes, not whether losses or exposure changed; all published rows keep exposure evidence separate. Allstate's original PDF typography was not inspected because the binary files were unavailable locally.

The project is best understood as a transparent, source-linked prioritization prototype with a documented error review—not a materiality classifier.
