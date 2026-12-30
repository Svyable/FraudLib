"""Independent person-state enumeration, arithmetic and versioned graph checks."""
import csv
from fractions import Fraction as F
from itertools import combinations_with_replacement
import json
from pathlib import Path
from collections import defaultdict

def feasible(a,d,e,o,r,k):
    if not (d<=e<=a+d and k<=r<=o and r-k+e<=a+d):
        return set()
    return set(range(max(0,o-d,r-k),min(o,a,r-k+e-d)+1))

def histories():
    # Contributions (living, dead, ever event, OS risk, PFS risk, later event, long living).
    # Follow-up ends by landmark or beyond it. First event precedes or follows landmark.
    people=[
        (1,0,0,0,0,0,0), (1,0,0,1,1,0,1),
        (1,0,1,0,0,0,0), (1,0,1,1,0,0,1), (1,0,1,1,1,1,1),
        (0,1,1,0,0,0,0), (0,1,1,1,0,0,0), (0,1,1,1,1,1,0)]
    observed=defaultdict(set)
    for n in range(1,9):
        for cases in combinations_with_replacement(people,n):
            *key,l=map(sum,zip(*cases))
            observed[tuple(key)].add(l)
    for key,actual in observed.items():
        assert feasible(*key)==actual,(key,actual)
    for n in range(1,6):
        for d in range(n+1):
            from itertools import product
            for rest in product(range(n+1),repeat=4):
                key=(n-d,d,*rest)
                assert feasible(*key)==observed.get(key,set())
    print('Independent aggregate signatures',len(observed))

def replay(data):
    with open('docs/curve-audit.json') as src:
        source,=[s for s in json.load(src)['sources'] if s[0]=='PMC12947078']
    assert source[1]==['NCT00006721'] and source[3]==data['figureHash']
    os,pfs,*arms=source[-1]
    assert os==[x+y for x,y in zip(*arms[:2],strict=True)]
    assert pfs==[x+y for x,y in zip(*arms[2:],strict=True)]
    n=os[0]
    e=sum(data['eventCounts'])
    d=sum(data['deaths'])
    a=n-d
    assert (a,d,e)==(360,171,316)
    def matches(x,n,pct):
        return abs(F(100*x,n)-pct)<=F(1,2)
    assert not any(all(matches(x,m,p) for x,p in zip(data['eventCounts'],data['eventPrinted']))
                   for m in range(262,1000))
    assert [round(F(100*x,e)) for x in data['eventCounts']]==[83,13,4]
    cells=[[n-e,e-d,d]]
    for j,h in enumerate(data['landmarks']):
        o,r,k=os[j+2],pfs[j+2],sum(data['eventCounts'][j+1:])
        assert (o,r,k)==(h['os'],h['pfs'],h['late'])
        l=h['living']
        vals=feasible(a,d,e,o,r,k)
        expected=[x for x in range(a+1) if matches(x,a,h['printed'])]
        assert l in vals and l not in expected
        assert (min(vals),max(vals))==tuple(h['feasible'])
        assert (min(expected),max(expected))==tuple(h['required'])
        assert (l in vals and not vals.intersection(expected))==(j==0)
        cells.append([r-k,l-r+k,o-l])
        print(h['years'],min(vals),max(vals),expected,round(100*l/a,2))
    cells.append([0,0,0])
    matrix=[[x-y for x,y in zip(u,v)] for u,v in zip(cells,cells[1:])]
    assert matrix==data['reconstructed']
    assert min(map(min,matrix))>=0
    # Check cumulative capacity to place first events at or before last contact.
    assert [sum(row) for row in matrix]==[149,143,239]
    ceiling=[v+w for _,v,w in matrix]
    first,second,third=data['eventCounts']
    assert sum(ceiling)==e and third<=ceiling[2] and third+second<=sum(ceiling[1:])
    with open('docs/trial-risk.csv') as roster:
        ids={x['nct'] for x in csv.DictReader(roster)}
    assert len(ids)==4465
    for n,edges in data['queue'].items():
        assert n in ids and len({p for p,y,k in edges})==len(edges)
        first=min(y for p,y,k in edges)
        assert any(y>first and len(k)>1 for p,y,k in edges)
        assert all(p.isdigit() and len(str(y))==4 and k[0] in 'DR' and set(k[1:])<=set('FSQN') for p,y,k in edges)
    assert len(data['queue'])==159 and sum(map(len,data['queue'].values()))==874
    assert len({p for edges in data['queue'].values() for p,_,_ in edges})==836
    for tag in 'FSQN':
        assert data['counts'][tag]==sum(any(tag in k and y>min(z[1] for z in edges)
            for p,y,k in edges) for edges in data['queue'].values())
    graph=data['graph']
    ids={p for p,_,_ in data['queue'][graph['trial']]}
    for report in data['reports']:
        assert str(report['pmid']) in ids
        for k in ('pfs','os'):
            edge,=[x for x in graph['edges'] if x['type']=='armComparison' and
                   'PMID:'+str(report['pmid']) in x['vertices'] and 'endpoint:'+k in x['vertices']]
            assert [*edge['ratesPercent'],edge['pReported']]==report[k]
    print('Linked trial candidates',len(data['queue']))

if __name__=='__main__':
    histories()
    replay(json.loads(Path('docs/evidence-map.json').read_text()))
