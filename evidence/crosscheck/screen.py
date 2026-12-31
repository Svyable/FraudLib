"""Offline triage. Only literal k/N (p) cells. No semantic or study verdict."""
from pathlib import Path
from hashlib import sha256
import re, json, argparse, collections
import xml.etree.ElementTree as ET
from fractions import Fraction
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = Path(__file__).resolve().parent
# Require standard comma grouping. Do not delete punctuation from a percentage.
NUM = r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)'
CELL = re.compile(rf'({NUM})\s*/\s*({NUM})\s*\(([0-9]+(?:[.·][0-9]+)?)\s*%?\)[*†‡§¶‖| ]*')


def parse(text):
    match = CELL.fullmatch(text.strip())
    if not match:
        return
    a, b, y = match.groups()
    k, n = (int(x.replace(',', '')) for x in (a, b))
    y = y.replace('·', '.')
    if 0 <= k <= n and n and Fraction(y) <= 100:
        return k, n, y


def compatible(k, n, y):
    scale = 10 ** len(y.partition('.')[2])
    return 2 * abs(100 * scale * k - int(y.replace('.', '')) * n) <= n


def extract(path):
    root = ET.parse(path)
    if root.findtext('.//article-id[@pub-id-type="pmcid"]') != path.stem:
        raise ValueError(f'Unexpected article {path.stem}')
    for ti, table in enumerate(root.findall('.//table-wrap'), 1):
        for ri, tr in enumerate(table.findall('.//table/tbody/tr'), 1):
            for ci, td in enumerate(tr, 1):
                if td.tag != 'td' or td.find('.//sup') is not None or td.find('.//xref') is not None:
                    continue
                result = parse(''.join(td.itertext()))
                if result:
                    yield (ti, ri, ci, *result)


def fetch(folder, pmc):
    if not re.fullmatch(r'PMC[0-9]+', pmc):
        raise ValueError(pmc)
    path = folder / (pmc + '.xml')
    if not path.exists():
        url = f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{pmc}.1.xml'
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        path.write_bytes(data)
    return path


def review():
    labels = {}
    for line in (BASE/'review.tsv').read_text().splitlines():
        pmc, ti, ri, ci, k, n, y, reason = line.split('\t')
        key = (pmc, int(ti), int(ri), int(ci), int(k), int(n), y)
        assert key not in labels and not compatible(int(k), int(n), y)
        labels[key] = reason
    return labels


def scan(folder, frozen, download=False):
    expected = {}
    for line in frozen.read_text().splitlines():
        pmc, digest = line.split()
        if pmc in expected:
            raise ValueError('Repeated ID')
        expected[pmc] = digest
    included = [p for p, d in expected.items() if d != '-']
    if download:
        folder.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda p: fetch(folder, p), included))
    cohort = collections.Counter(selected=len(expected), available=len(included),
                                 missing=len(expected)-len(included))
    cells = []
    for pmc in included:
        path = folder / (pmc + '.xml')
        if sha256(path.read_bytes()).hexdigest() != expected[pmc]:
            raise ValueError(f'Changed version {pmc}')
        n = len(cells)
        cells.extend((pmc, *row) for row in extract(path))
        cohort['with_cells'] += len(cells) > n
    hits = [row for row in cells if not compatible(*row[-3:])]
    cohort.update(parsed=len(cells), outside=len(hits),
                  tables=len({row[:2] for row in cells}), outside_reports=len({r[0] for r in hits}))
    out = dict(cohort)
    out['cells_sha256'] = sha256(json.dumps(cells, separators=(',', ':')).encode()).hexdigest()
    labels = review()
    if not labels.keys() <= set(hits):
        raise ValueError('Reviewed cell missing or changed')
    out['review'] = dict(collections.Counter(labels.get(row, 'unclassified') for row in hits))
    return out, hits


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    ap.add_argument('--fetch', action='store_true', help='Fetch missing pinned XML into cache')
    ap.add_argument('--local-triage', action='store_true', help='Show raw matches for manual review')
    args = ap.parse_args()
    summary, hits = scan(args.cache, BASE / 'cohort.tsv', args.fetch)
    print(json.dumps(summary, indent=2))
    if args.local_triage:
        labels = review()
        for hit in hits:
            print(labels.get(hit, 'unclassified'), *hit)
    if summary != json.loads((BASE / 'screen.json').read_text()):
        raise SystemExit('Different screen result')
