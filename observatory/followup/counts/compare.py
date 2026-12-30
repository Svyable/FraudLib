"""Reconstruct each trial pair twice. No eligibility inferred by this script."""
from fractions import Fraction as F
import gzip,base64,json,subprocess,tempfile,pathlib
from collections import Counter
root=pathlib.Path(__file__).resolve().parent
def read(name):
    return json.loads(gzip.decompress(base64.b64decode((root/name).read_bytes(),validate=True)))
sample=read('sample.b64')
assert len(sample)==len(set(x[0] for x in sample))==6721
assert Counter(x[1] for x in sample)=={'ok':6451,'type':257,'doi':3,'fetch':10}
tables={(x[0],t[0]):t[1:] for x in sample if x[1]=='ok' for t in x[4]}
assert len(tables)==2990
todo={key for key,t in tables.items() if t[0]}
assert len(todo)==526
grid=[]
expected=[]
def scalar(s):
    a,b=s.split('.')
    assert a.isdigit() and b.isdigit()
    return int(a+b),10**len(b)
for paper,rows in read('cells.b64'):
    if rows=='missing':
        raise ValueError('missing source '+paper)
    for j,pairs in rows:
        todo.remove((paper,j))
        n,f,_,_,_=tables[paper,j]
        assert len(pairs)==n
        hits=0
        for i,k,m,r in pairs:
            a,b=scalar(m)
            u,v=scalar(r)
            lo,hi=F(m)-F(1,2*b),F(m)+F(1,2*b)
            def floorvar(x):
                z=x-int(x//1)
                return z*(1-z)
            bound=0 if lo//1!=hi//1 else min(floorvar(lo),floorvar(hi))
            flag=bound>(F(r)+F(1,2*v))**2
            hits+=flag
            expected.append('1' if flag else '0')
            grid.append(f'{a} {b} {u} {v}')
        assert hits==f
assert not todo and len(grid)==23076
with tempfile.TemporaryDirectory() as tmp:
    path=pathlib.Path(tmp)/'cells.txt'
    path.write_text('\n'.join(grid))
    actual=subprocess.check_output(['lean','--run','Batch.lean',str(path)],cwd=root.parent,text=True)
    assert actual.splitlines()==expected
print('Independent exact rational and Lean decisions agree for every parsed pair.')
