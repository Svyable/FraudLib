"""Offline, exact consistency checks for fixed cohorts without delayed entry."""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json
from math import ceil

def read(path, marker):
    return json.loads(Path(path).read_text().split(marker)[1].split('</script>')[0])

def lower(n,r,floor):
    return max(0,ceil(n*floor)-r)

def km(n,path):
    s = Q(1)
    for at_risk,kind in zip(range(n,0,-1),path):
        if kind=='E':
            s *= Q(at_risk-1,at_risk)
    return s

# Enumerate all dropout/event orderings and confirm sharpness of the envelope.
cases=0
for n in range(1,12):
    for r in range(n+1):
        maxima={}
        for path in product('EC',repeat=n-r):
            c=path.count('C')
            maxima[c]=max(maxima.get(c,0),km(n,path))
            cases+=1
        for c,best in maxima.items():
            assert best==Q(r+c,n)==km(n,'E'*(n-r-c)+'C'*c)
        for i in range(101):
            floor=Q(i,100)
            assert lower(n,r,floor)==min(c for c,s in maxima.items() if s>=floor)

original=read('docs/survival.html','id="numbers">')
data=read('docs/censoring.html','id="inputs">')
totals=[]
for group,rows in enumerate(data):
    counts=[]
    for arm,(n,r,f,pixel) in enumerate(rows):
        source=original['risk'][group][arm]
        assert (n,r)==(source[0],source[12])
        assert all(original['pixels'][group*6+arm+offset][11]==pixel for offset in [0,3])
        height=(Q(2105,2)-pixel)/1025
        assert height<Q(f,100)
        bound=lower(n,r,Q(f,100))
        counts.append(bound)
        print(group,arm,'display gap at least',float(f-100*height),'conditional lower count',bound)
    totals.append(sum(counts))
assert totals==[178,83]
assert [sum(lower(n,r,Q(f-5,100)) for n,r,f,_ in rows) for rows in data]==[130,53]
for group,expected in enumerate([42,27]):
    risk=original['risk'][group][2]
    assert risk[0]//2+1-risk[11]==expected
print('Checked',cases,'ordered histories. Cohort minima',totals)
