"""Rebuild numeric cells from publisher PDF and PMC JATS. No patient data."""
import argparse
from functools import lru_cache
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen
import baseline
from network import DOCS, HERE, screen, fetch

PDF='https://www.j-smu.com/CN/article/downloadArticleFile.do?attachType=PDF&id=18300'
PDF_SHA='464d21290bb1e134c1abe1040f579d826fc7c771e315038bb20a401968228300'
XML_SHA='d6a2d175dcc55d5baaa116d56e2db116abbbcac5b29a4435b1bf957c54699620'
GROUPS=['Control','S','M','L']
CELL=re.compile(r'(\d+(?:\.\d+)?)[ ]*±[ ]*(\d+(?:\.\d+)?)')
EVENT=re.compile(r'(\d+)\s*\(\d+\.\d+\)')
BASE=re.compile(r'\d+(?:/\d+){1,2}|\d+\.\d+±\d+\.\d+')


def block(text,pattern,width):
    data={}
    for m in re.finditer(r'(?ms)^[ \t]*(Control|S|M|L)\s+(.*?)(?=^[ \t]*(?:Control|S|M|L)\s+|\Z)',text):
        data[m[1]]=pattern.findall(m[2])
    assert sorted(data)==sorted(GROUPS) and all(len(v)==width for v in data.values()),data
    return data


def extract(cache):
    cache.mkdir(exist_ok=True,parents=True)
    pdf=cache/'trial25.pdf'
    if not pdf.exists():
        with urlopen(PDF,timeout=60) as response:
            raw=response.read(15_000_001)
        if hashlib.sha256(raw).hexdigest()!=PDF_SHA:
            raise ValueError('Publisher file changed')
        pdf.write_bytes(raw)
    if screen.digest(pdf)!=PDF_SHA:
        raise ValueError('Unexpected PDF')
    text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],timeout=30).decode()
    demo=BASE.findall(re.sub(r'\s*±\s*','±',text.split('Age (years)')[1].split('2.2 ')[0]))
    assert len(demo)==24
    a=block(text.split('Tab.2 Mini')[1].split('MMSE: Mini')[0],CELL,4)
    ea=block(text.split('Tab3 Incidence')[1].split('D1:')[0],EVENT,3)
    fetch.get(cache,'PMC8457728',XML_SHA)
    t=fetch.parse((cache/'PMC8457728.xml').read_bytes(),'PMC8457728')
    tables=[[[''.join(c.itertext()).strip() for c in r] for r in tw.iter('tr')] for tw in t.iter('table-wrap')]
    demo2=[re.sub(r'\s+','',c) for r in tables[0][1:7] for c in r[1:5]]
    assert demo2==demo
    printed_p=[r[5] for r in tables[0][1:7]]
    pdf_rows=text.split('Age (years)')[1].split('Operative time (h)')[0]
    pdf_p=re.findall(r'0[.]\d{3}\s*$',pdf_rows,re.M)
    last=text.split('Operative time (h)')[1].splitlines()[0].split()[-1]
    assert [s.strip() for s in pdf_p]+['',last]==printed_p
    b={r[0]:[CELL.search(c).groups() for c in r[1:]] for r in tables[1][2:]}
    eb={r[0]:[EVENT.search(c)[1] for c in r[1:]] for r in tables[2][2:]}
    assert ea==eb
    record=next(x for x in json.loads((HERE/'downstream.json').read_text()) if x['pmcid']=='PMC11346340')
    fetch.get(cache,record['pmcid'],record['sha256'])
    review=fetch.parse((cache/'PMC11346340.xml').read_bytes(),'PMC11346340')
    counts=[]
    for ref in ['ref25','ref26']:
        row,=review.xpath('//table-wrap//tr[.//xref[@rid=$rid]]',rid=ref)
        counts.append(''.join(row[2].itertext()).strip())
    assert counts==['30/30/30/30','20/20/20/20']
    return json.loads(json.dumps(dict(baseline=demo,printed_p=printed_p,groups=GROUPS,events=ea,
                    tests={'25':a,'26':b},review_counts=counts,pdf=PDF_SHA,xml=XML_SHA)))


@lru_cache(None)
def moments(n,ceiling):
    """For each sum of n integer deficits from 30, bit q marks attainable sum of squares q."""
    dp=[1]
    for _ in range(n):
        out=[0]*(len(dp)+ceiling)
        for t,mask in enumerate(dp):
            for x in range(ceiling+1):
                out[t+x]|=mask<<(x*x)
        dp=out
    return dp


def limits(text):
    unit=10**len(text.partition('.')[2])
    obj=int(text.replace('.',''))
    return 2*obj-1,2*obj+1,2*unit


def feasible(mean,sd,floor=0,n=30,population=False):
    """Closed half-unit intervals. The denominator is n or n−1."""
    a,b,u=limits(mean)
    c,d,v=limits(sd)
    scale=n*(n if population else n-1)
    for t,mask in enumerate(moments(n,30-floor)):
        if a*n<=u*(30*n-t)<=b*n:
            low=(max(c,0)**2*scale+v*v*t*t+n*v*v-1)//(n*v*v)
            high=(d*d*scale+v*v*t*t)//(n*v*v)
            if high>=low and ((mask>>low)&((1<<(high-low+1))-1)):
                return True
    return False


def verify(data):
    first,second=data['tests']['25'],data['tests']['26']
    assert len(data['baseline'])==24 and len(data['events'])==4
    assert all(len(data['events'][g])==3 for g in GROUPS)
    comparisons=[(a,b) for g in GROUPS for a,b in zip(first[g],second[g],strict=True)]
    assert len(comparisons)==16
    assert sum(a[0]==b[0] for a,b in comparisons)==14
    assert all(a[1]!=b[1] for a,b in comparisons)
    assert first['S'][0]==['27.6','0.4'] and second['S'][0]==['27.6','3.2']
    for n in range(1,6):
        for cap in range(5):
            possible={(sum(xs),sum(x*x for x in xs)) for xs in product(range(cap+1),repeat=n)}
            assert possible=={(t,q) for t,m in enumerate(moments(n,cap))
                              for q in range(m.bit_length()) if m>>q&1}
    for pop in (True,False):
        assert not feasible(*first['S'][0],population=pop)
        assert not feasible(*second['S'][0],floor=24,population=pop)
        assert feasible(*second['S'][0],floor=0,population=pop)
    checks=[]
    for report,tests in data['tests'].items():
        for group in GROUPS:
            for day,entry in zip([0,1,3,7],tests[group],strict=True):
                checks.append(dict(report=report,group=group,day=day,compatible=feasible(*entry),
                                    restricted=feasible(*entry,floor=24 if day==0 else 0)))
    return checks


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    path=DOCS/'scores.json'
    data=extract(args.cache) if args.cache else json.loads(path.read_text())
    data['checks']=verify(data)
    data['anova']=baseline.check(data)
    if args.cache and args.write:
        path.write_text(json.dumps(data,indent=2)+'\n')
    assert json.loads(path.read_text())==data
    print('Cell conflicts under the indicated assumptions:',[r for r in data['checks'] if not r['restricted']])
