"""Screen anonymous item blocks under an explicit single-factor model."""
from collections import Counter, defaultdict
from itertools import combinations
from fractions import Fraction as F
from pathlib import Path
import argparse
import hashlib
import json
import re
import unicodedata
from fetch import parse, IDS

OUT = IDS.parents[2]/'docs'/'measurement'
DEC = re.compile(r'(?:0?\.[0-9]{1,6}|1\.0{1,6})')

def cell(s):
    if not isinstance(s,str) or not DEC.fullmatch(s):
        raise ValueError("need an unsigned decimal in [0,1] with printed precision")
    den=2*10**len(s.split('.')[1])
    v=2*int(s.replace('.',''))
    return F(max(0,v-1),den), F(min(den,v+1),den)

def classify(row):
    x=row['loads']
    if not 2<=len(x)<=80:
        raise ValueError("expected 2 to 80 loadings")
    n=len(x)
    lo,hi=zip(*(cell(t) for t in x))
    a,r=cell(row['ave']),cell(row['cr'])
    def stats(z):
        q=sum(t*t for t in z)
        return q/n, sum(z)**2/(sum(z)**2+n-q)
    A,R=zip(stats(lo),stats(hi))
    def side(c,b):
        if c[0]>b[1]: return 'high'
        if c[1]<b[0]: return 'low'
        return 'overlap'
    return dict(a=side(a,A), r=side(r,R),
                joint=r[0]*(1-a[1])>n*a[1]*(1-r[0]),
                ave=list(map(float,A)), cr=list(map(float,R)),
                above=a[1]<F(1,2)<A[0], below=A[1]<F(1,2)<a[0])

def header(s):
    s=unicodedata.normalize('NFKC',s).lower().replace('ρ','rho')
    s=re.sub('[^a-z]','',s)
    if s in ('loading','outerloading','outerloadings','loadings','fl','factorloading',
             'factorloadings','standardizedloadings','standardizedfactorloading',
             'standardizedfactorloadings','standardisedloadings','itemloadings'):
        return 'loads'
    if s in ('cr','compositereliability','compositereliabilitycr','constructreliability',
             'constructreliabilitycr','rhoc','compositereliabilityrhoc'):
        return 'cr'
    if s in ('ave','averagevarianceextracted','averagevarianceextractedave'):
        return 'ave'

def grid(table):
    # Track cell origins. Equal printed values do not imply a merged cell.
    slots={}
    rows=table.xpath('./tr|./thead/tr|./tbody/tr')
    for i,row in enumerate(rows):
        j=0
        for el in row.xpath('./td|./th'):
            while (i,j) in slots: j+=1
            w=int(el.get('colspan','1'))
            h=int(el.get('rowspan','1'))
            if w<1 or h<1 or i+h>len(rows) or j+w>100: raise ValueError('span')
            txt=' '.join(''.join(el.itertext()).split())
            for ii in range(i,i+h):
                for jj in range(j,j+w):
                    if (ii,jj) in slots: raise ValueError('overlap')
                    slots[ii,jj]=(txt,i,j,h,w)
            j+=w
    width=max((j for i,j in slots),default=-1)+1
    if len(slots)!=width*len(rows) or not rows: raise ValueError('ragged')
    return [[slots[i,j] for j in range(width)] for i in range(len(rows))]

def extract(table,counts):
    counts['tables']+=1
    if table.xpath('.//table'): return
    try: rows=grid(table)
    except ValueError:
        counts['grid_skip']+=1
        return
    cols=None
    for index,head in enumerate(rows[:3]):
        names=[header(c[0]) for c in head]
        if all(names.count(s)==1 for s in ('loads','cr','ave')):
            cols=[names.index(s) for s in ('loads','cr','ave')]
            break
    if not cols: return
    counts['headers']+=1
    # Require one loading per row. Summaries must occupy matching merged
    # cells or start a run of blank summary cells on rectangular item rows.
    body=[[row[j] for j in cols] for row in rows[index+1:]]
    for i,(load,cr,ave) in enumerate(body):
        if cr[1]!=i+index+1 or ave[1]!=i+index+1: continue
        if not (cr[0] and ave[0]): continue
        counts['anchors']+=1
        if not all(DEC.fullmatch(c[0]) and c[4]==1 for c in (cr,ave)): continue
        if cr[3]!=ave[3]: continue
        end=i+cr[3]
        if cr[3]==1:
            while end<len(body) and all(not c[0] for c in body[end][1:]): end+=1
        if not 2<=end-i<=80: continue
        items=[row[0] for row in body[i:end]]
        if not all(DEC.fullmatch(x[0]) and x[3:]==(1,1) for x in items): continue
        counts['blocks']+=1
        yield i+index+2,dict(loads=[x[0] for x in items],ave=ave[0],cr=cr[0])

def scan(folder,private=None):
    counts=Counter()
    versions=IDS.read_text().splitlines()
    assert len(versions)==len(set(s.split('\t')[0] for s in versions))
    review=[]
    copies=defaultdict(set)
    for line in versions:
        pid,sha=line.split('\t')
        if sha.startswith('missing-'):
            counts['unavailable']+=1
            continue
        raw=(folder/(pid+'.xml')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('version drift '+pid)
        root=parse(raw,pid)
        counts['retrieved']+=1
        hits=0
        for j,t in enumerate(root.xpath('//table-wrap/table'),1):
            for i,row in extract(t,counts):
                hits+=1
                copies[tuple(row['loads'])+(row['ave'],row['cr'])].add(pid)
                res=classify(row)
                for name in ('a','r'):
                    counts[name+'_'+res[name]]+=1
                for name in ('joint','above','below'):
                    counts[name]+=int(res[name])
                both=res['a']==res['r']=='overlap'
                counts['joint_only']+=int(both and res['joint'])
                counts['no_exclusion']+=int(both and not res['joint'])
                if private:
                    review.append(dict(pmcid=pid,table=j,start=i,**row,result=res))
        counts['with_blocks']+=int(hits>0)
    pairs=Counter(pair for owners in copies.values() for pair in combinations(sorted(owners),2))
    counts['shared_vectors']=sum(len(group)>1 for group in copies.values())
    counts['shared_pairs']=len(pairs)
    counts['shared_multiple']=sum(n>=2 for n in pairs.values())
    if private:
        with private.open('x') as f: json.dump(review,f)
    return dict(frame=len(versions),**counts)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--local-review',type=Path,help='optional new local file outside the repository')
    args=parser.parse_args()
    if args.local_review and args.local_review.resolve().is_relative_to(IDS.parents[2]):
        parser.error('choose a private path outside the checkout')
    print(json.dumps(scan(args.cache,args.local_review),sort_keys=True,indent=2))
