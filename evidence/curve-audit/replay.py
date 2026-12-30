"""Exact arithmetic, linked inputs, and independent small-history tests."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
from read import figs

data=json.loads(Path('docs/curve-audit.json').read_text())
index=data['index']
assert [x[0] for x in index]==list(range(88))
assert sum(len(x[3]) for x in index)==116
assert sum(bool(x[3]) for x in index)==50
assert sum(len(x[-1]) for x in figs)==285
for i,w,h,hits in index:
    assert hits==sorted(set(hits)) and all(0<=k<len(figs[i][-1]) for k in hits)
for i,record in zip((8,9,71),data['sources'],strict=True):
    assert record==figs[i]

checks=[]
def pool(name,p,a,b):
    assert len(p)==len(a)==len(b)
    for j,(n,x,y) in enumerate(zip(p,a,b)):
        assert n==x+y,(name,j,n,x,y)
        checks.append((name,j,n))
def plus(a,b):
    return [x+y for x,y in zip(a,b,strict=True)]

g,go,p,po=figs[8][-1]
neg,no,pos,yo,gp,gn,pp,pn=figs[9][-1]
pool('G by MRD',g,gp,gn)
pool('P by MRD',p,pp,pn)
pool('MRD+ by arm',pos,gp,pp)
pool('MRD- by arm',neg,gn,pn)
pool('OS by MRD',plus(go,po),no,yo)
os,pfs,a,b,c,d=figs[71][-1]
pool('S0016 OS',os,a,b)
pool('S0016 PFS',pfs,c,d)
assert len(checks)==45
print('Matched risk cells',len(checks))

def simulate(n,ops):
    s=F(1)
    for op in ops:
        assert n>0
        if op=='E':
            s*=F(n-1,n)
        else:
            assert op=='C'
        n-=1
    return n,s
for n in range(1,10):
    for length in range(n):
        for ops in product('CE',repeat=length):
            r,s=simulate(n,ops)
            c0=ops.count('C')
            assert F(r,n-c0)<=s<=F(r+c0,n)
            assert simulate(n,sorted(ops))[1]==F(r,n-c0)

def witness(row,blocks,rounded):
    n=row[0]
    km=F(1)
    for (before,events,after),target in zip(blocks,row[1:3],strict=True):
        n,ratio=simulate(n,'C'*before+'E'*events+'C'*after)
        assert n==target
        km*=ratio
    assert abs(km*1000-rounded)<F(1,2)
    return n,n+sum(x+z for x,y,z in blocks)

for case in data['cases']:
    left,right=(g,p) if case['endpoint']=='RFS' else (go,po)
    ranges=[witness(row,blocks,rate) for row,blocks,rate in zip((left,right),case['blocks'],case['rates'],strict=True)]
    assert ranges[0][0]-ranges[1][1]==case['gap']
    print(case['name'],ranges)
assert 116*2000 > 165*1399
assert (116*2000+1399-1)//1399-116==50
assert 129-128==data['cases'][0]['gap']
for t in data['trace']:
    for reading,support in zip(t['pixels'][-1],t['mode'],strict=True):
        assert min(support)-4<=reading<=max(support)+4
