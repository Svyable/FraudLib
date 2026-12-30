"""Project exact PubMed article, notice and funding triples without author data."""
import collections
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

DOCS = Path(__file__).resolve().parents[2] / 'docs'
LIVE = 'https://svyable.github.io/FraudLib/grant-references.gz'
FETCH = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='
REL = {'Correction':'ErratumIn', 'Retraction':'RetractionIn', 'Expression of concern':'ExpressionOfConcernIn'}


def get(url):
    return subprocess.check_output(['curl','-fsS','--max-time','25','--max-filesize','48000000',
        '--proto','=https','--compressed',url])


def eligible(catalog):
    by_pmid = collections.defaultdict(list)
    for doi, work, places, events, *_ in catalog['rows']:
        for rid, kind, date, notice, _, p, n in events:
            if kind in REL and p and n and p != n and p.isdigit() and n.isdigit():
                by_pmid[p].append([doi, rid, kind, date, n, notice, places])
    return {p:rows for p,rows in by_pmid.items() if len({r[0] for r in rows}) == 1}


def project(raw, request, candidates):
    root = ET.fromstring(raw)
    assert root.tag == 'PubmedArticleSet'
    seen, rows = set(), []
    for paper in root.findall('PubmedArticle'):
        p = paper.findtext('MedlineCitation/PMID')
        if p not in request or p in seen:
            raise ValueError('unexpected PMID')
        seen.add(p)
        dois = {x.text.strip().lower() for x in paper.findall(
            'PubmedData/ArticleIdList/ArticleId[@IdType="doi"]') if x.text}
        refs = {(x.get('RefType'),x.findtext('PMID')) for x in
                paper.findall('MedlineCitation/CommentsCorrectionsList/CommentsCorrections')}
        grants = set()
        for g in paper.findall('MedlineCitation/Article/GrantList/Grant'):
            agency, country, code = [(g.findtext(k) or '').strip() for k in ['Agency','Country','GrantID']]
            if agency and code.lower() not in ('', 'none', 'n/a', 'unknown', 'not applicable') and len(code)<=200:
                grants.add((country,agency,code))
        for doi, rid, kind, date, n, notice, places in candidates[p]:
            if dois == {doi} and (REL[kind],n) in refs and grants:
                rows.append(dict(pmid=p,doi=doi,rw=rid,kind=kind,date=date,noticePMID=n,
                    notice=notice,places=places,grants=sorted(grants)))
    if seen != set(request):
        raise ValueError('incomplete batch')
    return rows


def isolate(raw, ids, candidates):
    """Pass only uniquely returned requested PMIDs to the strict projection."""
    root = ET.fromstring(raw)
    if root.tag != 'PubmedArticleSet':
        raise ValueError('unexpected format')
    papers = root.findall('PubmedArticle')
    counts = collections.Counter(p.findtext('MedlineCitation/PMID') for p in papers)
    good = [p for p in ids if counts[p] == 1]
    if not good:
        raise ValueError('no unique requested records')
    selected = ET.Element('PubmedArticleSet')
    selected.extend(p for p in papers if p.findtext('MedlineCitation/PMID') in good)
    return good, project(ET.tostring(selected),good,candidates)


def audit(batch, ids, candidates):
    assert batch.get('requested',batch['ids'])==ids
    assert batch['ids'] and batch['ids']==[p for p in ids if p in batch['ids']]
    assert re.fullmatch('[0-9a-f]{64}',batch['sha256'])
    assert len({r['rw'] for r in batch['rows']})==len(batch['rows'])
    for r in batch['rows']:
        assert r['pmid'] in batch['ids']
        assert [r[k] for k in ['doi','rw','kind','date','noticePMID','notice','places']] in candidates[r['pmid']]
        assert r['grants'] and all(a and c for _,a,c in r['grants'])


def main():
    source = json.loads(gzip.decompress((DOCS/'world-links.gz').read_bytes()))
    candidates = eligible(source)
    # Deterministic, geographically unfiltered order, independent of notice class.
    ordered = sorted(candidates,key=lambda p:hashlib.sha256(p.encode()).digest())
    chunks = [ordered[i:i+160] for i in range(0,len(ordered),160)]
    signature = hashlib.sha256(json.dumps(candidates,sort_keys=True).encode()).hexdigest()
    today = dt.datetime.now(dt.timezone.utc).date()
    saved = {}
    if os.getenv('GITHUB_ACTIONS'):
        try:
            prev = json.loads(gzip.decompress(get(LIVE)))
            if prev['signature']==signature and prev['schema']==1:
                for b in prev['batches']:
                    i = b['index']
                    audit(b,chunks[i],candidates)
                    saved[i]=b
        except Exception:
            print('Previous public award references unavailable or new selection')
    def priority(i):
        if i not in saved:
            return 0, ''
        return (1 if saved[i]['ids'] != chunks[i] else 2), saved[i]['checked']
    todo = sorted(range(len(chunks)),key=priority)
    failures=0
    # Backfill the entire eligible register at launch. Reserve time for the remaining Pages checks.
    launch = os.getenv('GITHUB_REF') == 'refs/heads/main' and os.getenv('GITHUB_EVENT_NAME') == 'push'
    start = time.monotonic()
    for i in todo[:len(todo) if launch else 24]:
        if time.monotonic()-start > 480:
            print('Backfill will resume with the next release')
            break
        if priority(i)[0]==2 and (today-dt.date.fromisoformat(saved[i]['checked'])).days < 30:
            break
        time.sleep(.45)
        ids = chunks[i]
        try:
            raw = get(FETCH+','.join(ids))
            good, rows = isolate(raw,ids,candidates)
            if i in saved and set(saved[i]['ids'])-set(good):
                raise ValueError('refusing incomplete replacement')
            if len(good)<len(ids):
                print('Unresolved PubMed IDs',i,sorted(set(ids)-set(good)),'retained exact records',len(good))
            b = dict(index=i,requested=ids,ids=good,checked=today.isoformat(),
                     sha256=hashlib.sha256(raw).hexdigest(),rows=rows)
            audit(b,ids,candidates)
            saved[i] = b
        except Exception as e:
            failures+=1
            print('Withheld PubMed update for batch',i,type(e).__name__)
            if failures >= 3:
                break
    batches = [saved[i] for i in sorted(saved)]
    result = dict(schema=1,signature=signature,eligible=len(candidates),checked=str(today),batches=batches,
        failures=failures,revision=source['revision'])
    (DOCS/'grant-references.gz').write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    rows = [r for b in batches for r in b['rows']]
    grants = {tuple(g) for r in rows for g in r['grants']}
    print('PubMed grant references',sum(len(b['ids']) for b in batches),'of',len(candidates),'screened,',
        len({r['pmid'] for r in rows}),'articles,',len(rows),'notices,',len(grants),'distinct grant keys,',
        len({g[0] for g in grants if g[0]}),'funder countries,',failures,'failed batches')
    print('Unresolved requested IDs',sum(len(b.get('requested',b['ids']))-len(b['ids']) for b in batches))
    print('Grant-linked outcomes',dict(collections.Counter(r['kind'] for r in rows)))


if __name__=='__main__':
    main()
