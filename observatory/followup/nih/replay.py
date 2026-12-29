"""Aggregate once per application, preserving the separate paths to each award."""
from pathlib import Path
from collections import defaultdict
import json
import sys

HERE=Path(__file__).resolve().parent

def join(trials,tables,pubs,apps,cms):
    assert len(trials)==len(cms)==511 and trials.keys()==cms.keys()
    assert tables.keys()<=trials.keys()
    assert len(pubs)==len({(x['pmid'],x['applid'])for x in pubs})
    core=defaultdict(set)
    for k,x in apps.items():
        if x['agency']=='NIH':
            assert x['org'] and type(x['usd'])==int
            core[x['core']].add(k)
    by_pmid=defaultdict(set)
    for p in pubs:
        key=str(p['applid'])
        assert apps[key]['core']==p['coreproject']
        if apps[key]['agency']=='NIH':
            by_pmid[str(p['pmid'])].add(key)
    out={}
    for i,t in trials.items():
        def direct(codes):
            return sorted({k for c in codes for k in core[c]})
        def links(ids):
            return sorted([p,k] for p in ids for k in by_pmid[p])
        assert set(t['labeled'])<=set(t['exporter'])
        out[i]=dict(labeled=direct(t['labeled']),exporter=direct(t['exporter']),
                    si=links(t['si']),tables=links(tables.get(i,[])))
    def paths(row):
        return set(row['exporter']),{k for f in ('si','tables')for p,k in row[f]}
    A,B=map(lambda group:set.union(*group),zip(*(paths(r)for r in out.values())))
    U=A|B
    assert U=={k for k,a in apps.items() if a['agency']=='NIH'}
    def money(ids):return sum(apps[k]['usd']for k in ids)
    def route(name):return sum(bool(r[name])for r in out.values())
    agencies=defaultdict(int)
    for a in apps.values():agencies[a['agency']]+=1
    seen={i for i,r in out.items()if any(paths(r))}
    transfers={i for i,r in cms.items()if r['rows']}
    pubset={i for i,r in out.items() if paths(r)[1]}
    summary=dict(
        cohort=len(out),registryLabels=sum(bool(t['labeled'])for t in trials.values()),
        clinicalLinks=sum(bool(t['exporter'])for t in trials.values()),
        exactAccessions=sum(bool(t['si'])for t in trials.values()),
        accessionPmids=len({p for t in trials.values()for p in t['si']}),
        reviewedTables=len(tables),publicationLinks=len(pubs),
        agencies=dict(agencies),byLabel=route('labeled'),direct=route('exporter'),
        indexed=route('si'),byTable=route('tables'),byPaper=len(pubset),
        joint=route('exporter')+len(pubset)-len(seen),nih=len(seen),
        cms=len(transfers),both=len(seen&transfers),either=len(seen|transfers),
        clinicalApps=len(A),paperApps=len(B),sharedApps=len(A&B),applications=len(U),
        clinicalUSD=money(A),paperUSD=money(B),sharedUSD=money(A&B),usd=money(U),
        cores=len({apps[k]['core']for k in U}),orgLabels=len({apps[k]['org']for k in U}),
        roleIds=len({p for k in U for p in apps[k]['roles']}),
        missingRoles=sum(not apps[k]['roles']for k in U),
        firstFY=min(apps[k]['fy']for k in U),lastFY=max(apps[k]['fy']for k in U))
    return out,summary

def check(s):
    assert 0<=s['both']<=min(s['nih'],s['cms'])
    assert s['either']==s['nih']+s['cms']-s['both']<=s['cohort']==511
    assert s['nih']==s['direct']+s['byPaper']-s['joint']
    assert 0<=s['joint']<=min(s['direct'],s['byPaper'])
    assert s['applications']==s['clinicalApps']+s['paperApps']-s['sharedApps']==s['agencies']['NIH']
    assert s['usd']==s['clinicalUSD']+s['paperUSD']-s['sharedUSD']
    assert s['byLabel']<=s['registryLabels']<=s['clinicalLinks']
    assert s['indexed']<=s['byPaper']<=s['indexed']+s['byTable']

if __name__=='__main__':
    path=HERE/'summary.json'
    if len(sys.argv)>1:
        root=Path(sys.argv[1]).resolve()
        if root.is_relative_to(HERE.parents[2]):raise ValueError('Use a private directory')
        load=lambda p:json.loads(Path(p).read_text())
        rows,s=join(*(load(root/(p+'.json')) for p in ['sources','tables','links','applications']),
                    load(sys.argv[2]))
        check(s)
        if sys.argv[3:]==['--write']:
            path.write_text(json.dumps(s,indent=2,sort_keys=True)+'\n')
            (root/'result.json').write_text(json.dumps(rows,indent=1))
        assert s==load(path)
    s=json.loads(path.read_text())
    check(s)
    print(s)
