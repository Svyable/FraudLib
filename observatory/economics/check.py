"""Independent checks on the frozen public result and tiny populations."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from datetime import date
import json
import sys
from build import amounts, stress

d = json.loads(Path(sys.argv[1]).read_text())
rows = d["awards"]
assert amounts(rows) == [5,4,4707968,4138826]
assert amounts([a for a in rows if a["award"]<=a["event"]]) == [2,2,998817,998817]
assert amounts([a for a in rows if a["award"]>a["event"]])[3] == 3709151
assert amounts(rows+rows)[3] == amounts(rows)[3]
try:
    amounts(rows+[dict(rows[0],usd=0)])
except ValueError:
    pass
else:
    raise AssertionError("Conflicting amounts must fail")
t = d["timing"]
assert t["overlap"] == 0 and t["references"] == 322
for e in t["events"]:
    assert (date.fromisoformat(e["date"])-date.fromisoformat(e["published"])).days == e["days"]
assert sorted(e["days"] for e in t["events"] if e["kind"]=="Correction" and e["days"]>=0)==[12,1166]
assert Counter(e["kind"] for e in t["events"]) == {"Correction":7,"Retraction":101}
for key,size in (("funding",1),("federal",7)):
    assert d[key]["works"] == size and len(d[key]["groups"])==220
    for name,base,lo,hi in d[key]["groups"].values():
        assert F(lo)<=F(hi)
field = "https://openalex.org/subfields/1"
cases = 0
for n,m in product(range(1,6),repeat=2):
    for k,h in product(range(n+1),range(m+1)):
        for size in range(k+h+1):
            world = {"fields":[dict(id=field,count=k+h)]}
            works = [[i,str(i),"1"] for i in range(size)]
            row = dict(key=field,n=n,m=m,k=k,h=h)
            group = dict(name="Test",field=dict(n=n,residual=str(k-F(n*h,m)),rows=[row]))
            result = stress({"global":{"world":world},"works":works},
                            {w[1] for w in works},{"groups":{"X":group}})
            values = [(F(k-i,n)-F(h-j,m))*10000 for i,j in product(range(k+1),range(h+1)) if i+j==size]
            assert list(map(F,result["groups"]["X"][2:])) == [min(values),max(values)]
            cases += 1
print("Verified",cases,"small populations, 440 bounds, timing and award accounting.")
