"""Check the public projection offline, including exact totals and source order."""
import gzip
import json
import re
from collections import Counter
from pathlib import Path
from scan import REL

path = Path(__file__).resolve().parents[2]/'docs/pubmed.gz'
d = json.loads(gzip.decompress(path.read_bytes()))
assert set(d)=={'totals','tests','journals','flags','sources','notices'}
assert [s['file'] for s in d['sources']]==[f'pubmed26n{i}.xml.gz' for i in range(1766,1782)]
for s in d['sources']:
    assert set(s)=={'file','md5','sha256','size','articles','books','deletions','replaced','removed'}
    assert re.fullmatch('[0-9a-f]{32}',s['md5']) and re.fullmatch('[0-9a-f]{64}',s['sha256'])
assert d['totals']==dict(records=166320,abstracts=148243,tested=2502,outside=185,multiple=24,linked_outside=5)
assert d['tests']==dict(within=5840,outside=210,context=6)
assert sum(s['articles']-s['replaced']-s['removed'] for s in d['sources'])==d['totals']['records']
seen = set()
counts = Counter()
for pid,year,journal,flags,links in d['notices']:
    assert pid.isdecimal() and pid not in seen and flags
    seen.add(pid)
    assert (not year or year.isdecimal()) and isinstance(journal,str)
    assert flags==sorted(set(flags)) and set(flags)<=set(REL.values())
    assert all(k in flags and (not ref or ref.isdecimal()) for k,ref in links)
    counts.update(flags)
assert counts==d['flags'] and len(seen)==5163
print('Verified PubMed release', counts)
