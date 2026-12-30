# SPDX-License-Identifier: 0BSD
"""Audit the saved screen without accessing the network."""
import gzip
import hashlib
import json
import math
from pathlib import Path
from collections import Counter

base=Path(__file__).resolve().parent
raw=gzip.decompress((base/'measurements.jsonl.gz').read_bytes())
assert hashlib.sha256(raw).hexdigest()=='d727c8441afe95e8eb06f0e320edbad1e035511a530f6e8ef2a010b2c17a787d'
inventory={}
counts=Counter()
across=[]
articles=set()
for line in raw.splitlines():
    pmc,code,figs,hits=json.loads(line)
    assert code not in articles
    articles.add(code)
    counts['covered']+=any(len(h)==64 for h in figs.values())
    for key,h in figs.items():
        assert h=='404' or (len(h)==64 and int(h,16)>=0)
        inventory[pmc,code+'.g'+key]=h
        counts['404' if h=='404' else 'decoded']+=1
    for score,article,i,j,gray,high,texture,x,y,n,m in hits:
        assert article==code and len(figs[i])==len(figs[j])==64
        assert n>=7 and all(math.isfinite(v) for row in m for v in row)
        assert abs(score-min(gray,high)*min(1,texture/.72))<.00025
        counts['within' if i==j else 'between']+=1
        if i!=j:
            across.append((n,article,i,j))
assert len(articles)==626 and len(inventory)==4011
assert counts==Counter(covered=623,decoded=3984,within=9561,between=4437,**{'404':27})
assert max(across)==(948,'pone.0028837','005','006')
selected=set()
for line in (base/'inputs.tsv').read_text().splitlines():
    pmc,name,h=line.split()
    assert inventory[pmc,name]==h and len(h)==64
    selected.add((pmc,name))
assert len(selected)==47
print('Snapshot and selected input checks passed',counts)

links=base/'links.txt'
assert hashlib.sha256(links.read_bytes()).hexdigest()=='b343ed012cec9cfed5ab6aa043f77a55f1524a093c28d6f58c750c76b5497d4b'
rows=[line.split() for line in links.read_text().splitlines()]
papers={x[1]:x[2] for x in rows if x[0]=='PAPER'}
assert set(papers.values())=={'10.1371/journal.'+name.split('.g')[0] for _,name in selected}
apps={x[1]:x for x in rows if x[0]=='APPLICATION'}
ptr=[(p,a,c) for tag,p,a,c in (x for x in rows if x[0]=='POINTER')]
assert len(papers)==25 and len(ptr)==64 and len(set(ptr))==64
assert len({p for p,a,c in ptr})==24
assert len(apps)==62 and set(apps)=={a for p,a,c in ptr}
assert all(p in papers and apps[a][3]==c for p,a,c in ptr)
assert sum(int(x[5]) for x in apps.values())==79360244
assert papers['22911754'].endswith('.0041171')
assert [x for x in ptr if x[0]=='22911754']==[('22911754','8130662','R01GM059802')]
assert apps['8130662'][2:6]==['5R01GM059802-09','R01GM059802','2011','323320']
print('25 articles, 64 links to 62 applications, 24 linked PMIDs')
