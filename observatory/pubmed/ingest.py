"""Build replayable, public PMID indexing events. Never retain per-paper arithmetic results."""
import concurrent.futures as futures
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import time

import scan

BASELINE = 1334
WORKERS = 8
ROOT = 'https://ftp.ncbi.nlm.nih.gov/pubmed/'
FORMAT = 1
EVENT = struct.Struct('<IH')
ROLES = list(scan.REL.values())
HERE = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def fetch(url, dest):
    sp.run(['curl', '--fail', '--silent', '--show-error', '--retry', '4',
            '--retry-all-errors', '--connect-timeout', '25', '--max-time', '240',
            '--max-filesize', '300000000', '--output', str(dest), url], check=True)


def listing(text):
    return {int(n): date for n, date in re.findall(
        r'>pubmed26n(\d{4})\.xml\.gz</a>\s+(\d{4}-\d\d-\d\d)', text)}


def plan(baseline, updates):
    require(sorted(baseline) == list(range(1, BASELINE+1)), 'Incomplete or changed 2026 baseline')
    require(updates and sorted(updates) == list(range(BASELINE+1, max(updates)+1)),
            'Update inventory gap or rollover')
    return [baseline.get(i) or updates[i] for i in range(1, max(updates)+1)]


def inventory():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'files'
        tables = []
        for folder in ('baseline', 'updatefiles'):
            fetch(ROOT+folder+'/', path)
            tables.append(listing(path.read_text()))
        return plan(*tables)


def name(n):
    return f'pubmed26n{n:04d}.xml.gz'


def download(n, folder):
    group = 'baseline' if n <= BASELINE else 'updatefiles'
    for suffix in ['.md5','']:
        filename = name(n)+suffix
        fetch(ROOT+group+'/'+filename, folder/filename)
    return scan.capture(folder, name(n))


def project(stream, *, section_aware=False):
    events = bytearray()
    totals = dict(articles=0, books=0, deletes=0, within=0, outside=0, context=0)
    if section_aware:
        totals['markup_context'] = 0
    for line in stream:
        pid, flags, abstract = line.rstrip(b'\n').split(b'\t',2)
        flags = int(flags)
        if section_aware:
            sections = scan.projection_sections(abstract)
        else:
            require(abstract not in (b'S2', b'S2M') and not abstract.startswith((b'S2\x1f', b'S2M\x1f')),
                    'section protocol mismatch')
        if flags in (0, 2048):
            if section_aware:
                require(not sections, 'non-article section frame')
            totals['deletes' if not flags else 'books'] += 1
        else:
            totals['articles'] += 1
            if section_aware:
                # Unicode whitespace and section-local offsets use the same Python normalization.
                flags = (flags & ~2) | (2 if any(s["text"] for s in sections) else 0)
                hits = scan.extract_sections(sections)
            else:
                hits = scan.extract(' '.join(abstract.decode('utf8').split())) if abstract else ()
            for *_, outcome in hits:
                totals[outcome] += 1
                if outcome not in ('context', 'markup_context'):
                    flags |= 4
        events.extend(EVENT.pack(int(pid),flags))
    require(events, 'Empty event file')
    return bytes(events), totals


def project_file(exe, path, *, section_aware=False):
    args = [str(exe)] + (['--section-aware'] if section_aware else []) + [str(path)]
    with sp.Popen(args, stdout=sp.PIPE) as child:
        try:
            data, counts = project(child.stdout, section_aware=section_aware)
        except BaseException:
            child.kill()
            raise
        require(child.wait() == 0, 'XML or gzip failure')
    return data, counts


def encode(data, receipt):
    receipt.update(format=FORMAT, events_sha256=hashlib.sha256(data).hexdigest())
    return gzip.compress(json.dumps(receipt, sort_keys=True).encode()+b'\n'+data,
                         compresslevel=3, mtime=0)


def decode(blob, n):
    header, data = gzip.decompress(blob).split(b'\n',1)
    r = json.loads(header)
    require(r['file']==name(n) and r['format']==FORMAT and
            r['events_sha256']==hashlib.sha256(data).hexdigest() and
            re.fullmatch('[0-9a-f]{32}', r['md5']) and re.fullmatch('[0-9a-f]{64}',r['sha256']) and
            len(data)==EVENT.size*(r['articles']+r['books']+r['deletes']), 'Invalid projection')
    return r, data


def build(n, exe, folder, receipt, date):
    data, counts = project_file(exe, folder/name(n))
    receipt.update(counts, date=date, revision=os.getenv('GITHUB_SHA','local'))
    blob = encode(data, receipt)
    decode(blob,n)
    return blob


def git(*args, cwd=None):
    return sp.check_output(['git', *map(str,args)], cwd=cwd, text=True).strip()


def worktree(branch, dest):
    ref = 'refs/heads/'+branch
    if git('ls-remote', '--heads', 'origin', ref):
        git('fetch','--depth=1','origin',ref)
        git('worktree','add','--detach', dest, 'FETCH_HEAD')
    else:
        git('worktree','add','--orphan','-b',branch,dest)
        (dest/'README.md').write_text(
            'Derived from NLM PubMed. This snapshot can be incomplete or outdated. '
            'NLM does not endorse these analyses. See the '
            '[method](https://github.com/Svyable/FraudLib/tree/main/observatory/pubmed). \n')


def publish(dest, branch, message):
    git('add','.',cwd=dest)
    if git('diff','--cached','--name-only',cwd=dest):
        git('-c','user.name=github-actions[bot]','-c',
            'user.email=41898282+github-actions[bot]@users.noreply.github.com',
            'commit','-qm',message,cwd=dest)
        git('push','origin','HEAD:refs/heads/'+branch,cwd=dest)


def lane(n):
    return (n-1)%WORKERS


def branch_for(k):
    return f'pubmed-26-stage-{k}'


def stage(k, dates, exe):
    require(0<=k<WORKERS,'Invalid lane')
    branch=branch_for(k)
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'state'
        worktree(branch,dest)
        todo=[]
        for n,date in enumerate(dates,1):
            if lane(n)!=k:
                continue
            path=dest/f'{n:04d}.gz'
            if not path.exists():
                todo.append(n)
            else:
                receipt,_=decode(path.read_bytes(),n)
                require(receipt['date']==date,'NLM source date changed')
        if not todo:
            print('Already staged', k)
            return
        print('Staging',len(todo),'files on lane', k, flush=True)
        count=0

        def finish(job):
            nonlocal count
            number,future,folder=job
            blob=future.result()
            folder.cleanup()
            (dest/f'{number:04d}.gz').write_bytes(blob)
            count+=1
            print('Verified',name(number), flush=True)
            if count in (1,5) or count%15==0:
                publish(dest,branch,'Verified NLM projections through '+name(number))

        # One downloader per lane. Parsing overlaps the next transfer.
        pending=[]
        try:
            with futures.ThreadPoolExecutor(max_workers=2) as pool:
                for n in todo:
                    if len(pending)>=2:
                        finish(pending.pop(0))
                    folder=tempfile.TemporaryDirectory(dir=tmp)
                    local=Path(folder.name)
                    receipt=download(n,local)
                    pending.append((n,pool.submit(build,n,exe,local,receipt,dates[n-1]),folder))
                for job in pending:
                    finish(job)
        finally:
            if count:
                publish(dest,branch,f'Checkpoint {count} verified PubMed files in lane {k}')


if __name__=='__main__':
    if sys.argv[1]=='plan':
        dates=inventory()
        print('Verified directory sequence',len(dates))
        Path('inventory.json').write_text(json.dumps(dates))
    elif sys.argv[1]=='stage':
        stage(int(sys.argv[2]), json.loads(Path('inventory.json').read_text()), Path(sys.argv[3]).resolve())
    else:
        raise SystemExit('Use plan or stage')
