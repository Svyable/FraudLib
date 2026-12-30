"""Reconstruct PMC11025279.1 Figures 3 and 8 from integer arm counts.

Run with no arguments for the checks, --json to print the full result or
--sources CACHE to download and check versioned JATS and figure digests.
"""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F
from hashlib import sha256
import json
from math import erfc, exp, fsum, log, sqrt
from pathlib import Path
from statistics import NormalDist
from urllib.request import urlopen
import xml.etree.ElementTree as ET
import re

FIG = Path(__file__).with_name('figure3.csv')
KEYS = ('arm_events', 'arm_n', 'control_events', 'control_n')
Z = NormalDist().inv_cdf(.975)
SOURCES = {
    'PMC11025279.1/PMC11025279.1.xml': '66ac7709b7352540c277c3b2434f154d47f5c42043471080573459841ba2ffc7',
    'PMC11025279.1/40001_2024_1838_Fig3_HTML.jpg': 'e8208100bd9f899ea04daee61dc81c288fec3781a07b210940002446d81f3e53',
    'PMC11025279.1/40001_2024_1838_Fig8_HTML.jpg': 'edcda1943f2f6b761bf3c6e1cd59cb9ef6efc980fb46700e7bbe14a6e0f678a9',
    'PMC7444346.1/PMC7444346.1.xml': 'dce3fc84b5ae157337dfec7823dc9e8fe9471962a5c7773749e7fc4d6c74b579',
    'PMC7235357.1/PMC7235357.1.xml': 'eb27fad72641bd0c9ec2a1716c8c0764ed479dfaefcfb145b3f16938285df4d5',
}


def read():
    with FIG.open(encoding='utf-8', newline='') as f:
        return [{k: v if k=='subgroup' else float(v) if k.startswith('printed_') else int(v)
                 for k,v in row.items()} for row in csv.DictReader(f)]


def components(row):
    a,n,b,m = (row[k] for k in KEYS)
    if not (0 <= a < n and 0 <= b < m and a+b > 0):
        raise ValueError('Expected positive nonevent counts and at least one event')
    if not min(a,b):
        a,b,n,m = a+F(1,2),b+F(1,2),n+1,m+1
    r,s = F(a*m,n+m),F(b*n,n+m)
    v = F((a+b)*n*m-a*b*(n+m),(n+m)**2)
    weight = 1/(1/a-1/n+1/b-1/m)
    return r,s,v,log(r/s),float(weight)


def pool(rows):
    if not rows:
        raise ValueError('Empty comparison')
    points = [components(row) for row in rows]
    r,s,v = [sum(p[i] for p in points) for i in range(3)]
    rr = float(r/s)
    mu,se = log(rr),sqrt(v/(r*s))
    q = fsum(w*(y-mu)**2 for _,_,_,y,w in points)
    z = abs(mu)/se
    totals = {k:sum(row[k] for row in rows) for k in KEYS}
    return dict(**totals, k=len(rows), n=totals['arm_n']+totals['control_n'],
                rr=rr, lo=exp(mu-Z*se), hi=exp(mu+Z*se), z=z, p=erfc(z/sqrt(2)),
                q=q, i2=100*max(0,1-(len(rows)-1)/q) if q else 0)


def display(value,places=2):
    return float(Decimal(str(value)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP))


def rounded(result):
    return tuple(display(result[k]) for k in ('rr','lo','hi'))


def build():
    rows = read()
    def without(*omit):
        return pool([r for r in rows if r['ref'] not in omit])
    scenarios = {name:without(*refs) for name,refs in {
        'all':(), 'omit16':(16,), 'omit35':(35,), 'omit_both':(16,35),
        'omit29':(29,), 'omit20':(20,), 'omit16_20_35':(16,20,35)}.items()}
    scenarios['total35'] = pool([dict(r,arm_events=20,control_events=36) if r['ref']==35 else r
                                 for r in rows])
    scenarios['subgroup'] = pool([r for r in rows if r['subgroup']!='omitted'])
    for group in ('general','non-general'):
        scenarios[group] = pool([r for r in rows if r['subgroup']==group])
    trials = [dict(row=r['row'],ref=r['ref'],**without(r['ref'])) for r in rows]
    matches = [t['ref'] for t in trials if t['n']==4304 and t['k']==19 and
               rounded(t)==(.54,.46,.64)]
    return dict(rows=rows,scenarios=scenarios,leave_one_out=trials,matches=matches)


def check(report):
    rows = report['rows']
    assert [r['row'] for r in rows]==list(range(1,21))
    assert sorted(r['ref'] for r in rows)==[15,16,*range(18,36)]
    assert [r['ref'] for r in rows if r['subgroup']=='omitted']==[21,35]
    weights = [components(r)[1] for r in rows]
    for row,w in zip(rows,weights):
        assert rounded(pool([row]))==tuple(row['printed_'+k] for k in ('rr','lo','hi')),row['ref']
        assert display(float(100*w/sum(weights)),1)==row['printed_weight'],row['ref']
    scenarios = report['scenarios']
    for key,cells,summary,q,z in [
        ('all',(212,2358,380,2312),(.55,.47,.64),19.49,7.61),
        ('subgroup',(195,2215,349,2170),(.55,.47,.64),18.38,7.29),
        ('general',(146,1419,256,1376),(.56,.46,.67),17.60,6.18),
        ('non-general',(49,796,93,794),(.53,.38,.73),.69,3.88)]:
        s = scenarios[key]
        assert tuple(s[k] for k in KEYS)==cells and rounded(s)==summary,(key,s)
        assert display(s['q'])==q and display(s['z'])==z,(key,s)
    assert report['matches']==[29]
    assert [r['ref'] for r in report['leave_one_out'] if r['n']==4304]==[29]
    assert [r['ref'] for r in report['leave_one_out'] if rounded(r)==(.54,.46,.64)]==[29]
    assert scenarios['omit_both']['n']==4324
    assert all(s['hi']<1 for s in [*scenarios.values(),*report['leave_one_out']])


def verify_sources(cache):
    """No unpinned XML is parsed. The figure transcription is still manual."""
    cache.mkdir(parents=True,exist_ok=True)
    docs = {}
    for path,digest in SOURCES.items():
        target = cache/Path(path).name
        if target.exists():
            raw = target.read_bytes()
        else:
            with urlopen('https://pmc-oa-opendata.s3.amazonaws.com/'+path,timeout=45) as f:
                raw = f.read(12_000_001)
        if sha256(raw).hexdigest()!=digest:
            raise ValueError('Unexpected source digest '+path)
        if not target.exists():
            target.write_bytes(raw)
        if path.endswith('.xml'):
            docs[path.split('.')[0]] = ET.fromstring(raw)
    def text(node):
        return ' '.join(''.join(node.itertext()).split())
    def table(pid,name):
        block = next(n for n in docs[pid].iter('table-wrap')
                     if text(n.find('label')).strip('.')==name)
        return [[text(c) for c in tr] for tr in block.iter('tr')]
    source = table('PMC11025279','Table 1')
    study = [(int(re.search(r'\[(\d+)\]',r[0])[1]),*map(int,re.findall(r'\d+',r[3])))
             for r in source if 'POD' in r[-2]]
    assert sorted(study)==sorted((r['table_ref'],r['arm_n'],r['control_n']) for r in read())
    assert any('4304' in text(n) and '19 trials' in text(n) and '0.54' in text(n)
               for n in docs['PMC11025279'].iter('p'))
    assert any(r[0]=='POD' and '4304' in r[1] and '0.55' in r[2]
               for r in table('PMC11025279','Table 2'))
    assert any(r[:3]==['POD','4 (7.5)','6 (11.3)'] for r in table('PMC7444346','Table V'))
    source35 = table('PMC7235357','Table 2')
    assert any(r[:3]==['T1','31 (25.8%)','16 (13.3%)'] for r in source35)
    assert any(r[:3]==['Total','36 (30.0%)','20 (16.7%)'] for r in source35)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--sources',type=Path,metavar='CACHE')
    args = parser.parse_args()
    if args.sources:
        verify_sources(args.sources)
    report = build()
    check(report)
    if args.json:
        print(json.dumps(report,allow_nan=False))
    else:
        print('Verified 20 rows, Figure 8 subgroups and one-row omissions.')
