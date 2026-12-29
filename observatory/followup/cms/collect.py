"""Screen an explicit private queue against CMS research records with exact trial IDs."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'a4'))
from fetch import DATASETS, RELEASE, ROOT, TRIAL_FIELD, PAYER_FIELD, cents, require

BATCH = 110
LIMIT = 500
FIELDS = ['record_id', 'program_year', TRIAL_FIELD, 'total_amount_of_payment_usdollars',
          'covered_recipient_type', 'payment_publication_date', PAYER_FIELD+'name', PAYER_FIELD+'id']


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def query(year, ids, offset):
    q = {'conditions[0][property]': TRIAL_FIELD, 'conditions[0][operator]': 'in',
         'limit': LIMIT, 'offset': offset}
    q.update({f'conditions[0][value][{j}]': k for j, k in enumerate(ids)})
    q.update({f'properties[{j}]': k for j, k in enumerate(FIELDS)})
    return ROOT + DATASETS[year] + '/0?' + urlencode(q)


def read_ids(queue):
    ids = sorted(x['id'] for x in json.loads(queue.read_text()))
    require(len(ids) == len(set(ids)) == 511 and
            all(re.fullmatch('NCT[0-9]{8}', k) for k in ids), 'review queue mismatch')
    return ids


def get_raw(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=120) as stream:
                require(stream.status == 200 and stream.geturl() == url, 'unexpected response')
                return stream.read()
        except (URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def project(data, year, ids, offset):
    q, rows, n = data['query'], data['results'], data['count']
    expected = [dict(property=TRIAL_FIELD, operator='in', value=ids)]
    require(q['conditions'] == expected and q['properties'] == FIELDS and q['offset'] == offset
            and q['limit'] == LIMIT and q['count'] is True and q['results'] is True, 'wrong query')
    require(type(n) is int and n >= offset and len(rows) == min(n-offset, LIMIT),
            'invalid page count')
    selected = []
    for row in rows:
        require(set(row) == set(FIELDS) and row['program_year'] == str(year) and
                row[TRIAL_FIELD] in ids and row['payment_publication_date'] == RELEASE and
                re.fullmatch('[1-9][0-9]*', row['record_id']), 'unexpected record')
        payer = row[PAYER_FIELD+'id']
        name = row[PAYER_FIELD+'name']
        kind = row['covered_recipient_type']
        require(re.fullmatch('[0-9]+', payer) and name and kind, 'incomplete payer or recipient class')
        key = digest((DATASETS[year] + ':' + row['record_id']).encode())
        selected.append([key, row[TRIAL_FIELD], cents(row['total_amount_of_payment_usdollars']),
                         kind, payer, name])
    return n, selected


def collect(year, batch, ids, folder):
    offset, expected = 0, None
    while True:
        url = query(year, ids, offset)
        path = folder/f'{year}-{batch}-{offset}.json'
        if path.exists():
            item = json.loads(path.read_text())
            require(item['url'] == url, 'capture mismatch')
        else:
            raw = get_raw(url)
            count, rows = project(json.loads(raw), year, ids, offset)
            item = dict(url=url, sha256=digest(raw), year=year, total=count,
                        offset=offset, rows=rows, dataset=DATASETS[year],
                        retrieved=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
            with path.open('x') as f:
                json.dump(item, f)
        if expected is None:
            expected = item['total']
        require(expected == item['total'] and len(item['rows']) == min(expected-offset, LIMIT),
                'page coverage changed')
        offset += len(item['rows'])
        if offset == expected:
            return year, batch, offset


def plan(ids):
    return [(year, i, ids[i:i+BATCH]) for year in DATASETS for i in range(0, len(ids), BATCH)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('queue', type=Path)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    if args.private.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        parser.error('use a private directory outside this repository')
    ids = read_ids(args.queue)
    folder = args.private / 'pages'
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(collect, *item, folder) for item in plan(ids)]
        for f in as_completed(jobs):
            print(*f.result(), flush=True)
