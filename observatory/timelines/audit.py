"""Recompute the two published comparisons from raw records in Python."""
import gzip
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import median

data = json.loads(gzip.decompress(Path('docs/observatory-data.gz').read_bytes()))
out = json.loads(Path('docs/timelines/data.json').read_bytes())
blocked = set(json.loads(Path('observatory/economics/references.json').read_bytes())['excluded'])
rows = [r for r in data['rows'] if r[0] not in blocked and not (r[3] and r[3] == r[5])]
mapping = defaultdict(set)
for r in rows:
    if r[2] and r[3]:
        mapping['d'+r[2]].add('p'+r[3])
        mapping['p'+r[3]].add('d'+r[2])
groups = defaultdict(list)
for r in rows:
    keys = {prefix+v for prefix,v in [('d',r[2]),('p',r[3])] if v}
    if not keys:
        continue
    neighbors = keys.union(*(mapping[k] for k in keys))
    if any(len(mapping[k]) > 1 for k in neighbors):
        continue
    groups[min(neighbors)].append(r)
for first in ('Expression of concern','Correction'):
    intervals = {}
    for group in groups.values():
        if len(group) != 2:
            continue
        a,b = sorted(group,key=lambda r:r[7])
        if (a[6],b[6]) != (first,'Retraction') or a[7] == b[7]:
            continue
        if 'Date of Article and/or Notice Unknown' in a[10]+b[10]:
            continue
        intervals[a[0],b[0]] = (date.fromisoformat(b[7])-date.fromisoformat(a[7])).days
    actual = {tuple(e['id'] for e in g['events']):g['days'] for g in out['histories']
              if g['days'] and [e['type'] for e in g['events']] == [first,'Retraction']}
    assert actual == intervals
    print(first,len(intervals),median(intervals.values()),sum(x>=365 for x in intervals.values()))
ids = [e['id'] for g in out['histories'] for e in g['events']]
assert sorted(ids) == sorted(r[0] for r in data['rows'])
events = {r[3]:r[7] for r in rows if r[6]=='Retraction' and r[3]}
links = [(core,events[str(pid)],aid) for core,pid,aid in data['nih']['wider'] if str(pid) in events]
assert len(links)==5
cores = {core for core,_,_ in links}
expected = {a['id']:a['usd'] for a in data['nih']['applications'] if a['core'] in cores}
assert expected == {a['id']:a['usd'] for a in out['applications']}
assert sum(expected[i] for i in {aid for _,_,aid in links}) == 4138826
