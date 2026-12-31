"""Finite exact independent witness enumeration; no clinical data."""
from itertools import product

def brute(n,r,js):
    if not js:
        return [()] if n>=r else []
    a,b=js[0]
    return [(k,)+tail for k in range(1,n//b+1)
            for tail in brute(a*k,r,js[1:])]

def fwd(n,js):
    out=[]
    for a,b in js:
        k=n//b
        out.append(k)
        n=a*k
    return tuple(out)

def back(r,js):
    out=[]
    for a,b in reversed(js):
        k=max(1,(r+a-1)//a)
        out.append(k)
        r=b*k
    return r,tuple(reversed(out))

def fits(n,r,js,ks):
    if len(js)!=len(ks): return False
    for (a,b),k in zip(js,ks):
        if k<1 or b*k>n: return False
        n=a*k
    return n>=r

def events(js,ks):
    return sum((b-a)*k for (a,b),k in zip(js,ks))

ratios=[(1,2),(1,3),(2,3),(1,4),(3,4),(2,5),(3,5),(4,5)]
count=0
for n in range(1,17):
    for r in range(n+1):
        for m in range(4):
            for js in product(ratios,repeat=m):
                result=brute(n,r,js)
                cap,lo=back(r,js)
                hi=fwd(n,js)
                assert bool(result)==(cap<=n)==fits(n,r,js,hi)
                if result:
                    assert lo in result and hi in result
                    assert all(all(x<=z<=y for x,z,y in zip(lo,ks,hi)) for ks in result)
                    totals=[events(js,ks) for ks in result]
                    assert min(totals)==events(js,lo) and max(totals)==events(js,hi)
                    assert max(totals)<=n-r
                count+=1
assert count==88920
assert brute(3,0,[(1,2)]) and brute(3,0,[(2,3)]) and not brute(3,0,[(1,2),(2,3)])
assert {events([(1,3)],ks) for ks in brute(6,0,[(1,3)])}=={2,4}
print(f'{count:,} exact controls passed (88,768 nonempty; 152 empty).')
