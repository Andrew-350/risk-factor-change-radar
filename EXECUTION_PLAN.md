# Execution plan: Travelers–Allstate risk-factor change radar

The analytical milestone is implemented. See the [README](README.md) for actual rerun commands and the [audit notes](AUDIT.md) for measured results and deviations from this plan.

## Business question

Between FY2023 and FY2024, which edits to Travelers' and Allstate's Item 1A risk factors changed the described loss mechanism or affected business enough to deserve an analyst's review, rather than merely changing words?

The user is an insurance equity analyst preparing for an earnings update or peer-risk discussion. The action is a short, source-linked diligence queue. This is not legal-materiality classification and does not infer that exposure changed because disclosure changed.

## Fixed sample and prepared inputs

Use only the four manifest rows in `data/filings.csv`. The prepared full-section inputs are:

- `data/raw/travelers_2023/item_1a.txt`
- `data/raw/travelers_2024/item_1a.txt`
- `data/raw/allstate_2023/item_1a.txt`
- `data/raw/allstate_2024/item_1a.txt`

See `data/SOURCE_PROVENANCE.md` for issuer-copy locations, SEC identity checks, hashes, exact line ranges, retrieval commands, and the Allstate binary-download blocker.

## Weekend-sized build

1. **Segment factors.** Recover heading-led factor units from each prepared Item 1A file. Remove only page furniture and normalize whitespace. Preserve entities, numbers, dates, negation, reader-line bounds, exact text, accession, and SEC URL.
2. **Match within issuer.** Build word- and character-TF-IDF vectors for FY2023 and FY2024 factors. Score cosine similarity, then use heading overlap and relative order only as transparent tie-breakers. Solve maximum-weight one-to-one assignment.
3. **Review unmatched units.** Manually inspect every apparent addition and removal for moved text, a split, or a merge. Record `split_from` or `merged_from` only after review. Do not add an automated many-to-many model.
4. **Diff and tag.** Produce token-level before/after diffs. Tag whether an edit adds or removes a loss mechanism, affected business, named entity, quantity, geography, temporal/event status, or only wording/annual roll-forward.
5. **Rank two ways.** Keep raw changed-token count as the baseline. Build the analyst queue by putting reviewed analyst-relevant dimensions first, then reviewed unmatched factors, then raw magnitude. Do not create a severity or materiality score.
6. **Freeze the audit.** Select 20 units: five high-similarity matches, five hard matches or suspected split/merges, five additions/removals, and five low-value wording/date changes, balanced across issuers where possible. Review every top-ten queue row against both filings.
7. **Separate disclosure from exposure.** Every queue row must contain `disclosure_change` and `exposure_evidence` (`none_checked`, `checked_no_conclusion`, or a separately cited fact). Never write that exposure increased unless independent evidence supports it.

## Intended commands

The current `compare.py` and seed CSVs are a starter prototype, not the full build. In the implementation turn, extend the script to accept the prepared sections and write reviewed outputs:

~~~powershell
python compare.py --manifest data/filings.csv --sections data/raw --out-dir outputs
~~~

Expected implementation outputs:

~~~text
outputs/factors.csv
outputs/factor_matches.csv
outputs/review_queue.csv
outputs/raw_diff_ranking.csv
outputs/audit_20.csv
outputs/error_review.csv
~~~

The rebuild command should fail loudly if a manifest accession is missing, an Item 1A range is discontinuous, a factor has blank evidence, or a displayed row lacks both prior/current source locations.

## Hand-check and acceptance criteria

- All four Item 1A sections are present; sample at least 20 factor boundaries and require at least 95% to be correct.
- At least 18 of 20 frozen audit units have the correct reviewed relation/change label.
- No false “new factor” appears among the top five queue rows.
- Reproduce or explicitly reject the researched Travelers emerging-claims additions: personal data, generative AI, addictive software, and insurer bankruptcy.
- Review all likely additions, removals, moves, splits, and merges in Allstate rather than accepting unmatched status automatically.
- Compare top-ten analyst relevance against top-ten raw diff magnitude. Claim a useful queue only if at least seven of ten relevance-ranked rows are worth opening under the stated rubric.
- Every delivered row has accession, SEC URL, factor heading, reader-line bounds, exact before/after quotes, changed dimension, review status, and separate exposure-evidence status.
- Reopen every final row against both source passages after the reviewed CSV is frozen.

If the seven-of-ten threshold fails, present the work as an error-analysis case study and show the dominant false positives instead of claiming a better radar.

## One-page hiring-manager deliverable

Create one static HTML page after the audit passes:

- **Headline:** “A shorter redline: ten P&C risk-factor edits worth an analyst's review.”
- **Primary visual:** ten-row before/after queue with insurer, factor heading, compact highlighted snippets, changed dimension, reason to review, SEC links, and exposure-evidence status.
- **Finding:** one verified Travelers continuing-factor change, one reviewed Allstate change or explicit peer null, and one large but low-value raw diff.
- **Diligence action:** open the shortlist first, then check losses, reserves, exposure measures, litigation, regulation, or event data separately.
- **Limitations:** four filings; manual split/merge review; analyst relevance is not legal materiality; disclosure can change without exposure changing.

Keep technical method, reproduction instructions, audit results, and error review in the README and output files—not in the one-page hiring-manager narrative.
