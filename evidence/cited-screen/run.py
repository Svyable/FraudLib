# SPDX-License-Identifier: 0BSD
"""Discovery only. Do not infer a problem from an image similarity score."""
import concurrent.futures as cf
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from xml.etree import ElementTree as ET

import requests

prior = Path(__file__).resolve().parents[1] / 'nih-screen'
sys.path.insert(0, str(prior))
from measure import process, out

query = ('SRC:MED AND (JOURNAL:"PLoS One" OR JOURNAL:"PLoS Genetics" OR '
         'JOURNAL:"PLoS Biology") AND (TITLE_ABS:cancer OR TITLE_ABS:tumor OR '
         'TITLE_ABS:carcinoma) AND PUB_TYPE:"Research Support, N.I.H., Extramural" '
         'AND IN_PMC:Y AND CITED:[50 TO *] NOT PUB_TYPE:"Retracted Publication"')
api = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
bucket = 'https://pmc-oa-opendata.s3.amazonaws.com/'

def digest(b):
    return hashlib.sha256(b).hexdigest()

def request(url, **kw):
    for attempt in range(3):
        try:
            r = requests.get(url,timeout=25,**kw)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2**attempt)

def discover():
    old = {l.split()[0] for l in (prior/'cohort.tsv').read_text().splitlines()}
    seen = set()
    selected = []
    cursor = '*'
    for page in range(12):
        raw = request(api,params=dict(query=query+' sort_cited:y',pageSize=500,
                      cursorMark=cursor,format='json',resultType='lite'))
        (out/f'search-{page}.json').write_bytes(raw)
        data = json.loads(raw)
        rows = data['resultList']['result']
        print('PAGE',page,data['hitCount'],len(rows),digest(raw))
        for r in rows:
            pmc = r.get('pmcid','')
            doi = r.get('doi','').lower()
            n = int(r.get('citedByCount',0))
            if (pmc in seen or not re.fullmatch(r'PMC\d+',pmc) or
                not re.fullmatch(r'10\.1371/journal\.p[a-z]+\.\d+',doi) or n<50):
                continue
            seen.add(pmc)
            if pmc not in old:
                selected.append((pmc,doi.split('journal.')[1],n,r['id']))
        if len(selected)>=1200 or not rows or data.get('nextCursorMark') in [None,cursor]:
            break
        cursor = data['nextCursorMark']
        time.sleep(.5)
    print('OVERLAP',len(old & seen),'SELECTED',len(selected[:1200]))
    return selected[:1200]

def inventory(row):
    pmc,base,n,pmid = row
    prefix = pmc+'.1/'
    try:
        b = request(bucket+prefix+pmc+'.1.xml')
        root = ET.fromstring(b)
        ids = [e.text for e in root.findall('.//article-id') if e.get('pub-id-type')=='doi']
        if '10.1371/journal.'+base not in ids:
            return row,'doi-mismatch',[],{}
        captions = {}
        for f in root.iter('fig'):
            for g in f.iter('graphic'):
                key = g.get('{http://www.w3.org/1999/xlink}href','')
                m = re.fullmatch(re.escape(base)+r'\.g(\d{3})(?:\.jpg)?',key)
                if m:
                    captions[m[1]] = ' '.join(''.join(f.itertext()).split())[:280]
        return row,digest(b),sorted(captions),captions
    except Exception as exc:
        return row,type(exc).__name__,[],{}

def scan(item):
    row,h,figs,caps = item
    if not figs:
        return row,h,{},[],caps
    try:
        pmc,base,inputs,hits = process(' '.join([*row[:2],','.join(figs)]))
        return row,h,inputs,hits,caps
    except Exception as exc:
        return row,h,{k:type(exc).__name__ for k in figs},[],caps

def main():
    out.mkdir(exist_ok=True)
    manifest = Path(__file__).with_name('papers.tsv')
    selected = ([line.split() for line in manifest.read_text().splitlines()]
                if manifest.exists() else discover())
    assert selected and len({x[0] for x in selected})==len(selected)
    with cf.ThreadPoolExecutor(5) as workers:
        items = list(workers.map(inventory,selected))
        print('INVENTORY',len(items),sum(bool(i[2]) for i in items),sum(len(i[2]) for i in items))
        (out/'inventory.json').write_text(json.dumps(items))
        leaders = {}
        stats = [0]*6
        with (out/'results.jsonl').open('w') as log:
            for k,res in enumerate(workers.map(scan,items),1):
                row,h,inputs,hits,caps = res
                decoded = sum(len(v)==64 for v in inputs.values())
                print(json.dumps(res),file=log,flush=True)
                stats = [a+b for a,b in zip(stats,[bool(decoded),decoded,len(inputs)-decoded,
                                  len(hits),bool(hits),bool(inputs) and decoded==len(inputs)])]
                if hits:
                    top = max(hits)
                    leaders[row[0]] = [top[0],row,top[2:],inputs[top[2]],inputs[top[3]]]
                if k%100==0:
                    print('PROGRESS',k,stats)
        print('TOTAL decoded_papers decoded_images image_failures regions papers_with_regions complete',stats)
        print('RESULT_SHA',digest((out/'results.jsonl').read_bytes()))
        for entry in sorted(leaders.values(),reverse=True)[:45]:
            print('REVIEW_ONLY',json.dumps(entry))
        if not stats[1]:
            raise RuntimeError('No figures decoded')

if __name__=='__main__':
    main()
