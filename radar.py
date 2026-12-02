"""Rebuild the fixed-sample factor alignment and review tables."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import pairwise
from math import log, sqrt
from pathlib import Path
import re

from compare import ROOT, diff, read_csv


# Factor heading starts reviewed against the pinned reader output. Category titles
# and the Item 1A introduction are retained in the input, outside the factor grain.
STARTS = {
    ('Travelers', '2023'): [1041,1075,1098,1116,1122,1150,1157,1187,1200,1213,1218,1226,1254,1265,1274,1284,1299,1313,1320,1343,1352,1367],
    ('Travelers', '2024'): [1379,1405,1422,1435,1438,1463,1469,1492,1502,1513,1516,1523,1548,1555,1563,1570,1581,1591,1595,1613,1622,1633],
    ('Allstate', '2023'): [1279,1304,1330,1360,1367,1379,1459,1475,1483,1501,1533,1541,1587,1607,1615,1636,1649,1666,1677,1702,1722,1744,1767,1785,1797,1817,1887,1905,1927,1965,1997,2013,2029,2049],
    ('Allstate', '2024'): [1150,1176,1201,1231,1238,1251,1281,1366,1382,1390,1408,1444,1455,1466,1509,1526,1534,1557,1571,1586,1602,1630,1650,1677,1699,1724,1735,1747,1790,1804,1822,1844,1856,1865,1914,1930,1952,1972],
}
CATEGORIES = {
    ('Travelers', '2023'): {1040,1149,1225,1351},
    ('Travelers', '2024'): {1378,1462,1522,1621},
    ('Allstate', '2023'): {1278,1500,1766},
    ('Allstate', '2024'): {1149,1407,1698},
}
LINE = re.compile(r'^\[web line (\d+)(?:, page ([0-9-]+))?\] ?(.*)$')
TERM = re.compile(r"[^\W_]+", re.UNICODE)
HEAD_LINES = {
    '2023': [3,3,2,3,3,3,3,2,2,1,2,2,1,2,2,2,2,2,3,2,4,3,2,2,2,5,2,2,2,4,2,2,5,3],
    '2024': [3,3,2,3,3,4,3,3,2,2,1,2,2,2,1,2,2,2,2,2,3,2,5,2,2,2,3,3,3,2,2,3,3,4,2,2,5,3],
}

# When a prior factor was split, compare each child with the corresponding
# prior passage. The raw ranking uses these same units as the relevance ranking.
SPLITS = {
    'all-24-1455': ('all-23-1541', 1541, 1551, 'split_continuation', 'The auto demand and coverage passage retains the old heading.'),
    'all-24-1466': ('all-23-1541', 1552, 1586, 'split_from', 'The operational technology passage already named AI and language models.'),
    'all-24-1747': ('all-23-1817', 1817, 1861, 'split_continuation', 'The security controls factor continues after carving out related passages.'),
    'all-24-1790': ('all-23-1817', 1876, 1886, 'split_from', 'The disaster recovery and third-party support mechanism already appeared in the cyber factor.'),
    'all-24-1844': ('all-23-1817', 1862, 1869, 'split_from', 'The privacy obligations, fines, and reputational language already appeared in the cyber factor.'),
    'all-24-1856': ('all-23-1817', 1870, 1875, 'split_from', 'The prior cyber factor already discussed integrated risk management and third-party risks.'),
}

SIGNALS = {
    'loss_mechanism': r'\btariffs?\b|\baddictive software\b|\bconvective storms\b|\bbankruptc(?:y|ies)\b|\bransomware\b|\bclass action\b|\bjudicial or legislative\b',
    'named_technology': r'\bgenerative (?:AI|artificial intelligence)\b|\bartificial intelligence\b|\bpersonal data\b',
    'affected_business': r'\b(?:run-off lines|protection plan products|critical services|write business profitably)\b',
    'geography': r'\b(?:Alberta|Colombia|California FAIR Plan|non-U\.S)\b',
    'specific_event': r'\b(?:California wildfires|FAIR Plan)\b',
    'counterparty': r'\b(?:other insurers|reinsurance counterparties|vendor contingencies)\b',
}


def is_furniture(value):
    return re.fullmatch(r'\d+|(?:The Allstate Corporation |\d+ www\.allstate\.com).*Form 10-K Part I - Item 1A.*',
                        value.strip()) is not None


def normalize(content):
    lines = [re.sub(r'^\s*(?:•|-)\s+', '', line).replace('\x02', '-')
             for line in content if not is_furniture(line)]
    value = ' '.join(' '.join(lines).replace('**', '').split())
    return re.sub(r'^#{1,3} ', '', value)


def segment(filing, root):
    issuer, year = filing['issuer'], filing['fiscal_year']
    key = issuer, year
    data = (root / filing['local_item_1a_path']).read_bytes()
    matches = [LINE.fullmatch(line) for line in data.decode('utf-8-sig').splitlines()]
    if any(m is None for m in matches):
        raise ValueError(f'{key}: invalid reader line')
    lines = {int(m[1]): (m[2], m[3]) for m in matches}
    lo, hi = map(int, re.findall(r'\d+', filing['item_1a_line_range']))
    if [int(m[1]) for m in matches] != list(range(lo, hi + 1)):
        raise ValueError(f'{key}: reader range is discontinuous')
    for i, (start, stop) in enumerate(pairwise(STARTS[key] + [hi + 1])):
        end = min((n for n in CATEGORIES[key] if start < n < stop), default=stop) - 1
        content = []
        for n in range(start, end + 1):
            page, value = lines[n]
            if is_furniture(value):
                continue
            if issuer == 'Travelers' and page and '-' in page:
                value = re.sub(r'^\d+(?=\D)', '', value)
            content.append(value.replace('\x02', '-'))
        exact = '\n'.join(lines[n][1] for n in range(start, end + 1))
        normalized = normalize(content)
        # The two Travelers reader exports format headings differently.
        if issuer == 'Allstate':
            heading = ' '.join(content[:HEAD_LINES[year][i]])
            if start in {2049, 1972}:
                heading = heading.split('. ', 1)[0]
        else:
            bold = re.match(r'\*\*(.*?)\*\*', content[0])
            heading = bold[1] if bold else normalized.split('. ', 1)[0]
        if not normalized or not heading:
            raise ValueError(f'{key}: empty factor at {start}')
        yield dict(issuer=issuer, year=year, factor_id=f'{issuer[:3].lower()}-{year[-2:]}-{start}',
                   item='Item 1A', heading=heading.rstrip('.'), start_line=start, end_line=end,
                   page_start=lines[start][0] or '', accession=filing['accession'],
                   sec_url=filing['primary_sec_url'], reader_url=filing['issuer_copy_url'],
                   source_path=filing['local_item_1a_path'], source_sha256=sha256(data).hexdigest(),
                   exact_reader_text=exact, normalized_text=normalized)


def tfidf(documents):
    counts = [Counter(doc) for doc in documents]
    df = Counter(term for count in counts for term in count)
    for count in counts:
        weighted = {t: (1 + log(n)) * (1 + log((len(counts) + 1) / (df[t] + 1)))
                    for t, n in count.items()}
        norm = sqrt(sum(x*x for x in weighted.values())) or 1
        yield {t: x/norm for t, x in weighted.items()}


def cosine(a, b):
    return sum(x*b.get(t, 0) for t, x in a.items())


def assignment(weights):
    """Hungarian algorithm, minimizing the negative of a square weight matrix."""
    size = len(weights)
    u, v, p, way = ([0] * (size + 1) for _ in range(4))
    for row in range(1, size + 1):
        p[0] = row
        col = 0
        best = [float('inf')] * (size + 1)
        used = set()
        while True:
            used.add(col)
            i = p[col]
            for j in range(1, size + 1):
                if j in used:
                    continue
                value = -weights[i-1][j-1] - u[i] - v[j]
                if value < best[j]:
                    best[j], way[j] = value, col
            next_col = min((j for j in range(1, size + 1) if j not in used), key=best.__getitem__)
            delta = best[next_col]
            for j in range(size + 1):
                if j in used:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    best[j] -= delta
            col = next_col
            if not p[col]:
                break
        while col:
            prev = way[col]
            p[col] = p[prev]
            col = prev
    return {row-1: col-1 for col, row in enumerate(p[1:], 1)}


def align(old, new):
    docs = [' '.join(TERM.findall(f['normalized_text'].casefold())) for f in old + new]
    word = list(tfidf(s.split() for s in docs))
    char = list(tfidf((s[i:i+4] for i in range(len(s)-3)) for s in docs))
    headings = [set(TERM.findall(f['heading'].casefold())) for f in old + new]
    n, m = len(old), len(new)
    weights = [[0] * (n+m) for _ in range(n+m)]
    scores = {}
    for i in range(n):
        for j in range(m):
            k = n+j
            score = .7*cosine(word[i], word[k]) + .3*cosine(char[i], char[k])
            scores[i,j] = score
            overlap = len(headings[i] & headings[k])/max(1, len(headings[i] | headings[k]))
            order = 1 - abs(i/max(1,n-1) - j/max(1,m-1))
            if score >= .45:
                weights[i][j] = round(score, 4) + overlap*.000001 + order*.00000001
    chosen = {i:j for i,j in assignment(weights).items() if i<n and j<m and weights[i][j]}
    for i, factor in enumerate(old):
        j = chosen.get(i)
        yield factor, new[j] if j is not None else {}, scores.get((i,j))
    for j, factor in enumerate(new):
        if j not in chosen.values():
            yield {}, factor, None


def comparison(old, new, score, before=None):
    removed, added = diff(old.get('normalized_text', '') if before is None else before,
                          new.get('normalized_text', ''))
    row = dict(issuer=(new or old)['issuer'], edit_id=(new or old)['factor_id'],
               baseline_relation='matched' if old and new else 'unmatched_current' if new else 'unmatched_prior',
               similarity='' if score is None else round(score, 6),
               changed_tokens=len(removed)+len(added), removed_tokens=' '.join(removed),
               added_tokens=' '.join(added))
    for side, factor in [('prior', old), ('current', new)]:
        for field in ('factor_id','heading','start_line','end_line','accession','sec_url','reader_url','source_path','source_sha256'):
            row[f'{side}_{field}'] = factor.get(field, '')
    return row


def review_structure(matches, factors):
    for original in matches:
        edit = original['edit_id']
        row = dict(original)
        review = SPLITS.get(edit)
        if review:
            prior_id, start, end, relation, note = review
            old = factors[prior_id]
            exact = old['exact_reader_text'].split('\n')
            passage = exact[start-old['start_line']:end-old['start_line']+1]
            before = normalize(passage)
            row = comparison(old, factors[edit], None, before)
            row.update(baseline_relation=original['baseline_relation'], similarity=original['similarity'],
                       prior_start_line=start, prior_end_line=end)
        elif edit == 'all-24-1251':
            relation, note = 'moved', 'Rate approval moved from macro/regulatory to insurance and financial services.'
        else:
            relation, note = original['baseline_relation'], ''
        if relation.startswith('unmatched'):
            raise ValueError(f'Unreviewed structural candidate: {edit}')
        row.update(reviewed_relation=relation, structural_note=note)
        yield row


def ranked(rows, factors):
    labels = {r['edit_id']: r for r in read_csv(ROOT/'data/review_labels.csv')}
    raw = sorted((r for r in rows if r['changed_tokens']),
                 key=lambda r: (-r['changed_tokens'], r['edit_id']))
    for i, row in enumerate(raw, 1):
        changed = (row['added_tokens'], row['removed_tokens'])
        signals = [name for name, pattern in SIGNALS.items()
                   if any(re.search(pattern, side, flags=re.I) for side in changed)]
        row.update(raw_rank=i, raw_tie_size=sum(r['changed_tokens'] == row['changed_tokens'] for r in raw),
                   rank_signals='; '.join(signals), exposure_evidence='none_checked')
        label = labels.get(row['edit_id'], {})
        row.update(review_status='reviewed' if label else 'candidate',
                   worth_opening=label.get('worth_opening', ''),
                   disclosure_change=label.get('disclosure_change', 'See token edit candidates'),
                   changed_dimension=label.get('dimension', ''))
        for side in ('prior', 'current'):
            factor = factors[row[f'{side}_factor_id']]
            lines = factor['exact_reader_text'].split('\n')
            bounds = label.get(f'{side}_quote_lines') or f"{row[f'{side}_start_line']}-{row[f'{side}_end_line']}"
            start, end = map(int, bounds.split('-'))
            base = factor['start_line']
            if not row[f'{side}_start_line'] <= start <= end <= row[f'{side}_end_line']:
                raise ValueError(f"Evidence outside factor: {row['edit_id']} {side}")
            row[f'{side}_quote_lines'] = bounds
            row[f'{side}_evidence_quote'] = '\n'.join(lines[start-base:end-base+1])
    relevance = sorted(raw, key=lambda r: (not bool(r['rank_signals']), -r['changed_tokens'], r['edit_id']))
    for i, row in enumerate(relevance, 1):
        row['relevance_rank'] = i
    for row in raw[:10] + relevance[:10]:
        if row['worth_opening'] not in {'yes', 'no'}:
            raise ValueError(f"Missing top-ten review: {row['edit_id']}")
    return raw, relevance


def write(path, rows):
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=ROOT/'outputs')
    args = parser.parse_args()
    manifest = read_csv(ROOT/'data/filings.csv')
    keys = [(f['issuer'], f['fiscal_year']) for f in manifest]
    if len(keys) != 4 or set(keys) != set(STARTS) or any(not f['accession'] for f in manifest):
        raise ValueError('Expected four distinct pinned filings')
    sections = {key: list(segment(f, ROOT)) for key, f in zip(keys, manifest)}
    factors = [factor for group in sections.values() for factor in group]
    matches = [comparison(*pair) for issuer in sorted({key[0] for key in keys})
               for pair in align(sections[issuer,'2023'], sections[issuer,'2024'])]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    write(args.out_dir/'factors.csv', factors)
    write(args.out_dir/'factor_matches.csv', matches)
    factors_by_id = {f['factor_id']: f for f in factors}
    reviewed = list(review_structure(matches, factors_by_id))
    raw, queue = ranked(reviewed, factors_by_id)
    write(args.out_dir/'raw_diff_ranking.csv', raw)
    write(args.out_dir/'review_queue.csv', queue)
    baseline = {r['edit_id']: r for r in matches}
    reviewed_by_id = {r['edit_id']: r for r in reviewed}
    audit = []
    for unit in read_csv(ROOT/'data/audit_sample.csv'):
        key = unit['edit_id']
        automatic, final = baseline[key], reviewed_by_id[key]
        expected = unit['expected_relation']
        prior = unit['expected_prior_id']
        audit.append({**unit, 'issuer': final['issuer'], 'baseline_relation': automatic['baseline_relation'],
                      'baseline_prior_id': automatic['prior_factor_id'],
                      'baseline_correct': automatic['baseline_relation'] == expected and automatic['prior_factor_id'] == prior,
                      'reviewed_relation': final['reviewed_relation'],
                      'reviewed_correct': final['reviewed_relation'] == expected and final['prior_factor_id'] == prior})
    if len({row['edit_id'] for row in audit}) != 20 or set(Counter(row['bucket'] for row in audit).values()) != {5}:
        raise ValueError('Expected four audit strata of five distinct units')
    write(args.out_dir/'audit_20.csv', audit)
    boundaries = read_csv(ROOT/'data/boundary_audit.csv')
    if len({row['factor_id'] for row in boundaries}) != 20:
        raise ValueError('Expected 20 distinct boundary checks')
    write(args.out_dir/'boundary_audit.csv', [
        {**row, 'generated_start': factors_by_id[row['factor_id']]['start_line'],
         'agrees': int(row['observed_start']) == factors_by_id[row['factor_id']]['start_line']}
        for row in boundaries])
    structural = [r for r in reviewed if r['structural_note']]
    write(args.out_dir/'error_review.csv', [
        dict(edit_id=r['edit_id'], baseline=baseline[r['edit_id']]['baseline_relation'],
             baseline_prior=baseline[r['edit_id']]['prior_factor_id'], reviewed=r['reviewed_relation'],
             reviewed_prior=r['prior_factor_id'], notes=r['structural_note'])
        for r in structural])
    print('Factors:', len(factors), 'Baseline comparisons:', len(matches), 'Changed queue:', len(queue))
    for title, ranking in [('Raw', raw), ('Relevance', queue)]:
        print(title, [(r['edit_id'], r['changed_tokens'], r['worth_opening']) for r in ranking[:10]])


if __name__ == '__main__':
    main()
