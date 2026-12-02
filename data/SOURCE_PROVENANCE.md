# Source provenance and verification

Prepared December 1–2, 2026 (America/New_York). The fixed sample is the four 10-Ks pinned in `filings.csv`.

## Inputs used in the original run

| Filing | Local filing | Prepared Item 1A | Item 1A SHA-256 | Coverage check |
|---|---|---|---|---|
| Travelers FY2023 | `data/raw/travelers_2023/10-k.pdf` | `data/raw/travelers_2023/item_1a.txt` | `612e086ee87256cc9969a3fa760978f5bed140470f25c7227eb0c7db400a6099` | 334 continuous reader lines, 1038–1371 |
| Travelers FY2024 | `data/raw/travelers_2024/10-k.pdf` | `data/raw/travelers_2024/item_1a.txt` | `d53446a1cbf3bafc03acafd164e7bc47106543783c186e1ff2d9546eebaba38c` | 261 continuous reader lines, 1375–1635 |
| Allstate FY2023 | unavailable; see blocker below | `data/raw/allstate_2023/item_1a.txt` | `978f9d52d2a7badeb49c78112b683fa317c02e8c18283ac584ec1f2196b8dcb9` | 822 continuous reader lines, 1236–2057 |
| Allstate FY2024 | unavailable; see blocker below | `data/raw/allstate_2024/item_1a.txt` | `82b1d4f6ade7e5139e58be71841c377e6f73e0707fda43affa30eb49651c3eec` | 875 continuous reader lines, 1107–1981 |

The Travelers PDFs are valid PDF files and have these hashes:

- FY2023: `e03c2365cd83a9dd06c3ee046757badb8fe633a7f6d256aef4b8d4a172053fbe` (2,790,367 bytes)
- FY2024: `e2b102cd23766215795f72769b057eb582f04a2bdf364d3f42721ed6703a23f8` (2,887,978 bytes)

## Identity checks

For every row, the SEC filing-detail page was checked for form, issuer/CIK, accession, accepted time, and period of report. The checked values are recorded in `filings.csv`.

- Travelers FY2023: accession `0000086312-24-000012`, period ended December 31, 2023.
- Travelers FY2024: accession `0000086312-25-000012`, period ended December 31, 2024.
- Allstate FY2023: accession `0000899051-24-000013`, period ended December 31, 2023.
- Allstate FY2024: accession `0000899051-25-000015`, period ended December 31, 2024.

The issuer-hosted documents were then matched back to those accessions. Travelers' filing-detail pages supplied filing-specific CloudFront PDFs. Allstate's investor-relations filing pages identify the same accessions and link the PDFs used by the document reader.

## Retrieval steps

Travelers PDFs were downloaded from the issuer's filing-specific CloudFront URLs:

~~~powershell
Invoke-WebRequest -Uri 'https://d18rn0p25nwr6d.cloudfront.net/CIK-0000086312/b1173c20-c0e8-4c0d-a9dc-14abc5023786.pdf' -OutFile 'data/raw/travelers_2023/10-k.pdf'
Invoke-WebRequest -Uri 'https://d18rn0p25nwr6d.cloudfront.net/CIK-0000086312/345d0be1-ce20-4965-a12f-ac8df266809c.pdf' -OutFile 'data/raw/travelers_2024/10-k.pdf'
~~~

Prepare the four inputs by opening the issuer PDFs in the [manifest](filings.csv) in a document reader. Locate the body heading for Item 1A, then collect the listed reader lines through the text immediately preceding Item 1B. The pinned input format is UTF-8 with one line per reader record. Use `[web line N, page P] text` when the reader shows a page, or `[web line N] text` otherwise. Keep the original reader line breaks and numbering, including page furniture, and save the files at the paths in the table. Blank reader records still need their line labels. The original run verified both section boundaries and continuous reader-line IDs in all four exports.

The factor anchors depend on the original reader's wrapping and numbering. PDF and SEC HTML tools can produce a different line sequence. If the original export cannot be recovered or its hash differs, use the SEC and issuer links to inspect the same passages. A new extraction with different wrapping requires re-anchoring the factors and review labels and rerunning the audit before comparing exact counts. The published review CSV and visual can be checked without these reader exports.

To repeat the local integrity checks:

~~~powershell
Get-FileHash -Algorithm SHA256 data/raw/travelers_2023/10-k.pdf,data/raw/travelers_2024/10-k.pdf,data/raw/*/item_1a.txt
~~~

For each Item 1A file, parse the integer in `[web line N]` and confirm every adjacent pair differs by exactly one. The ranges and expected counts are shown in the table above.

## Blocker and practical consequence

Direct SEC downloads returned HTTP 403 in the earlier environment. The approved fallback was an issuer-hosted copy with filing identity verified against the SEC accession.

Allstate's issuer CDN allowed its PDFs to be read through the web document reader but denied direct binary downloads to both default and browser-header HTTP clients. The exact attempts were:

~~~powershell
Invoke-WebRequest -Uri 'https://www.allstateinvestors.com/static-files/9f6ba24f-6147-4c6b-b5ae-cd3c20feb43e' -OutFile 'data/raw/allstate_2023/10-k.pdf'
Invoke-WebRequest -Uri 'https://www.allstateinvestors.com/static-files/7bbee67d-185a-49c0-a571-11558beed841' -OutFile 'data/raw/allstate_2024/10-k.pdf'
~~~

Both returned `Access Denied`; adding a browser user-agent and investor-relations referer did not change the result. Therefore the Allstate binary-file hash and pixel/page-layout checks are unavailable. This does **not** block the planned full-text factor segmentation, matching, token diffs, source-linked evidence quotes, or the 20-unit audit because the complete Item 1A text and line provenance are stored. It does block a claim that all four original filing binaries were cached locally.

## Source-of-record rule for later implementation

Every reviewed comparison row must continue to cite the SEC original URL and accession in `filings.csv`. The local Item 1A files are prepared analysis inputs, not substitutes for the filing identity. Preserve exact before/after quotes and reader-line locations; do not rewrite them during normalization.
