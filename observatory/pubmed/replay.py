"""Replay verified projections in NLM order and publish one atomic materialized view."""
from array import array
from collections import Counter
from datetime import date
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import ingest as src

WIDTH = 100000
BRANCH = 'pubmed-index-26'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Index:
    def __init__(self):
        self.state = array('H')
        self.hist = [0]*2049
        self.events = Counter()
        self.receipts = []
        self.checkpoints = []

    def apply(self, receipt, data):
        n = len(self.receipts)+1
        src.require(receipt['file']==src.name(n), 'Nonsequential input')
        state, hist = self.state, self.hist
        replaced = removed = books = deletes = 0
        for pid, mask in src.EVENT.iter_unpack(data):
            if not (0 < pid < 100000000 and
                    (mask in (0,2048) or (mask & 1 and mask < 2048 and
                                         (not mask & 4 or mask & 2)))):
                raise ValueError('Invalid public event')
            if pid >= len(state):
                state.extend(array('H',[0])*((pid//WIDTH+1)*WIDTH-len(state)))
            old = state[pid]
            if old:
                hist[old] -= 1
                if mask:
                    replaced += 1
                else:
                    removed += 1
            if mask:
                hist[mask] += 1
                if mask==2048:
                    books += 1
            else:
                deletes += 1
            state[pid] = mask
        src.require((books,deletes)==(receipt['books'],receipt['deletes']), 'Event counts disagree')
        self.events.update({k:receipt[k] for k in
                            ('articles','books','deletes','within','outside','context')})
        self.events.update(replaced=replaced, removed=removed)
        self.receipts.append(dict(receipt, replaced=replaced, removed=removed))

    def summary(self):
        active = sum(self.hist)
        e = self.events
        src.require(active==e['articles']+e['books']-e['replaced']-e['removed'], 'PMID balance failed')
        def count(bit):
            return sum(v for i,v in enumerate(self.hist) if i & bit)
        return dict(through=len(self.receipts),date=self.receipts[-1]['date'],
                    active=active, articles=count(1),books=self.hist[2048],
                    abstracts=count(2),testable=count(4),
                    roles={k:count(8<<i) for i,k in enumerate(src.ROLES)}, events=dict(e))

    def replay(self, dates, read, baseline=src.BASELINE, previous=()):
        src.require(len(dates)>=max(baseline,len(previous)), 'Inventory regressed')
        window_start = None
        for n,day in enumerate(dates,1):
            if n>baseline:
                current = date.fromisoformat(day)
                if window_start is None:
                    window_start = current
                elif (current-window_start).days >= 15:
                    self.checkpoints.append(self.summary())
                    window_start = current
            r, data = src.decode(read(n), n)
            src.require(r['date']==day, 'Source date changed')
            if n<=len(previous):
                for key in ('file','sha256','md5','events_sha256','date','articles','books','deletes',
                            'within','outside','context'):
                    src.require(r[key]==previous[n-1][key], 'Published input changed at '+src.name(n))
            self.apply(r,data)
            if n==baseline:
                self.checkpoints.append(self.summary())
            if n%100==0 or n in (baseline,len(dates)):
                print(n,'files applied',self.summary()['active'],'active PMIDs',flush=True)
        if len(dates)>baseline:
            self.checkpoints.append(self.summary())
        # Independent census at the end, including absent IDs.
        census = Counter(self.state)
        census.pop(0,None)
        src.require(census=={i:v for i,v in enumerate(self.hist) if v}, 'Live census disagrees')

    def save(self, dest):
        src.require(sys.byteorder=='little' and self.state.itemsize==2,'Unsupported host')
        blocks={}
        for i in range(0,len(self.state),WIDTH):
            raw = self.state[i:i+WIDTH].tobytes()
            key = str(i//WIDTH)
            blocks[key]=digest(raw)
            (dest/(key+'.gz')).write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
        (dest/'ledger.json').write_text(json.dumps(self.receipts, indent=1)+'\n')
        catalog=dict(format=src.FORMAT, width=WIDTH, blocks=blocks, roles=src.ROLES,
                     revision=os.getenv('GITHUB_SHA','local'), run=os.getenv('GITHUB_RUN_ID','local'),
                     baseline=self.checkpoints[0], latest=self.summary(), snapshots=self.checkpoints)
        (dest/'coverage.json').write_text(json.dumps(catalog,indent=1)+'\n')


def main():
    dates=json.loads(Path('inventory.json').read_text())
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        dest = work/'live'
        src.worktree(BRANCH,dest)
        ledger = dest/'ledger.json'
        previous=json.loads(ledger.read_text()) if ledger.exists() else []
        for k in range(src.WORKERS):
            src.worktree(src.branch_for(k),work/str(k))
        index=Index()
        index.replay(dates,lambda n:(work/str(src.lane(n))/f'{n:04d}.gz').read_bytes(),
                     previous=previous)
        if len(previous)!=len(dates) or not (dest/'coverage.json').exists():
            index.save(dest)
            src.publish(dest, BRANCH, 'Replay NLM PubMed through '+src.name(len(dates)))
        print(json.dumps(index.summary()))


if __name__=='__main__':
    main()
