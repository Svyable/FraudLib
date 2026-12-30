"""Validate catalog event identities and recover article dates from the pinned RW release."""
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

DOCS = Path(__file__).resolve().parents[2] / 'docs'


def load(name):
    return json.loads(gzip.decompress((DOCS / name).read_bytes()))


def date_table(rev, expected):
    # A network outage leaves year bounds available. Never mix in another revision.
    urls = [
        f'https://gitlab.com/crossref/retraction-watch-data/-/raw/{rev}/retraction_watch.csv',
        'https://gitlab.com/api/v4/projects/crossref%2Fretraction-watch-data/repository/files/retraction_watch.csv/raw?ref=' + rev,
    ]
    for url in urls:
        try:
            raw = subprocess.check_output(['curl', '-fsSL', '--max-time', '42',
                '--max-filesize', '220000000', '--proto', '=https', '--proto-redir', '=https', url])
        except subprocess.CalledProcessError:
            continue
        if hashlib.sha256(raw).hexdigest() != expected:
            continue
        result = {}
        for record in csv.DictReader(io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8-sig', newline='')):
            key = int(record['Record ID'])
            if key in result:
                raise ValueError('duplicate date record')
            try:
                result[key] = dt.datetime.strptime(record['OriginalPaperDate'].split()[0], '%m/%d/%Y').date().isoformat()
            except (IndexError, ValueError):
                result[key] = None
        return result, url
    return {}, None


def main():
    catalog = load('world-links.gz')
    source = load('network.gz')['feeds']['rw']
    rev = source['revision']
    if rev != catalog['revision'] or not re.fullmatch('[0-9a-f]{40}', rev):
        raise ValueError('Run before daily restoration. Different catalog revisions.')
    rows = {r[0]: r for r in source['rows']}
    if len(rows) != len(source['rows']):
        raise ValueError('duplicate event')
    expected = source['sha256']
    table, url = date_table(rev, expected)
    dates = {}
    for doi, work, places, events, *_ in catalog['rows']:
        for key, kind, when, notice, journal, pmid, np in events:
            row = rows[key]
            if [doi, pmid, notice, np, kind] != row[1:6] or (when and when != row[6]):
                raise ValueError('article and notice identity mismatch')
            if key in dates:
                raise ValueError('duplicate projection')
            year = row[11] if when else None
            date = table.get(key) if year else None
            if date and int(date[:4]) != year:
                raise ValueError('conflicting paper years')
            dates[key] = date or (str(year) if year else None)
    obj = dict(revision=rev, sha256=expected, source=url, dates=dates)
    (DOCS/'accountability.json').write_text(json.dumps(obj, separators=(',', ':')) + '\n', encoding='utf-8')
    print('Accountability date coverage', sum(len(d or '') == 10 for d in dates.values()), 'exact,',
          sum(len(d or '') == 4 for d in dates.values()), 'year only,', len(dates), 'events')


if __name__ == '__main__':
    main()
