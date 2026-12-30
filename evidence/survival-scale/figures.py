"""Screen candidate figure labels. Retain identifiers and counts only."""
import concurrent.futures, hashlib, json, re, subprocess, os
from pathlib import Path
import requests
src=Path('screen.json').read_bytes()
assert hashlib.sha256(src).hexdigest()=='7c34d8b78404518886097182e5388bac570b2533c8912b95ba266bebdb45dcfe'
rows=json.loads(src)
for r in rows:
    if r.get('flags'): print('ALL',r['stem'],r['flags'])
print('PARTITION',sum(bool(r.get('text') or r.get('figs')) for r in rows))
targets=[(r['pmc'],r['stem'],f) for r in rows for f in r.get('figs',[])]
def inspect(item):
    pmc,stem,f=item
    m=re.search(r'[.-]g(\d{3})$',f or '')
    if not m: return [*item,'unknown']
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{stem}.g{m[1]}.jpg'
    try:
        r=requests.get(url,timeout=25)
        r.raise_for_status()
        text=subprocess.run(['tesseract','stdin','stdout','--psm','6'],input=r.content,
          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=20,
          env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode()
        risk=bool(re.search(r'\brisk\b',text,re.I))
        seq=[re.findall(r'\b\d{1,4}\b',line) for line in text.splitlines()]
        seq=[x for x in seq if len(x)>=4]
        return [*item,hashlib.sha256(r.content).hexdigest(),risk,len(seq)]
    except Exception as exc: return [*item,type(exc).__name__]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(inspect,targets))
print('FIGURES',len(results),sum(len(x)==6 for x in results),sum(len(x)==6 and x[4] for x in results))
for row in results:
    if len(row)==6 and row[4]: print('RISK',*row)
Path('figures.json').write_text(json.dumps(results))
print('FIGURE_HASH',hashlib.sha256(Path('figures.json').read_bytes()).hexdigest())
