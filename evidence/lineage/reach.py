"""Read all reported endpoint totals and check necessary participant capacities."""
import argparse
from pathlib import Path
import re
import json
from network import fetch,HERE,DOCS

LABELS=['MMSE day 1','MMSE day 3','MMSE day 7','IL-6','TNF-α']


def expand(s):
    ids=[]
    for part in s.split(','):
        start,*end=map(int,re.split('[–-]',part))
        if end:
            assert len(end)==1 and start<end[0]
            ids.extend(range(start,end[0]+1))
        else:
            ids.append(start)
    assert len(ids)==len(set(ids))
    return ids


def extract(cache):
    pid='PMC11346340'
    sha=next(x['sha256'] for x in json.loads((HERE/'downstream.json').read_text()) if x['pmcid']==pid)
    fetch.get(cache,pid,sha)
    t=fetch.parse((cache/(pid+'.xml')).read_bytes(),pid)
    def txt(node):
        return ' '.join(''.join(node.itertext()).split())
    counts={}
    table=t.find('.//table-wrap')
    for tr in table.iter('tr'):
        key=re.search(r'\((\d{2})\)$',txt(tr[0]))
        if key:
            counts[key[1]]=list(map(int,txt(tr[2]).split('/')))
    assert list(map(int,counts))==list(range(14,43))
    endpoints=[]
    for p in t.iterfind('body//p'):
        m=re.search(r'studies \(([0-9, –-]+)\) involving ([0-9,]+) patients',txt(p))
        if m:
            label=LABELS[len(endpoints)]
            assert label.split()[0] in txt(p)
            if label.startswith('MMSE'):
                assert label[5:] in txt(p)
            endpoints.append(dict(label=label,refs=expand(m[1]),n=int(m[2].replace(',',''))))
    return dict(arms=counts,outcomes=endpoints,sha256=sha)


def analyze(d):
    counts=d['arms']
    assert counts['25']==[30]*4 and counts['26']==[20]*4
    assert [row['label'] for row in d['outcomes']]==LABELS
    lean=(HERE/'Overlap.lean').read_text().split('theorem jointMinimum')[1].split(':=')[0]
    for row,size in zip(d['outcomes'],[20,13,10,10,9],strict=True):
        refs=row['refs']
        assert {25,26}<=set(refs) and len(refs)==size==len(set(refs))
        other=sum(sum(counts[str(i)]) for i in refs if i not in (25,26))
        assert f"Fits {row['n']} {other} u" in lean,(row,other)
        row.update(other=other,required=max(0,row['n']-other))
    assert max(r['required'] for r in d['outcomes'])==195
    assert sum(r['required']>120 for r in d['outcomes'])==4
    return d


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    path=DOCS/'reach.json'
    data=analyze(extract(args.cache) if args.cache else json.loads(path.read_text()))
    if args.write and args.cache:
        path.write_text(json.dumps(data,indent=2)+'\n')
    assert json.loads(path.read_text())==data
    print([(r['label'],r['other'],r['required']) for r in data['outcomes']])
