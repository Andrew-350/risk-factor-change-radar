"""Export the reviewed rankings without filing text, then render the scorecard."""

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMMARY = ROOT / 'results' / 'ranking_review.csv'
FIELDS = ('edit_id', 'issuer', 'raw_rank', 'relevance_rank', 'changed_tokens',
          'worth_opening', 'disclosure_change', 'exposure_evidence',
          'prior_sec_url', 'prior_quote_lines', 'current_sec_url', 'current_quote_lines')


def reviewed_rows(path):
    with path.open(encoding='utf-8', newline='') as file:
        rows = [row for row in csv.DictReader(file) if row['worth_opening']]
    return [{field: row[field] for field in FIELDS} for row in rows]


def shortlists(rows):
    ranked = []
    for key in ('raw_rank', 'relevance_rank'):
        top = sorted((row for row in rows if 1 <= int(row[key]) <= 10), key=lambda r: int(r[key]))
        if [int(row[key]) for row in top] != list(range(1, 11)):
            raise ValueError(f'Missing adjudications for {key}')
        ranked.append(top)
    return ranked


def render(rows, fonts):
    from PIL import Image, ImageDraw, ImageFont

    raw, relevance = shortlists(rows)
    counts = [sum(row['worth_opening'] == 'yes' for row in group) for group in (raw, relevance)]
    overlap = len({r['edit_id'] for r in raw} & {r['edit_id'] for r in relevance})
    image = Image.new('RGB', (1440, 900), '#f5f3ec')
    draw = ImageDraw.Draw(image)
    navy, teal, muted = '#142e32', '#00685e', '#425655'

    def label(x, y, copy, size, color=navy, face='segoeui.ttf'):
        draw.text((x, y), copy, fill=color, font=ImageFont.truetype(str(fonts / face), size), anchor='lt')

    draw.rectangle((0, 0, 1440, 14), fill=teal)
    label(72, 62, 'TRAVELERS AND ALLSTATE  /  FY2023–FY2024', 26, teal, 'segoeuib.ttf')
    label(72, 119, 'Which risk edits deserve a closer look?', 58, navy, 'georgiab.ttf')
    label(72, 212, 'Edits worth opening among each ranking’s top ten', 31, muted)
    for y, title, count in [(310, 'Ranked by edit size', counts[0]), (440, 'Ranked by specific risk language', counts[1])]:
        label(72, y, title, 28, navy, 'segoeuib.ttf')
        for i in range(10):
            x = 570 + i * 65
            fill = teal if i < count else '#dedfd7'
            draw.rounded_rectangle((x, y-4, x+53, y+42), radius=5, fill=fill)
        label(1253, y-5, f'{count}/10', 34, navy, 'segoeuib.ttf')
    draw.line((72, 554, 1368, 554), fill='#9dadab', width=2)
    label(72, 601, f'{overlap} edits appeared in both lists', 28, teal, 'segoeuib.ttf')
    label(72, 665, 'Moved up', 27, navy, 'segoeuib.ttf')
    label(72, 704, 'Travelers’ emerging claims', 28, muted)
    label(770, 665, 'Below both top tens', 27, navy, 'segoeuib.ttf')
    label(770, 704, 'Allstate’s tariff language on claim costs', 28, muted)
    label(72, 811, 'Four Item 1A sections. One reviewer. Rule developed on this sample.', 24, muted)
    label(72, 847, 'The comparison measures changes in disclosure and their value for follow-up.', 24, muted)
    image.save(ROOT / 'results' / 'ranking-comparison.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue', type=Path, help='Local quote-bearing queue to sanitize')
    parser.add_argument('--fonts', type=Path, help='Folder containing Segoe UI and Georgia fonts')
    args = parser.parse_args()
    rows = reviewed_rows(args.queue or SUMMARY)
    shortlists(rows)
    if args.queue:
        SUMMARY.parent.mkdir(exist_ok=True)
        with SUMMARY.open('w', encoding='utf-8', newline='') as file:
            writer = csv.DictWriter(file, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    if args.fonts:
        render(rows, args.fonts)


if __name__ == '__main__':
    main()
