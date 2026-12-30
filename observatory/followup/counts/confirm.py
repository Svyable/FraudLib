from fractions import Fraction as F
import json, pathlib, gzip, base64

root=pathlib.Path(__file__).resolve().parent
entries=json.loads((root/'examples.json').read_text())
tables=dict(json.loads(gzip.decompress(base64.b64decode((root/'cells.b64').read_bytes()))))['PMC7399191']
assert [(j+1,i+1,m,r) for j,pairs in tables for i,k,m,r in pairs]==[(x['table'],x['row'],x['mean'],x['spread']) for x in entries]

def bounds(x):
    delta=F(1,2*10**len(x.split('.')[1]))
    return F(x)-delta,F(x)+delta

def check(entry,kind):
    lo,hi=bounds(entry['mean'])
    a,b=bounds(entry['spread'])
    w=entry[kind]
    for n in range(10,21):
        d={'sd':n-1,'pop':n,'sem':n*(n-1)}[kind]
        if w is not None:
            if n!=len(w):continue
            assert all(type(x)==int and 0<=x<=50 for x in w)
            mu=F(sum(w),n)
            assert lo<=mu<=hi and a*a<=sum((x-mu)**2 for x in w)/d<=b*b
            return True
        for s in range(50*n+1):
            if not lo*n<=s<=hi*n:continue
            k=s//n
            minimum=(2*k+1)*s-k*(k+1)*n
            # Maximal second moment under the 50-site cap.
            maximum=(s//50)*2500+(s%50)**2
            for q in range(minimum,maximum+1,2):
                assert not a*a<=F(n*q-s*s,n*d)<=b*b, (entry,kind,n,s,q)
    assert w is None
    return False

assert len(entries)==40
ok=[tuple(check(x,k) for k in ('sd','pop','sem')) for x in entries]
assert sum(not a for a,b,c in ok)==11
assert sum(not a and not b for a,b,c in ok)==6
assert sum(c for a,b,c in ok)==39
print('40 pairs cross-checked against the source. Six exclude both SD conventions.')
