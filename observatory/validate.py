"""Offline checks on the projected public data and dashboard figures. Run with Python 3.11+."""
from pathlib import Path
import gzip, json, re, hashlib
root=Path(__file__).resolve().parents[1]/'docs'
page=(root/'observatory.html').read_text()
for path in ('observatory-data.gz','observatory-app.js'):
    assert path+'?v='+hashlib.sha256((root/path).read_bytes()).hexdigest()[:12] in page
d=json.loads(gzip.decompress((root/'observatory-data.gz').read_bytes()))
assert not d['cases'] and not d['papers'] and 'decisionAwards' not in d
assert len(d['rows'])==24890 and all(not z[1] for z in d['rows'])
assert len(d['works'])==len(set(w[0] for w in d['works']))==4987
assert all(re.fullmatch('W[0-9]+',w[0]) for w in d['works'])
g=d['global']
assert g['years']==list(range(2015,2021)) and len(g['receipts'])==93
assert len({x['country'] for x in g['countries']})==len(g['countries'])==220
assert sum(len(x['fields']) for x in g['countries'])==7195
assert sum(t>0 for x in g['countries'] for t,c in x['years'])==1275
assert (g['world']['total'],g['world']['count'])==(5716263,4987)
for x in g['countries']+[g['world'],g['unknown']]:
    assert all(0<=c<=t for t,c in x['years'])
    assert all(0<=y['count']<=y['total'] for y in x['fields'])
    for i,k in enumerate(('total','count')):
        assert sum(r[i] for r in x['years'])==x[k]==sum(r[k]for r in x['fields'])
assert len(set(x['id'] for x in d['schools']))==len(d['schools'])==1420
assert len({x['group']for x in d['schools']})==110
for x in d['schools']:
    assert re.fullmatch(r'I[0-9]+',x['id']) and x['count']<=x['total']
    assert len(set(x['works']))==len(x['works'])==x['count']
    assert all(0<=i<4987 for i in x['works'])
h=d['nih'];a=h['applications'];p=h['papers'];c=d['cms']
assert 'clinicians' not in h and not {'profiles','rows','trialRows'}.intersection(c)
assert all(set(t)=={'id','contact'} for x in a for t in x['pis'])
assert all('authors' not in x and 'affiliations' not in x for x in p)
assert len(p)==len(set(x['pmid']for x in p))==75 and sum(x['slots']for x in p)==515
assert len(h['labs'])==9 and len({z['pmid']for z in h['labs']})==8
assert len(a)==len(set(x['id']for x in a))==1958
assert len({q['id']for x in a for q in x['pis']})==243
assert len({x['ipf']for x in a})==79
assert len({x['core']for x in a})==168 and sum(len(x['cores'])for x in p)==204
assert sum(x['usd']for x in a)==1918343057
assert sum(x['usd']for x in a if x['core']=='R01AG052510')==16840572
assert ['38840027',10411880] in h['links']
assert len(set(map(tuple,h['links'])))==len(h['links'])==190
awards={x['id']:x['core']for x in a}
pub={x['pmid']:x['cores'] for x in p}
assert all(awards[i] in pub[j]for j,i in h['links'])
ids={i for j,i in h['links']}
assert len(ids)==157 and sum(x['usd']for x in a if x['id']in ids)==117326213
assert len(h['wider'])==len(set(map(tuple,h['wider'])))==12547
assert len(set(z[1]for z in h['wider']))==12108
assert all(awards[i]==k for k,j,i in h['wider'])
for kind,rows,cents in [('general',408,61994270),('research_direct',14,5218141),('research_associated',607,851918945)]:
    xs=[x for x in c['sums'] if x['kind']==kind]
    assert (sum(v['rows'] for v in xs),sum(v['cents'] for v in xs))==(rows,cents)
assert sum(v['rows']for x in c['studies']for v in x['panel'].values())==74
assert len({v['pmid']for x in c['studies']for v in x['references'] if v['explicit']})==47
t=c['caseStudy']
assert t['nct']=='NCT04124614' and t['pmid']=='39693081'
assert any(x['id']==t['nct'] and any(y['pmid']==t['pmid']for y in x['references'])for x in c['studies'])
for k in ('byYear','byRecipientType'):
    assert sum(z['cents'] for z in t[k].values())==t['cents']==993437444
    assert sum(z['rows'] for z in t[k].values())==t['count']==966
print('Verified global rates, institutional IDs, NIH crosswalk and CMS aggregates')

if __name__ == "__main__":
    import subprocess
    import sys
    for script in ("test_scan.py", "test_ingest.py", "verify.py"):
        subprocess.run([sys.executable, "-B", str(root.parent/"observatory"/"pubmed"/script)], check=True)
