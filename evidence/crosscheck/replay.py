"""Exact independent calculations and frozen output for the page. Standard library only."""
from fractions import Fraction as Q
from math import comb
from collections import Counter
from pathlib import Path
import json, sys
import screen

BASE = Path(__file__).resolve().parent
SITE = BASE.parents[1]/'docs'/'crosscheck'
X = json.loads((BASE/'inputs.json').read_text())


def half_up(x, places):
    scale = 10**places
    return Q((x*scale + Q(1,2)) // 1, scale)


def fisher(k, n, b=188, m=467):
    """Two-sided, conditional probability ordering including exact ties."""
    s = k + b
    def weight(i):
        return comb(n, i) * comb(m, s-i)
    cutoff = weight(k)
    total = sum(w for i in range(max(0,s-m), min(s,n)+1) if (w:=weight(i)) <= cutoff)
    return Q(total, comb(n+m, s))


def clinical():
    # Independent inverse enumeration. For fixed 217, larger denominators only lower the rate.
    assert [i for i in range(502) if screen.compatible(i,501,'44.3')] == [222]
    assert [i for i in range(217,502) if screen.compatible(217,i,'44.3')] == [490]
    assert not screen.compatible(217,501,'44.3') and screen.compatible(188,467,'40.3')
    assert not screen.compatible(1,24,'2') and screen.compatible(1,44,'2')
    assert not screen.compatible(2316,2695,'11.7') and screen.compatible(316,2695,'11.7')
    assert not any(screen.compatible(i,28,'15') for i in range(29))
    trials=[]
    for k,n in [(217,501),(222,501),(217,490)]:
        p = fisher(k,n)
        trials.append(dict(k=k,n=n,p=f'{float(p):.8f}'))
    assert [t['p'] for t in trials] == ['0.36143547','0.21634896','0.21419845']
    assert [half_up(Q(100*k,9589),1) for k in (227,222)] == [Q('2.4'),Q('2.3')]
    assert 227+112+25+122+8 == 494
    assert 52-12-3-13-1 == 23
    assert len(X['rates']) == 18
    rates=[]
    for i,t in [(1,44007),(3,44382)]:
        assert sum(row[i] for row in X['rates'][1:]) == X['rates'][0][i]
        for row in X['rates']:
            k,y = row[i:i+2]
            q=Q(1000*k,t)
            d=len(y.partition('.')[2])
            first=half_up(q,d+1)
            direct=half_up(q,d)
            assert half_up(first,d)==Q(y)
            if direct != Q(y):
                rates.append([row[0],k,t,f'{float(q):.6f}',str(float(direct)),str(float(first)),y])
    assert [r[1] for r in rates] == [55,24,51]
    assert 295000/Q('6.75') > 24000/Q('0.55')
    return dict(tests=trials, rates=rates)


def harmonic():
    def h(p,r):
        return 2*p*r/(p+r)
    p,r,f=map(Q,['42.3','40.0','40.8'])
    intervals=[]
    for d in (Q('0.05'),Q('0.1')):
        lo,hi=h(p-d,r-d),h(p+d,r+d)
        assert lo > f+d
        intervals.append([f'{float(x):.6f}' for x in (lo,hi,lo-f-d)])
    # Counterexample to applying this test to averages of per-image F scores.
    assert (Q(19,25)+Q(19,38))/2 == Q('.63')
    assert half_up(Q(38,63),2) == Q('.60')
    assert half_up(h(Q('77.4'),Q('69.8')),1) == Q('73.4')
    return intervals


def office():
    rows=X['office']
    assert len(rows)==9 and all(len(r)==7 for r in rows)
    def residuals(w):
        return [sum(m*(row[-1]-c) for m,c in zip(w,row)) for row in rows]
    equal = [1]*6
    assert [i for i,v in enumerate(residuals(equal)) if abs(v)>6]==[3]
    assert sum(rows[3][:6])==4500
    assert X['jan']==[756,960,982,765,622,615,783]
    assert [v for v in range(1001) if abs(4500-760+v-6*783)<=6] == list(range(952,965))
    witness=[39130904,1339629,80473454,43366848,37373477,49885166]
    interior=[1764,1,3259,1458,1574,1944]
    assert max(map(abs,residuals(witness))) == sum(witness)==251569478
    assert max(map(abs,residuals(interior))) < sum(interior)
    # Independently check the signed linear combination of five constraints on every basis vector.
    dual=[0,-2944092,-15522557,28897258,0,673782,0,-13170025,0]
    for i in range(6):
        e=[int(i==j) for j in range(6)]
        lhs=sum(c*r for c,r in zip(dual,residuals(e)))-sum(map(abs,dual))
        assert lhs==22*(sum(witness)*e[1]-witness[1])
    return dict(rows=rows, witness=witness, interior=interior)


def controls():
    for s, want in [('3/4 (75%)',(3,4,'75')),('1,500/2,000 (75·0)',(1500,2000,'75.0')),
                    ('7/0 (4)',None),('2/1 (40%)',None),('1 / 2 (50–55)',None),
                    ('15/70 (40,1)',None),('1/5 (<25)',None)]:
        assert screen.parse(s)==want
    for n in range(1,32):
        for k in range(n+1):
            for y in ('0','0.0','2.5','12','13','50.00','99','100'):
                d=len(y.partition('.')[2])
                assert screen.compatible(k,n,y)==(abs(Q(100*k,n)-Q(y)) <= Q(1,2*10**d))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    controls()
    summary=json.loads((BASE/'screen.json').read_text())
    lines=(BASE/'cohort.tsv').read_text().splitlines()
    assert len(lines)==summary['selected']==len({x.split()[0] for x in lines})
    assert sum(not x.endswith('-') for x in lines)==summary['available']
    counts=Counter(screen.review().values())
    counts['unclassified']=summary['outside']-sum(counts.values())
    assert dict(counts)==summary['review']
    hashes=json.loads((BASE/'hashes.json').read_text())
    for k,v in hashes.items():
        if k.endswith('.xml'):
            assert k[:-4]+'\t'+v in lines
    report=dict(office=office(), harmonic=harmonic(), clinical=clinical(), screen=summary)
    output=json.dumps(report,indent=2)+'\n'
    path=SITE/'results.json'
    if '--build' in sys.argv:
        path.write_text(output)
    assert output==path.read_text(), 'Page differs from exact replay'
    print('Exact table, Fisher, inverse, rounding, dual and control checks passed.')
