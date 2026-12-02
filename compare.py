"""Align Item 1A passages within issuer and show a word-level diff."""

import argparse
from collections import Counter
import csv
from difflib import SequenceMatcher
from itertools import product
from math import isclose, log, sqrt
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
TOKEN = re.compile(r"[\w]+(?:[.’'-][\w]+)*|[^\w\s]", re.UNICODE)


def words(text):
    return TOKEN.findall(text)


def vectorize(passages):
    counts = [Counter(token.casefold() for token in words(row["text"]) if token[0].isalnum())
              for row in passages]
    frequency = Counter(term for count in counts for term in count)
    vectors = []
    for count in counts:
        weights = {term: n * (1 + log((len(counts) + 1) / (frequency[term] + 1)))
                   for term, n in count.items()}
        norm = sqrt(sum(weight ** 2 for weight in weights.values()))
        vectors.append({term: weight / norm for term, weight in weights.items()})
    return vectors


def compare_pair(prior, current, threshold):
    vectors = vectorize(prior + current)
    prior_vectors, current_vectors = vectors[:len(prior)], vectors[len(prior):]
    edges = []
    for i, j in product(range(len(prior)), range(len(current))):
        score = sum(weight * current_vectors[j].get(term, 0)
                    for term, weight in prior_vectors[i].items())
        if isclose(score, 1, rel_tol=1e-12):
            score = 1.0
        same_topic = prior[i]["topic"].casefold() == current[j]["topic"].casefold()
        if score >= threshold:
            edges.append((score, same_topic, i, j))
    old_used, new_used = set(), set()
    for score, _, i, j in sorted(edges, key=lambda edge: (-edge[0], not edge[1], edge[2], edge[3])):
        if i not in old_used and j not in new_used:
            old_used.add(i)
            new_used.add(j)
            yield prior[i], current[j], score
    for i, row in enumerate(prior):
        if i not in old_used:
            yield row, None, None
    for j, row in enumerate(current):
        if j not in new_used:
            yield None, row, None


def diff(before, after):
    old, new = words(before), words(after)
    removed, added = [], []
    for operation, i, j, k, end in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if operation != "equal":
            removed.extend(old[i:j])
            added.extend(new[k:end])
    return removed, added


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def build_queue(rows, filings, threshold):
    groups = {}
    seen = set()
    for row in rows:
        key = row["issuer"], row["fiscal_year"]
        if key not in filings or row["passage_id"] in seen or not row["text"].strip():
            raise ValueError(f"Invalid or duplicate passage: {row['passage_id']}")
        seen.add(row["passage_id"])
        groups.setdefault(key, []).append(row)
    queue = []
    for issuer in sorted({issuer for issuer, _ in filings}):
        prior, current = (groups.get((issuer, year), []) for year in ("2023", "2024"))
        if not prior or not current:
            raise ValueError(f"{issuer}: provide passages from both fiscal years.")
        for old, new, similarity in compare_pair(prior, current, threshold):
            old, new = old or {}, new or {}
            before, after = old.get("text", ""), new.get("text", "")
            removed, added = diff(before, after)
            if not old or not new:
                status = "unmatched_prior" if old else "unmatched_current"
            else:
                status = "edited" if removed or added else "unchanged_excerpt"
            queue.append({
                "issuer": issuer, "topic": (new or old)["topic"], "status": status,
                "prior_id": old.get("passage_id", ""), "current_id": new.get("passage_id", ""),
                "prior_accession": filings[(issuer, "2023")]["accession"] if old else "",
                "current_accession": filings[(issuer, "2024")]["accession"] if new else "",
                "prior_url": filings[(issuer, "2023")]["filing_url"] if old else "",
                "current_url": filings[(issuer, "2024")]["filing_url"] if new else "",
                "prior_locator": old.get("source_locator", ""),
                "current_locator": new.get("source_locator", ""),
                "prior_text": before, "current_text": after,
                "similarity": f"{similarity:.3f}" if similarity is not None else "",
                "removed_tokens": " ".join(removed), "added_tokens": " ".join(added),
                "changed_token_count": len(removed) + len(added),
                "exposure_evidence": "none_checked",
            })
    return sorted(queue, key=lambda row: -row["changed_token_count"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--passages", type=Path, default=ROOT / "data/seed_passages.csv")
    cli.add_argument("--out", type=Path, default=ROOT / "outputs/review_queue.csv")
    cli.add_argument("--threshold", type=float, default=0.45)
    args = cli.parse_args()
    if not 0 < args.threshold <= 1:
        cli.error("--threshold must be greater than 0 and at most 1.")
    manifest = read_csv(ROOT / "data/filings.csv")
    filings = {(row["issuer"], row["fiscal_year"]): {**row, "filing_url": row["primary_sec_url"]}
               for row in manifest}
    try:
        queue = build_queue(read_csv(args.passages), filings, args.threshold)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(queue[0]))
            writer.writeheader()
            writer.writerows(queue)
    except (KeyError, OSError, ValueError) as exc:
        cli.exit(1, f"{exc}\n")
    print(f"Wrote {len(queue)} comparisons to {args.out}")


if __name__ == "__main__":
    main()
