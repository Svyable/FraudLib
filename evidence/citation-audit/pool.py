"""Paired checks on the seven rows of PMC11025279 v1, Figures 4 and 9."""
import csv
from fractions import Fraction
from itertools import combinations
from math import exp, log, sqrt, erfc, fsum, lcm
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
Z = NormalDist().inv_cdf(.975)


def read():
    with (HERE/'figure4.csv').open() as f:
        return [{k: v if k == 'region' else float(v) if k.startswith('printed') else int(v)
                 for k,v in r.items()} for r in csv.DictReader(f)]


def cells(r):
    return r['arm_events'], r['arm_n'], r['control_events'], r['control_n']


def interval(log_rr, var):
    se = sqrt(var)
    return dict(rr=exp(log_rr), lo=exp(log_rr-Z*se), hi=exp(log_rr+Z*se),
                p=erfc(abs(log_rr)/(sqrt(2)*se)))


def pool(rows):
    """Nonzero cells only. Re-estimate the between-row variance for each subset."""
    if not rows or any(not (0 < a < n and 0 < b < m) for a,n,b,m in map(cells, rows)):
        raise ValueError("Need a nonempty set of interior counts")
    z = list(map(cells,rows))
    r = fsum(a*m/(m+n) for a,n,b,m in z)
    s = fsum(b*n/(m+n) for a,n,b,m in z)
    v = fsum(((a+b)*m*n-a*b*(n+m))/(n+m)**2 for a,n,b,m in z)/(r*s)
    mh = log(r/s)
    y = [log((a*m)/(b*n)) for a,n,b,m in z]
    variances = [1/a-1/n+1/b-1/m for a,n,b,m in z]
    w = [1/u for u in variances]
    q = fsum(u*(t-mh)**2 for u,t in zip(w,y))
    df = len(w)-1
    c = sum(w) - sum(u*u for u in w)/sum(w)
    tau2 = max(0., (q-df)/c) if df else 0.
    weights = [1/(u+tau2) for u in variances]
    mu = fsum(t*u for t,u in zip(y,weights))/sum(weights)
    return dict(k=len(rows), q=q, tau2=tau2, i2=max(0.,1-df/q) if q else 0,
                weights=[100*u/sum(weights) for u in weights],
                fixed=interval(mh,v), random=interval(mu,1/sum(weights)))


def reversal(ids, counts):
    """Exact common-effect MH orientation. Only valid for positive cells here."""
    contributions = [Fraction(a*m-b*n,n+m) for a,n,b,m in counts]
    total = sum(contributions)
    sign = 1 if total >= 0 else -1
    scale = lcm(*(v.denominator for v in contributions))
    ordered = sorted(((sign*int(x*scale),i) for i,x in zip(ids,contributions,strict=True)),
                     key=lambda t:-t[0])
    start = abs(int(total*scale))
    remaining = start
    witness = []
    for score,i in ordered:
        if score <= 0 or remaining < 0:
            break
        remaining -= score
        witness.append(i)
    return dict(scale=scale, scores=[v for v,_ in ordered], order=[i for _,i in ordered],
                total=start, minimum=len(witness) if remaining<0 and total else None,
                witness=witness if remaining<0 and total else [])


def build():
    rows = read()

    def scenario(drop):
        kept = [r for r in rows if r['row'] not in drop]
        return dict(drop=list(drop), **pool(kept),
                    direction=reversal([r['row'] for r in kept],list(map(cells,kept))))
    cases = [scenario(x) for x in [(),(5,),(2,),(3,),(2,5),(3,5),(2,3),(2,3,5),
                                    (1,),(4,),(6,),(7,)]]
    regional = pool([r for r in rows if r['region']=='regional'])
    regional['heterogeneity_p'] = erfc(sqrt(regional['q']/2))  # chi-square, df = 1
    return dict(rows=rows, cases=cases, regional=regional)


def test():
    d = build()
    rows = d['rows']
    assert [sum(col) for col in zip(*map(cells, rows))] == [64,338,114,352]
    full, removed = d['cases'][:2]
    for i,row in enumerate(rows):
        result = pool([row])['fixed']
        for key in ('rr','lo','hi'):
            assert round(result[key],2)==row['printed_'+key], (i,key,result)
        assert round(full['weights'][i],1)==row['printed_weight'],i
    assert [round(full[k],2) for k in ('q','tau2')]==[14.98,.21]
    assert [round(full['random'][k],2) for k in ('rr','lo','hi','p')]==[.60,.38,.96,.03]
    assert [round(full['fixed'][k],2) for k in ('rr','lo','hi')]==[.65,.50,.84]
    assert removed['random']['hi']>1>removed['fixed']['hi']
    assert round(d['regional']['fixed']['p'],2)==.34
    assert round(d['regional']['heterogeneity_p'],2)==.03
    # Every non-empty subset. Verify each exact bound against brute force deletions.
    for size in range(1,8):
        for sample in combinations(rows,size):
            data = list(map(cells,sample))
            def score(seq):
                return sum(Fraction(a*m-b*n,n+m) for a,n,b,m in seq)
            base = score(data)
            answer = next((k for k in range(1,size) if any(
                base*score(sub)<0 for sub in combinations(data,size-k))),None)
            got = reversal(range(size),data)
            assert answer==got['minimum']
            if answer:
                assert base*score([c for j,c in enumerate(data) if j not in got['witness']])<0
            result = pool(sample)
            flipped = pool([dict(r,arm_events=b,arm_n=m,control_events=a,control_n=n)
                            for r,(a,n,b,m) in zip(sample,data)])
            for model in ('random','fixed'):
                for a,b in [('rr','rr'),('lo','hi'),('hi','lo')]:
                    assert abs(result[model][a]*flipped[model][b]-1)<1e-11


if __name__ == '__main__':
    test()
    for c in build()['cases'][:2]:
        print(c['drop'], c['random'], c['fixed'], c['direction'])
