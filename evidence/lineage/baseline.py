"""Conditional equal-size one-way ANOVA from rounded Table 1 summaries.

Exact F extrema for a box of means and sample SDs. The F(3,116) survival
function is computed with decimal arithmetic, checked separately against SciPy.
"""
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from itertools import combinations, product

FIELDS={0:'Age',2:'Weight',3:'Height',5:'Operating time'}


def interval(v):
    width=Q(1,2*10**len(v.partition('.')[2]))
    return Q(v)-width,Q(v)+width


def spread(means):
    return sum((a-b)**2 for a,b in combinations(means,2))


def min_spread(box):
    # Minimize over a common center and all means. At the optimum each
    # mean is the projection of the center on its allowed interval.
    if max(l for l,_ in box)<=min(h for _,h in box):
        return Q(0)
    for face in product((0,1,None),repeat=len(box)):
        fixed=[b[i] for b,i in zip(box,face) if i is not None]
        if not fixed:
            continue
        center=sum(fixed)/len(fixed)
        means=[min(h,max(l,center)) for l,h in box]
        if sum(means)==len(box)*center:
            return spread(means)
    raise AssertionError('Missing minimum')


def extrema(cells):
    assert len(cells)==4
    means,sd=zip(*(v.split('±') for v in cells))
    box=list(map(interval,means))
    bands=list(map(interval,sd))
    assert all(l>0 for l,_ in bands)
    lo=10*min_spread(box)/sum(h*h for _,h in bands)
    hi=10*max(spread(v) for v in product(*box))/sum(l*l for l,_ in bands)
    mid=10*spread(list(map(Q,means)))/sum(Q(v)**2 for v in sd)
    assert lo<=mid<=hi
    return lo,mid,hi


def survival(f):
    # For x=3F/(116+3F), the CDF is I_x(3/2,58).
    with localcontext() as ctx:
        ctx.prec=70
        z=3*f/(116+3*f)
        x=Decimal(z.numerator)/z.denominator
        term=total=Decimal(1)
        for j in range(1,58):
            term*=((1-x)*(2*j+1))/(2*j)
            total+=term
        p=1-x*x.sqrt()*total
        assert 0<p<=1
        return float(p)


def check(data,compare=False):
    assert data['printed_p']==['0.627','0.819','0.782','0.526','','0.263']
    rows=[]
    for i,name in FIELDS.items():
        cells=data['baseline'][i*4:i*4+4]
        fs=extrema(cells)
        ps=[survival(f) for f in fs]
        if compare:
            from scipy.stats import f as fisher
            import numpy as np
            # Independent expression using distances to the grand mean.
            vals=np.array([list(map(float,v.split('±'))) for v in cells])
            direct=30*np.var(vals[:,0],ddof=1)/np.mean(vals[:,1]**2)
            assert abs(direct-float(fs[1]))<1e-11
            for f,p in zip(fs,ps):
                assert abs(p-fisher.sf(float(f),3,116))<1e-11
            from scipy.optimize import minimize_scalar
            bands=[interval(v.split('±')[0]) for v in cells]
            limits=np.array(bands,dtype=float)
            def cost(c):
                return np.sum((np.clip(c,*limits.T)-c)**2)
            result=minimize_scalar(cost,method='brent',tol=1e-13)
            assert result.success and abs(4*result.fun-float(min_spread(bands)))<1e-10
        printed=data['printed_p'][i]
        pl,ph=interval(printed)
        assert ps[-1]<=ps[0]<pl, name
        rows.append(dict(name=name,printed=printed,F=[str(v) for v in fs],
                         p=[float(format(v,'.11g')) for v in reversed(ps)]))
    assert [r['name'] for r in rows if r['p'][2]<.05]==['Age','Operating time']
    assert min_spread([interval('2.0')]*4)==0
    return rows


if __name__=='__main__':
    import json
    from pathlib import Path
    path=Path(__file__).resolve().parents[2]/'docs'/'lineage'/'scores.json'
    data=json.loads(path.read_text())
    assert check(data,compare=True)==data['anova']
    print('Four F ranges, twelve tail areas and independent variance checks passed.')
