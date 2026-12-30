"""Aggregate citation screen. Local context review is explicitly opt-in."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
import re
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'measurement'))
import fetch

REV = 'c29e8d8790038536954bad885ab7a6227262c24c'
WATCH = 'https://gitlab.com/crossref/retraction-watch-data/-/raw/'+REV+'/retraction_watch.csv'
DIGEST = 'ee0e2ede128c088fe07fe89652c5f28c4fd4b0135d2a8c52161e3c304c967916'
SUMMARY = HERE.parents[1]/'docs'/'citation-audit'/'coverage.json'
QUERY = 'OPEN_ACCESS:Y AND HAS_FT:Y AND PUB_TYPE:"Meta-Analysis" AND TITLE:"randomized" AND FIRST_PDATE:[2020-01-01 TO 2025-12-31]'
FRAMES = {'synthesis':[HERE/f'frame{i}.tsv' for i in (1,2,3)],
          'measurement':[HERE.parent/'measurement'/'frame.tsv']}
WORDS = re.compile(r'\b(?:retract(?:ed|ions?)?|withdraw(?:n|al)?|expression of concern)\b',re.I)


def token(kind, value):
    value = (value or '').strip().lower()
    if kind=='pmid' and re.fullmatch('[1-9][0-9]*',value):
        return 'p:'+value
    if kind=='doi':
        value = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',value)
        if re.fullmatch(r'10\.[0-9]{4,9}/\S+',value):
            return 'd:'+value
    return None


def identifiers(row,prefix):
    return {token('doi',row[prefix+'DOI']),token('pmid',row[prefix+'PubMedID'])}-{None}


def catalog(records):
    index = defaultdict(set)
    notices = set()
    items = {}
    for row in records:
        key = row['Record ID']
        if key in items:
            raise ValueError('duplicate notice record')
        original = identifiers(row,'OriginalPaper')
        for term in original:
            index[term].add(key)
        notices.update(identifiers(row,'Retraction'))
        items[key] = (original,row)
    return index,notices,items


def classify(keys,db):
    index,notices,items = db
    if not keys:
        return 'no_id',None
    if any(sum(x[:2]==prefix for x in keys)>1 for prefix in ('d:','p:')):
        return 'ambiguous',None
    hits = set().union(*(index.get(x,()) for x in keys))
    if notices & keys:
        return ('ambiguous' if hits else 'notice'),None
    if not hits:
        return 'unmatched',None
    if len(hits)!=1:
        return 'ambiguous',None
    original,row = items[next(iter(hits))]
    # Check alternate identifiers of the target, e.g. a DOI-only reinstatement.
    if any(len(index[x])>1 or x in notices for x in original):
        return 'ambiguous',None
    if any(x[:2]==y[:2] and x!=y for x in keys for y in original):
        return 'ambiguous',None
    if row['RetractionNature']!='Retraction':
        return 'other_status',None
    return 'matched',row


def exact(node):
    if node is not None:
        try:
            return date(*(int(node.findtext(k)) for k in ('year','month','day')))
        except (TypeError,ValueError):
            pass


def timing(tree,day):
    meta = tree.find('front/article-meta')
    times = [exact(n) for n in meta.findall('pub-date')
             if n.get('pub-type') in ('epub','epub-ppub') or
             (n.get('publication-format')=='electronic' and n.get('date-type') in (None,'pub'))]
    try:
        notice = datetime.strptime(day.split()[0],'%m/%d/%Y').date()
    except (ValueError,IndexError):
        return 'unknown'
    if not times or None in times or len(set(times))!=1:
        return 'unknown'
    pub = times[0]
    accepted = exact(meta.find('history/date[@date-type="accepted"]'))
    received = exact(meta.find('history/date[@date-type="received"]'))
    if (accepted and accepted>pub) or (received and received>(accepted or pub)):
        return 'unknown'
    if notice>pub:
        return 'later'
    if notice==pub:
        return 'same_day'
    if received and notice<received:
        return 'before_receipt'
    if accepted and notice>accepted:
        return 'after_acceptance'
    if received and accepted and received<notice<accepted:
        return 'during_review'
    return 'earlier_other'


def context(x):
    """Prefer table location. Never expand compressed citation ranges."""
    nodes = list(x.iterancestors())
    table = any(n.tag=='table-wrap' for n in nodes)
    local = next((n for n in nodes if n.tag in ('p','tr','caption')),x)
    return table,bool(WORDS.search(' '.join(local.itertext())))


def screen_one(tree,db):
    xrefs = defaultdict(list)
    for x in tree.iterfind('body//xref[@ref-type="bibr"]'):
        for rid in x.get('rid','').split():
            xrefs[rid].append(x)
    refs = tree.findall('back//ref')
    ids = Counter(r.get('id') for r in refs)
    for ref in refs:
        keys = {token(x.get('pub-id-type'),x.text) for x in ref.iter('pub-id')}-{None}
        status,row = classify(keys,db)
        if not row:
            yield status,None
            continue
        rid = ref.get('id')
        blocks = [context(x) for x in xrefs.get(rid,())] if rid and ids[rid]==1 else []
        yield status,dict(rid=rid,record=row['Record ID'],date=timing(tree,row['RetractionDate']),
                          identifiers=len(keys & identifiers(row,'OriginalPaper')),
                          location='table' if any(t for t,_ in blocks) else 'body' if blocks else 'unlinked',
                          cue=any(cue for _,cue in blocks))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(frame,cache,db,queue=None):
    counts = Counter()
    locations = Counter()
    dates = Counter()
    breakdown = defaultdict(Counter)
    papers,records,pairs = set(),set(),set()
    roster = set()
    fingerprint = hashlib.sha256()
    for path in frame:
        for line in path.read_text().splitlines():
            pid,sha = line.split('\t')
            assert re.fullmatch('PMC[0-9]+',pid) and pid not in roster
            roster.add(pid)
            if sha.startswith('missing-'):
                counts['missing']+=1
                continue
            raw = (cache/(pid+'.xml')).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sha:
                raise ValueError('JATS version drift '+pid)
            tree = fetch.parse(raw,pid)
            counts['articles']+=1
            for status,match in screen_one(tree,db):
                counts['references']+=1
                counts[status]+=1
                if match is None:
                    continue
                papers.add(pid)
                records.add(match['record'])
                pairs.add((pid,match['record']))
                locations[match['location']]+=1
                dates[match['date']]+=1
                breakdown[match['location']][match['date']]+=1
                counts['dual']+=int(match['identifiers']==2)
                counts['local_cue']+=int(match['cue'])
                item = json.dumps(dict(pmcid=pid,**match),sort_keys=True)+'\n'
                fingerprint.update(item.encode())
                if queue:
                    queue.write(item)
    counts.update(dict(papers=len(papers),targets=len(records),pairs=len(pairs)))
    return dict(breakdown=dict(breakdown),totals=dict(counts),locations=dict(locations),dates=dict(dates),
                matches_sha256=fingerprint.hexdigest(),frame_sha256=[digest(p) for p in frame]),roster


def download(cache,frames):
    cache.mkdir(exist_ok=True,parents=True)
    csv_path = cache/'retraction_watch.csv'
    if not csv_path.exists():
        with urllib.request.urlopen(WATCH,timeout=120) as r:
            data = r.read(90_000_001)
        if hashlib.sha256(data).hexdigest()!=DIGEST:
            raise ValueError('watch version drift')
        csv_path.write_bytes(data)
    for frame in frames:
        for path in frame:
            fetch.IDS = path
            fetch.main(cache)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--local-queue',action='store_true',help='write a new review.jsonl in cache')
    parser.add_argument('--frame',type=Path,help='custom PMCID + SHA-256 TSV. No frozen comparison')
    parser.add_argument('--write',action='store_true',help='regenerate frozen aggregate')
    args = parser.parse_args()
    frames = {'custom':[args.frame]} if args.frame else FRAMES
    if args.download:
        download(args.cache,frames.values())
    watch = args.cache/'retraction_watch.csv'
    if digest(watch)!=DIGEST:
        raise ValueError('Retraction Watch version drift')
    with watch.open(encoding='utf-8-sig',newline='') as f:
        db = catalog(csv.DictReader(f))
    report = dict(query=QUERY,watch=WATCH,watch_sha256=DIGEST,records=len(db[2]),
                  retractions=sum(r['RetractionNature']=='Retraction' for _,r in db[2].values()))
    roster = set()
    queue = (args.cache/'review.jsonl').open('x') if args.local_queue else None
    try:
        for name,frame in frames.items():
            report[name],ids = audit(frame,args.cache,db,queue)
            if ids & roster:
                raise ValueError('frames overlap')
            roster |= ids
    finally:
        if queue:
            queue.close()
    result = json.dumps(report,indent=2,sort_keys=True)+'\n'
    print(result,end='')
    if args.frame:
        return
    if args.write:
        SUMMARY.write_text(result)
    assert SUMMARY.read_text()==result, 'screen differs from frozen aggregate'


if __name__=='__main__':
    main()
