"""Inventory first-version PMC articles. Report only numerical leads for review."""
import base64, concurrent.futures, hashlib, json, re, time, zlib
from pathlib import Path
from xml.etree import ElementTree as ET
import requests

manifest=zlib.decompress(base64.b64decode(Path('evidence/citation-review/papers.tsv.zlib.b64').read_bytes()))
assert hashlib.sha256(manifest).hexdigest()=='da26ae6486e1e5d4ed80e41ba6810548f143b67145223d8e43b834bd60a04882'
papers=[line.split('\t')[:4] for line in manifest.decode().splitlines()]
assert len(papers)==len({p[0] for p in papers})==1200
def norm(e):
    return ' '.join(''.join(e.itertext()).split())
def check(p):
    pmc,stem,cites,pid=p
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{pmc}.1.xml'
    result=dict(pmc=pmc,stem=stem,pmid=pid,cites=int(cites))
    for attempt in range(3):
        try:
            r=requests.get(url,timeout=25)
            r.raise_for_status()
            root=ET.fromstring(r.content)
            if '10.1371/journal.'+stem not in [e.text for e in root.findall('.//article-id[@pub-id-type="doi"]')]:
                return dict(result,failed='doi')
            break
        except (requests.RequestException,ET.ParseError) as err:
            if attempt==2:
                return dict(result,failed=type(err).__name__)
            time.sleep(2**attempt)
    result['hash']=hashlib.sha256(r.content).hexdigest()
    body=root.find('body')
    if body is None:
        return dict(result,failed='body')
    full=norm(body)
    tags=r'Kaplan.{0,3}Meier|log.rank|survival (?:curve|probability|analysis)|Cox (?:proportional|regression)'
    result['text']=bool(re.search(tags,full,re.I))
    result['figs']=[e.get('id') for e in body.findall('.//fig') if re.search(tags+'|survival',norm(e),re.I)]
    result['tables']=0
    result['pairs']=0
    result['flags']=[]
    if result['text'] or result['figs']:
        for t in body.findall('.//table-wrap'):
            if not re.search(r'hazard|\bHRs?\b|survival|Cox',norm(t),re.I):
                continue
            result['tables']+=1
            for row in t.findall('.//tr'):
                cells=' '.join(norm(e) for e in row if e.tag in ('td','th'))
                for match in re.finditer(r'(?<![\d.])(\d+\.\d+)\s*[\(\[]?\s*(\d+\.\d+)\s*(?:[-–—−]|to)\s*(\d+\.\d+)',cells):
                    a,b,c=map(float,match.groups())
                    result['pairs']+=1
                    if not b<=a<=c:
                        result['flags'].append([t.get('id'),*match.groups()])
    return result

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    rows=list(pool.map(check,papers))
Path('screen.json').write_text(json.dumps(rows,sort_keys=True))
print('COVERAGE',len(rows),sum('failed' in x for x in rows),sum(x.get('text',0) for x in rows),sum(bool(x.get('figs')) for x in rows),sum(x.get('tables',0) for x in rows),sum(x.get('pairs',0) for x in rows))
for x in rows:
    if x.get('flags'):
        print('LEAD',x['pmc'],x['stem'],x['pmid'],x['cites'],x['hash'],x['flags'][:6])
print('FLAGS',sum(bool(x.get('flags')) for x in rows),sum(len(x.get('flags',[])) for x in rows))
print('DIGEST',hashlib.sha256(Path('screen.json').read_bytes()).hexdigest())
