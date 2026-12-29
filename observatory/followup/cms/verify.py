"""Verify page coverage and compute private trial aggregates and public margins."""
import argparse
import json
import os
from pathlib import Path
import re

from collect import (DATASETS, LIMIT, RELEASE, plan, query, read_ids, require)


def add(group, amount):
    group['rows'] += 1
    group['cents'] += amount


def empty():
    return {'rows': 0, 'cents': 0}


def summary():
    return dict(empty(), byYear={}, byRecipientType={}, byPayer={})


def update(group, year, kind, payer, name, amount):
    add(group, amount)
    add(group['byYear'].setdefault(str(year), empty()), amount)
    add(group['byRecipientType'].setdefault(kind, empty()), amount)
    info = group['byPayer'].setdefault(payer, dict(empty(), names=[]))
    if name not in info['names']:
        info['names'].append(name)
    add(info, amount)


def reconcile(group):
    for axis in ('byYear', 'byRecipientType', 'byPayer'):
        for key in ('rows', 'cents'):
            require(sum(g[key] for g in group[axis].values()) == group[key], 'unbalanced margins')


def compute(ids, folder):
    seen, pages, receipts = set(), set(), []
    result = {k: summary() for k in ids}
    total = summary()
    total['byYear'] = {str(y): empty() for y in DATASETS}
    for year, batch, keys in plan(ids):
        offset, count = 0, None
        while True:
            path = folder / f'{year}-{batch}-{offset}.json'
            pages.add(path)
            item = json.loads(path.read_text())
            rows = item.pop('rows')
            require(item['url'] == query(year, keys, offset) and item['dataset'] == DATASETS[year]
                    and item['year'] == year and item['offset'] == offset
                    and re.fullmatch('[a-f0-9]{64}', item['sha256']), 'wrong query receipt')
            if count is None:
                count = item['total']
            require(type(count) is int and count == item['total'] and count >= offset and
                    len(rows) == min(count-offset, LIMIT), 'incomplete page')
            receipts.append(dict(item, rows=len(rows), trials=len(keys)))
            for key, trial, amount, kind, payer, name in rows:
                require(re.fullmatch('[a-f0-9]{64}', key) and key not in seen, 'duplicate payment')
                seen.add(key)
                require(trial in keys and type(amount) is int and amount >= 0 and
                        re.fullmatch('[0-9]+', payer) and name and kind, 'bad projection')
                update(result[trial], year, kind, payer, name, amount)
                update(total, year, kind, payer, name, amount)
            offset += len(rows)
            if offset == count:
                break
    require(set(folder.glob('*.json')) == pages, 'unexpected extra page')
    for group in [total, *result.values()]:
        reconcile(group)
    require(total['rows'] == len(seen) == sum(r['rows'] for r in receipts)
            == sum(g['rows'] for g in result.values()) and
            total['cents'] == sum(g['cents'] for g in result.values()), 'trial totals mismatch')
    total['trials'] = len(ids)
    total['matched'] = sum(g['rows'] > 0 for g in result.values())
    total['queries'] = len(receipts)
    total['release'] = RELEASE
    return result, receipts, total


def public(total):
    # No trial identifiers, payer names, transfer IDs or query URLs.
    return {k: v for k, v in total.items() if k != 'byPayer'} | {'payerCount': len(total['byPayer'])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('queue', type=Path)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    if args.private.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        parser.error('use a private directory outside this repository')
    result, receipts, total = compute(read_ids(args.queue), args.private/'pages')
    for name, data in [('result', result), ('receipts', receipts), ('total', total),
                       ('summary', public(total))]:
        with (args.private / f'{name}.json').open('x', encoding='utf-8') as f:
            print(json.dumps(data, indent=2, sort_keys=True), file=f)
    print(public(total))
