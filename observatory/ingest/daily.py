"""Build the static public network. Independently retain last good snapshots."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from threading import Lock
from contextlib import nullcontext
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CURRENCIES = dict(cihr='CAD', ukri='GBP', nhmrc='AUD', nih='USD',eu='EUR',snsf='CHF',kaken='JPY')
FEEDS = [*CURRENCIES, 'rw']
LIVE = 'https://svyable.github.io/FraudLib/network.gz'
META = 'source revision sha256 asOf allRecords url attribution licence license scope sourceDate year stats official'.split()
FIELDS = 'id core title amount currency org orgId unit start end url row round sourceRow country countryName coordinatorNet directJPY indirectJPY'.split()

def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def pick(row, keys):
    return {k: row[k] for k in keys if k in row}

def require(test, reason):
    if not test:
        raise ValueError(reason)

def select(key, raw, timestamp):
    """Remove names, project free text and author lists before publishing."""
    data = pick(raw, META)
    data['checked'] = timestamp
    data['receipts'] = [pick(r, ['url', 'sha256', 'utc', 'date', 'size'])
                        for r in raw.get('receipts', raw.get('sources', []))]
    if key == 'rw':
        data['rows'] = raw['rows']
    else:
        if key in {'ukri','eu','snsf','kaken'}:
            require(raw['edition'] == 'public', 'expected public role projection')
        if key == 'nhmrc':
            require(raw['public'] is True, 'expected public lead slots')
        data['grants'] = []
        for source in raw['grants']:
            g = pick(source, FIELDS)
            require(all(p.get('name','') in ('', 'Investigator slot 1') or
                        re.fullmatch(r'UKRI-role-\d+', p['name']) for p in source['people']),
                    'unexpected named investigator')
            g['people'] = [pick(r, ['role', 'id']) for r in source['people']]
            g['papers'] = [pick(p, ['doi', 'pmid', 'grantTag', 'url','journal','year','issn','source']) for p in source['papers']]
            for p in g['papers']:
                p['doi'] = p['doi'].strip().lower()
                p['journal']=' '.join((p.get('journal') or '').split())
                year=str(p.get('year') or '')
                p['year']=int(year) if re.fullmatch('[12][0-9]{3}',year) else None
            g['amount'] = format(Decimal(str(g['amount'])), '.2f')
            data['grants'].append(g)
    check(key, data)
    return data

def check(key, data):
    datetime.fromisoformat(data['checked'])
    if key == 'rw':
        rows = data['rows']
        require(len(rows) == data["allRecords"] and len(rows) >= 70000 and len({r[0] for r in rows}) == len(rows)
                and all(len(r) == 15 and isinstance(r[13],list) for r in rows), 'notice feed incomplete')
        require(re.fullmatch('[0-9a-f]{64}',data['sha256']), 'missing source hash')
        return
    grants = data['grants']
    require(len(grants) >= dict(ukri=32,cihr=60,nih=157,nhmrc=500,eu=500,snsf=150,kaken=8)[key], 'short award feed')
    require(len({g['id'] for g in grants}) == len(grants), 'award collision')
    require(any(g['papers'] for g in grants), 'no links')
    total = 0
    for g in grants:
        require(g['id'] and g['org'] and g['currency'] == CURRENCIES[key], 'award identity')
        require(g['url'].startswith('https://'), 'missing source')
        require(re.fullmatch(r'\d+\.\d{2}',g['amount']), 'invalid amount')
        if key=='eu':
            require(g.get('countryName') and g.get('country'), 'missing coordinator geography')
            if g.get('coordinatorNet') is not None and g.get('coordinatorNet')!='':
                require(0 <= Decimal(g['coordinatorNet']) <= Decimal(g['amount']), 'coordinator share')
        if key=='kaken':
            require(g['amount'].endswith('.00') and Decimal(g['amount'])==g['directJPY']+g['indirectJPY'], 'yen breakdown')
        total += int(Decimal(g['amount'])*100)
        for person in g['people']:
            require(set(person) == {'id','role'} and person['id'], 'role schema')
        seen = set()
        for p in g['papers']:
            require(isinstance(p['journal'],str) and (p['year'] is None or type(p['year'])==int),'journal metadata')
            require(set(p)<=set('doi pmid grantTag url journal year issn source'.split()),'public paper fields')
            doi = p['doi']
            require(re.fullmatch(r'10\.\d{4,9}/\S+',doi) and doi not in seen, 'DOI collision or invalid DOI')
            require(p['url'].startswith('https://'), 'source')
            seen.add(doi)
    require(0 < total < 2**53, 'unsafe integer total')

def count(k, d):
    return len(d['rows' if k == 'rw' else 'grants'])

def replace(k, prev, producer):
    try:
        new = producer(k)
        check(k,new)
        size = count(k,prev)
        require(size <= 2*count(k,new) <= 4*size, 'large feed size change')
        if k == 'rw':
            require(new['asOf'] >= prev['asOf'], 'source regression')
        new['previousCount'] = size
        return new
    except Exception as exc:
        return retain(k,prev,type(exc).__name__)

def retain(k,prev,kind):
    # Expose only the exception class. Bodies and private paths stay out of Pages.
    print('::warning::Retaining',k,'after',kind,flush=True)
    return dict(prev,retained=utc(),failure=kind)

def stage(directory,k):
    path=directory/k
    try:
        with path.open('w',encoding='utf-8') as dest:
            json.dump(fetch(k),dest,ensure_ascii=False)
        print(k,'staged',flush=True)
        return k,None
    except Exception as exc:
        path.unlink(missing_ok=True)
        # Do not retain tracebacks and their potentially large source buffers.
        return k,type(exc).__name__

def apply_staged(directory,results,previous):
    def load(k):
        with (directory/k).open(encoding='utf-8') as src:
            return json.load(src)
    for k,kind in results.items():
        previous[k]=(retain(k,previous[k],kind) if kind else replace(k,previous[k],load))
    require(any('retained' not in previous[k] for k in results),
            'all sources failed, retain deployment')

NCBI = Lock()
BULK = Lock()

def fetch(k):
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td)/'slice.json'
        script = {'rw':HERE/'notices.py','nih':HERE/'nih.py'}.get(k,HERE/k/'refresh.py')
        # Serialize access to the shared NCBI endpoint across four collectors.
        with NCBI if k in ('cihr','kaken') else (BULK if k in ('eu','snsf','rw','nhmrc') else nullcontext()):
            subprocess.run([sys.executable, '-B', str(script), '--public', '--out',str(dest)],
                           cwd=td, check=True, timeout=390, stdout=subprocess.DEVNULL)
        if k in ('nih','ukri'):
            with NCBI:
                subprocess.run([sys.executable,'-B',str(HERE/'journals.py'),str(dest)],
                               cwd=td,check=True,timeout=260)
        return select(k,json.loads(dest.read_bytes()),utc())

def read(payload):
    data = json.loads(gzip.decompress(payload))
    require(data['version']==2 and data['edition']=='public', 'release schema')
    for k in FEEDS:
        check(k,data['feeds'][k])
    return data

def write(path, feeds):
    obj = dict(version=2,edition='public',built=utc(),feeds=feeds)
    payload = gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':'),
                                        allow_nan=False).encode(),mtime=0)
    for key in FEEDS:
        check(key,feeds[key])
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(payload)
    tmp.replace(path)
    print(hashlib.sha256(payload).hexdigest(), path)

def restore(seed):
    try:
        data = subprocess.check_output(['curl','--fail','--silent','--max-time','45',
                                        '--max-filesize','16000000',LIVE])
        live = read(data)['built']
        if live > read(seed)['built']:
            return data
    except Exception:
        print('::warning::Previous Pages snapshot unavailable. Using the repository baseline.')
    return seed

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--inputs', type=Path, help='seed directory of eight projected JSON files')
    ap.add_argument('--restore',action='store_true')
    ap.add_argument('--refresh',action='store_true')
    args = ap.parse_args()
    if args.inputs:
        baseline={k:select(k,json.loads((args.inputs/(k+'.json')).read_bytes()),utc()) for k in FEEDS}
        write(args.out,baseline)
        del baseline
    payload = args.out.read_bytes()
    if args.restore:
        payload = restore(payload)
        args.out.write_bytes(payload)
    if args.refresh:
        # Collect before decoding the previous release. Bulk archive readers run one
        # at a time. Keep failures isolated and never write intermediate raw files to docs.
        with tempfile.TemporaryDirectory() as td:
            directory=Path(td)
            order=('ukri','cihr','eu','nih','kaken','nhmrc','snsf','rw')
            require(set(order)==set(FEEDS) and len(order)==len(FEEDS),'refresh order incomplete')
            with ThreadPoolExecutor(max_workers=5) as pool:
                results=dict(pool.map(lambda k:stage(directory,k),order))
            updated=read(payload)['feeds']
            apply_staged(directory,results,updated)
            write(args.out, updated)
            del updated
    for k,d in read(args.out.read_bytes())['feeds'].items():
        print(k, count(k,d), d['checked'], d.get('failure','OK'))

if __name__ == '__main__':
    main()
