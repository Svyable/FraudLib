"""Fetch only the previously fingerprinted XML inputs. Local cache never committed."""
from pathlib import Path
import sys, json, gzip, base64, hashlib, urllib.request, time, concurrent.futures
# A later copy at the same PMC key. Only the table-level inventory
# accepts this separate fingerprint, with a DOI and table check at extraction.
REFRESH={'PMC13254330':'f2bf7e2fdb7539d01c944c5c3c60dadb904dcfdd9166a1a44cb24765f6bbf9cf'}
def read(name):
    return json.loads(gzip.decompress(base64.b64decode(Path(name+'.b64').read_bytes())))
def collect(p):
    path=Path('xml',p+('.recheck.xml' if p in REFRESH else '.xml'))
    key=p+'.1'
    for attempt in range(3):
        try:
            raw=path.read_bytes() if path.exists() else urllib.request.urlopen(
                f'https://pmc-oa-opendata.s3.amazonaws.com/{key}/{key}.xml',timeout=30).read()
            if hashlib.sha256(raw).hexdigest()!=hashes[p]: raise ValueError('source version mismatch')
            path.write_bytes(raw)
            return True
        except Exception as err:
            if attempt==2: print(p,str(err),flush=True)
            else: time.sleep(1+attempt)
    return False
if __name__=='__main__':
    Path('xml').mkdir(exist_ok=True)
    hashes={x[0]:x[3] for x in read('sample') if x[1]=='ok'}
    hashes['PMC4365049']='dcc2c05a1142ecf0dc9736b35082ef3ad3cf097fee4c16781e6353c8360becbd'
    if '--all' in sys.argv:hashes.update(REFRESH)
    pmcs=sorted(x[0] for x in read('sample') if x[1]=='ok' and x[4]) if '--all' in sys.argv else sorted(p for p,_ in read('cells'))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        ok=list(pool.map(collect,pmcs+['PMC4365049']))
    if not all(ok): raise SystemExit('incomplete source set')
    print(len(ok),'verified article versions')
