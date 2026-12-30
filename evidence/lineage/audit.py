"""Link the screened graph to the two hand-checked reviews and follow-up papers."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
import bounds
import delirium
# Load the local transcription before screen adds its sibling paths.
import replica
import network
from network import HERE, DOCS, fetch

FIRST='PMC11025279'
SECOND='PMC10885557'
FRAMES=network.screen.FRAMES
FIG4='https://pmc-oa-opendata.s3.amazonaws.com/PMC10885557.1/12871_2024_2453_Fig4_HTML.jpg'
DIGEST='e92f20d935a23150cc5cd741c32263d2724e6fcef948f00fdbce4f4b5b6e61e2'


def read_trail():
    roster=json.loads((HERE/'citations.json').read_text())
    trail=json.loads((HERE/'downstream.json').read_text())
    assert len(roster)==17 and len({(r['source'],r['id']) for r in roster})==17
    assert len(trail)==13 and sum(r['xrefs'] for r in trail)==14
    assert {r['pmcid'] for r in roster if r['pmcid']}=={r['pmcid'] for r in trail}
    for r in trail:
        entry=next(v for v in roster if v['pmcid']==r['pmcid'])
        assert entry['id']==r['pmid'] and entry['doi'].lower()==r['doi'].lower()
        assert r['url']=='https://pmc.ncbi.nlm.nih.gov/articles/'+r['pmcid']+'/'
    return trail


def ref(tree,rid):
    nodes=tree.xpath('back//ref[@id=$rid]',rid=rid)
    assert len(nodes)==1
    return {(e.get('pub-id-type'),(e.text or '').lower()) for e in nodes[0].iter('pub-id')}


def source_replay(cache):
    cache.mkdir(parents=True,exist_ok=True)
    delirium.verify_sources(cache)
    tree={}
    def load(pid,sha):
        fetch.get(cache,pid,sha)
        tree[pid]=fetch.parse((cache/(pid+'.xml')).read_bytes(),pid)
    hashes=dict(line.split() for p in FRAMES['synthesis'] for line in p.read_text().splitlines())
    for pid in [FIRST,SECOND]:
        load(pid,hashes[pid])
    for record in read_trail():
        pid=record['pmcid']
        load(pid,record['sha256'])
        t=tree[pid]
        assert t.findtext('front/article-meta/article-id[@pub-id-type="doi"]').lower()==record['doi'].lower()
        assert ref(t,record['rid'])>={('doi','10.1186/s40001-024-01838-z'),
                                    ('pmid','38637853'),('pmcid',FIRST.lower())}
        assert sum(record['rid'] in x.get('rid','').split() for x in t.iter('xref')
                   if x.get('ref-type')=='bibr')==record['xrefs']
    for _,_,a,b,pmid in replica.JOIN:
        common=ref(tree[FIRST],'CR'+str(a)) & ref(tree[SECOND],'CR'+str(b))
        assert ('pmid',pmid) in common and any(k=='doi' for k,_ in common)
    assert ('doi','10.1186/s12871-024-02453-5') in ref(tree['PMC12549641'],'B54')
    assert ('pmid','32477139') in ref(tree['PMC11529680'],'R30')
    protocol=('RR','0.54','0.46','0.64')
    regional=('RR','0.48','0.37','0.63')
    assert protocol in network.estimates(tree[FIRST]) and protocol in network.estimates(tree['PMC11529680'])
    assert regional in network.estimates(tree[SECOND]) and regional in network.estimates(tree['PMC12549641'])
    assert regional not in network.estimates(tree[FIRST])
    path=cache/'regional.jpg'
    if not path.exists():
        with urlopen(FIG4,timeout=60) as f:
            data=f.read(8_000_001)
        if hashlib.sha256(data).hexdigest()!=DIGEST:
            raise ValueError('Regional forest plot changed')
        path.write_bytes(data)
    assert network.screen.digest(path)==DIGEST
    print('Verified 13 downstream records, two syntheses, shared report IDs and source files.')


def stable(v):
    if isinstance(v,float):
        return float(format(v,'.11g'))
    if isinstance(v,dict):
        return {k:stable(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):
        return list(map(stable,v))
    return v


def build():
    d=delirium.build()
    delirium.check(d)
    comparison=replica.check_full(d)
    assert comparison['total_only']==[[2]] and comparison['shared_slots']==1394
    sizes=[r['arm_n']+r['control_n'] for r in d['rows']]
    lean=(HERE/'Overlap.lean').read_text().split('def sizes : List Nat :=')[1].split(']')[0]
    assert sizes==json.loads(lean+']')
    assert bounds.exhaustive()==(3164,87637)
    out=stable(dict(parent=d,regional=comparison,trail=read_trail()))
    assert all(0<s['p']<=1 for s in out['parent']['scenarios'].values())
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--cache',type=Path)
    args=parser.parse_args()
    if args.cache:
        source_replay(args.cache)
    target=DOCS/'results.json'
    data=build()
    if args.write:
        target.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    assert data==json.loads(target.read_text())
    print('Reconciled printed rows, 23 model comparisons, whole-row subsets, overlap bounds and citation roster.')
