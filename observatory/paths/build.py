"""Offline cross-check and deterministic public bundle. --write refreshes the bundle."""
import json,gzip,re,sys,hashlib
from fractions import Fraction
from pathlib import Path
root=Path(__file__).resolve().parents[2]
docs=root/'docs'
def read(file):
    return json.loads((root/'observatory'/file).read_text())
D=json.loads(gzip.decompress((docs/'observatory-data.gz').read_bytes()))
path=read('paths/paths.json')
cms=read('a4/public.json')
checks=read('tables/results.json')
summary=read('registry/summary.json')
sd=read('registry/variance.json')
h=D['nih']
studies={s['id']:s for s in D['cms']['studies']}
a={v['id']:v for v in path['awards']}
p={v['pmid']:v for v in path['papers']}
trials={(r['pmid'],s['id'])for s in studies.values()for r in s['references'] if r['explicit']}
assert trials=={(k,t) for k,v in p.items()for t in v['trial']}
assert len(trials)==50 and len({r for r,t in trials})==47
assert {x['pmid']for x in h['papers']}|{r for r,t in trials}|{str(x['pmid'])for x in checks.values()}==set(p)
assert len(p)==len(path['papers'])==125 and len(a)==len(path['awards'])==61
assert len(path['receipts'])==3 and all(re.fullmatch('[0-9a-f]{64}',r['sha256']) for r in path['receipts'])
assert not set(a).intersection(x['id'] for x in h['applications'])
assert not path['unresolved'] and len(set(map(tuple,path['links'])))==len(path['links'])==100
assert {i for k,c,i in path['links']}==set(a)
assert all(k in p and a[i]['core']==c for k,c,i in path['links'])
assert len({k for k,c,i in path['links'] if p[k]['trial']})==19
assert len({k for k,c,i in path['links']})==21
assert len({v['ipf'] for v in a.values()})==32
assert sum(x['usd']for x in a.values())==184217698
assert {j for v in a.values()for j in v['pi']}==set(range(1,74))
assert all(set(v)=={'id','core','org','ipf','fy','usd','pi'} for v in a.values())
assert all(set(v)=={'pmid','roles','grants','trial','notes'} for v in p.values())
assert len(path['units'])==16 and all(z and min(z)>0 and max(z)<=p[k]['roles']for k,_,_,z in path['units'])
assert len(path['groups'])==10 and all(len(set(k for k,i in g))>1 for g in path['groups'])
assert len({(k,i)for g in path['groups']for k,i in g if 0<i<=p[k]['roles']})==sum(map(len,path['groups']))==25
raw=p[cms['pmid']]['grants']
normalized={re.sub(r'\s+','',x) for x in raw}
assert len(raw)==17 and len(normalized)==14
assert {'U19AG010483','U01AG010483'}<=normalized=={c for k,c,i in path['links']if k==cms['pmid']}
assert (cms['pmid'],cms['nct']) in trials and (cms['count'],cms['cents'])==(962,3433251383)
assert ('28759400','R01MH090072',8663307) in map(tuple,path['links']) and a[8663307]['usd']==627965
assert summary['eligible']==sd['mean_eligible'] and summary['incompatible']==sd['mean_incompatible']
rows=(root/'observatory/registry/margins.tsv').read_text().splitlines()[1:]
hist=[(Fraction(d),Fraction(r),int(n))for d,r,n in (x.split()for x in rows)]
# Use raw measurements for per-cell widening only if available. Here vary the
# minimum allowance on the overall difference, keeping all larger radii.
sens=[[s,sum(n for d,r,n in hist if d>max(r,Fraction(s)))]for s in ['0','0.1','0.25','0.5','1','2','5']]
assert sens[0][1]==415 and sens[4][1]==89
path.pop('receipts')
payload=dict(paths=path,checks=checks,registry=summary,variance=sd,sensitivity=sens,
             a4={k:cms[k]for k in ('nct','pmid','payer','count','cents','byYear','byRecipientType')})
data=('window.researchRelease='+json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')+';\n').encode()
bundle=docs/'research-data.js'
if '--write' in sys.argv:
    bundle.write_bytes(data)
assert bundle.read_bytes()==data
page=docs/'observatory.html'
text=page.read_text()
for name in ['research-data.js','research.js','observatory-app.js']:
    v=hashlib.sha256((docs/name).read_bytes()).hexdigest()[:12]
    if '--write' in sys.argv:
        text=re.sub(re.escape(name)+r'\?v=[0-9a-f]{12}',name+'?v='+v,text)
    assert name+'?v='+v in text
if '--write' in sys.argv:
    page.write_text(text)
print('125 papers, 50 paper/trial links, 100 new NIH links, 61 unique award IDs, verified projection',sens)
