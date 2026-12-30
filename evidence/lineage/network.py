"""Aggregate, version-pinned coverage. Suppress unreviewed identifiers."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import sys
from lxml import etree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'citation-audit'))
import screen
from screen import fetch
DOCS = HERE.parents[1]/'docs'/'lineage'
# Literal point + two endpoints. Exclude integer-only summaries and p-values.
NUM = r'([0-9]{1,3}\.[0-9]{1,5})(?![0-9])'
CI = re.compile(r'\b(RR|OR|HR|risk ratio|odds ratio|hazard ratio)\b[\s,:=]*(?:of\s+)?'+NUM+
    r'[\s,;:(\[]*95\s*%\s*(?:CI|confidence interval)\b[\s,:=\[(]*'+NUM+
    r'\s*(?:to|[-–—−,])\s*'+NUM, re.I)
TYPES = {'risk ratio':'RR','odds ratio':'OR','hazard ratio':'HR'}


def signatures(text):
    for typ,x,l,h in CI.findall(' '.join(text.split())):
        if 0<float(l)<float(x)<float(h):
            yield TYPES.get(typ.lower(),typ.upper()),x,l,h


def estimates(tree):
    seq = []
    for p in tree.iterfind('body//p'):
        if any(e.tag in ('table-wrap','fig','p','ref-list') for e in p.iterancestors()):
            continue
        # Ignore captions and tables embedded in prose paragraphs.
        fragments = p.xpath('.//text()[not(ancestor::table-wrap or ancestor::fig)]')
        seq.extend(signatures(' '.join(fragments)))
    return seq


def dual(nodes):
    terms = {screen.token(n.get('pub-id-type'),n.text) for n in nodes}-{None}
    if len(terms)==2:
        d,p = sorted(terms)
        if d.startswith('d:') and p.startswith('p:'):
            return d,p


def collect(tree,db):
    refs = tree.findall('back//ref')
    keys = Counter(r.get('id') for r in refs)
    tab_ids = {rid for x in tree.iterfind('body//table-wrap//xref[@ref-type="bibr"]')
               for rid in x.get('rid','').split() if keys[rid]==1}
    cites,tables = set(),set()
    for ref in refs:
        key = dual(ref.iter('pub-id'))
        if not key:
            continue
        cites.add(key)
        if ref.get('id') in tab_ids:
            tables.add(key)
    records = {m['record']:m for _,m in screen.screen_one(tree,db) if m}
    return dict(key=dual(tree.findall('front/article-meta/article-id')),refs=len(refs),
                cites=cites,tables=tables,records=records,seq=estimates(tree))


def index(articles):
    # Exclude inconsistent DOI/PMID mappings everywhere, including direct links.
    partner = defaultdict(set)
    owners = defaultdict(set)
    for pid,article in articles.items():
        universe = set(article['cites'])
        if article['key']:
            owners[article['key']].add(pid)
            universe.add(article['key'])
        for d,p in universe:
            partner[d].add(p)
            partner[p].add(d)
    collisions = {term for term,peers in partner.items() if len(peers)>1}
    return {k:next(iter(v)) for k,v in owners.items() if len(v)==1 and not collisions.intersection(k)},collisions


def pairs(groups):
    index = defaultdict(list)
    for pid,items in groups.items():
        for item in set(items):
            index[item].append(pid)
    out = Counter()
    for papers in index.values():
        out.update(combinations(sorted(papers),2))
    return out


def summarize(articles,synthesis):
    owners,blocked = index(articles)
    direct = {(pid,owners[key]) for pid,a in articles.items() for key in a['cites']
              if key in owners and pid!=owners[key]}
    tables = {pid:{k for k in articles[pid]['tables'] if not blocked.intersection(k)} for pid in synthesis}
    counts = pairs(tables)
    paths = {(pid,mid,record) for pid,mid in direct for record in articles[mid]['records']}
    shared = {(pid,mid,r) for pid,mid,r in paths if r in articles[pid]['records']}
    report = dict(articles=len(articles),references=sum(a['refs'] for a in articles.values()),
                  indexable=len(owners),ambiguous_tokens=len(blocked),direct=len(direct),
                  links=sum(len(a['records']) for a in articles.values()),
                  paths=len(paths),sources=len({t[0] for t in paths}),through=len({t[1] for t in paths}),
                  targets=len({t[2] for t in paths}),also_direct=len(shared),
                  table_paths=sum(articles[m]['records'][r]['location']=='table' for _,m,r in paths))
    report['tables'] = dict(frame=len(tables),with_ids=sum(bool(s) for s in tables.values()),
            links=sum(map(len,tables.values())),pool=len(set().union(*tables.values())),
            possible=len(tables)*(len(tables)-1)//2,
            histogram=dict(sorted(Counter(map(str,counts.values())).items())))
    seq = {pid:a['seq'] for pid,a in articles.items()}
    singles = pairs(seq)
    joint = {p:{(a,b) for a,b in zip(v,v[1:]) if a!=b} for p,v in seq.items()}
    doubles = pairs(joint)
    def classify(matches):
        return dict(pairs=len(matches),citation=sum((p,q) in direct or (q,p) in direct for p,q in matches),
                    shared_table=sum((p,q) in counts for p,q in matches))
    report['estimates'] = dict(hits=sum(map(len,seq.values())),papers=sum(bool(v) for v in seq.values()),
                 unique=len(set().union(*seq.values())),one=classify(singles),ordered=classify(doubles))
    fingerprint = hashlib.sha256()
    for pid in sorted(articles):
        a=articles[pid]
        row=[pid,a['key'],sorted(a['cites']),sorted(a['tables']),sorted(a['records']),a['seq']]
        fingerprint.update((json.dumps(row,separators=(',',':'))+'\n').encode())
    report['edge_sha256']=fingerprint.hexdigest()
    return report


def corpus(cache):
    path=cache/'retraction_watch.csv'
    if screen.digest(path)!=screen.DIGEST:
        raise ValueError('Notice snapshot changed')
    with path.open(encoding='utf-8-sig',newline='') as f:
        db=screen.catalog(csv.DictReader(f))
    articles={}
    groups=defaultdict(set)
    for name,frame in screen.FRAMES.items():
        for manifest in frame:
            for line in manifest.read_text().splitlines():
                pid,sha=line.split()
                if sha.startswith('missing-'):
                    continue
                if pid in articles or not re.fullmatch('PMC[0-9]+',pid):
                    raise ValueError('Invalid frame')
                raw=(cache/(pid+'.xml')).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=sha:
                    raise ValueError('Article drift '+pid)
                articles[pid]=collect(fetch.parse(raw,pid),db)
                groups[name].add(pid)
    # Negative control. Different outcomes can yield the same two rounded triples.
    control=(('RR','1.08','1.04','1.12'),('RR','1.13','1.07','1.19'))
    for pid in ('PMC11227242','PMC11162018'):
        seq=articles[pid]['seq']
        assert control in zip(seq,seq[1:])
    result=summarize(articles,groups['synthesis'])
    result.update(watch_sha256=screen.DIGEST,manifests={k:[screen.digest(p) for p in f] for k,f in screen.FRAMES.items()})
    return result


def fixtures():
    s='RR 0.50 (95% CI 0.40–0.60)'
    t='hazard ratio, 1.27, 95% confidence interval: 1.03 to 1.48'
    a,b=list(signatures(s+' and '+t))
    assert a==('RR','0.50','0.40','0.60') and b[0]=='HR'
    assert not list(signatures('OR 0.7, 95% CI 1.10 to 2.30'))
    assert list(signatures(s.replace('0.50','0.5')))!=[a]
    xml=ET.fromstring(('<article><body><p>'+s+'<fig><caption><p>'+t+'</p></caption></fig></p><p>'+t+'</p></body></article>').encode())
    assert estimates(xml)==[a,b]
    k1,k2,k3=('d:one','p:1'),('d:two','p:2'),('d:three','p:3')
    def sample(key,seq,cites,has):
        return dict(key=key,cites=set(cites),tables=set(cites),refs=len(cites),seq=seq,
                    records={'r':dict(location='table')} if has else {})
    articles={'a':sample(k1,[a,b],[k2,k3],True),'b':sample(k2,[a,b],[k3],True),'c':sample(k3,[b,a],[],False)}
    out=summarize(articles,articles)
    assert (out['paths'],out['also_direct'],out['table_paths'])==(1,1,1)
    assert out['tables']['histogram']=={'1':1}
    assert out['estimates']['one']['pairs']==3 and out['estimates']['ordered']['pairs']==1
    articles['c']['cites'].add(('d:two','p:4'))
    assert summarize(articles,articles)['paths']==0


def check(result):
    baseline=json.loads(screen.SUMMARY.read_text())
    for field in ['articles','references']:
        assert result[field]==sum(baseline[g]['totals'][field] for g in screen.FRAMES)
    assert result['links']==sum(baseline[g]['totals']['pairs'] for g in screen.FRAMES)
    assert result['watch_sha256']==screen.DIGEST
    assert all(result['manifests'][k]==[screen.digest(p) for p in v] for k,v in screen.FRAMES.items())
    assert result['tables']['frame']==baseline['synthesis']['totals']['articles']
    assert result['paths']>=max(result[k] for k in ('also_direct','table_paths','sources','through','targets'))
    assert sum(result['tables']['histogram'].values())<=result['tables']['possible']


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    fixtures()
    target=DOCS/'network.json'
    result=corpus(args.cache) if args.cache else json.loads(target.read_text())
    check(result)
    if args.cache and args.write:
        target.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    assert result==json.loads(target.read_text())
    print(result)
