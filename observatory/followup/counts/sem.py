"""Route explicit bounded SE pairs. Requires a replication count and a local metric."""
from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import hashlib, json, re, subprocess, sys
from collections import Counter
from semantics import read, article_rows, ET, text

COUNT=re.compile(r'\b(\d+(?:,\d{3})*) (?:independent )?(?:replications?|replicates?|simulations?)\b',re.I)
METRIC=re.compile(r'(?:Sensitivity|Specificity|TPR|FPR|FDR|Precision|Recall|mFDR)',re.I)
BLIND=re.compile(r'bootstrap|cluster[- ]robust|sandwich|weighted average|standard deviation|confidence interval',re.I)

def protocol(s):
    counts={int(x.replace(',','')) for x in COUNT.findall(s)}
    if len(counts)!=1 or min(counts)<2 or BLIND.search(s):return None
    if not re.search(r'\bstandard errors?\b',s,re.I):return None
    if not re.search(r'\b(?:means?|average[ds]?)\b',s,re.I):return None
    if not re.search(r'parenthes[ie]s|brackets|\(standard error\)',s,re.I):return None
    scale=100 if re.search(r'all entries are multiplied by 100\b',s,re.I) else 1
    if re.search(r'%|percent|scaled',s,re.I) and scale==1:return None
    return [min(counts),scale]

def candidates():
    for r in article_rows():
        if r['stat']!='sem' or r['quantity']!='proportion' or r['conflict']:continue
        cues=[x.split(' · ',1)[1] for x in r['cues'] if x.startswith(('Row · ','Column · '))]
        metrics={s for s in cues if METRIC.fullmatch(s)}
        if len(metrics)!=1:continue
        r['metric']=metrics.pop()
        yield r

def extract():
    digests={x[0]:x[3] for x in read('sample') if x[1]=='ok'}
    inputs={}
    out={}
    for r in candidates():
        pmc,j=r['pmc'],r['index']
        if pmc not in inputs:
            raw=Path('xml',pmc+'.xml').read_bytes()
            assert hashlib.sha256(raw).hexdigest()==digests[pmc]
            inputs[pmc]=ET.fromstring(raw).findall('./body//table-wrap')
        t=inputs[pmc][j]
        evidence=' '.join(text(t.find(q)) for q in ('caption','table-wrap-foot'))
        params=protocol(evidence)
        if not params:continue
        row=t.findall('.//tbody/tr')[r['row']]
        assert re.fullmatch(r'(\d+\.\d+)\s*\((\d+\.\d+)\)',text(row[r['col']])).groups()==(r['mean'],r['spread'])
        out[f'{pmc}-{j}']=[digests[pmc],*params]
    return out

def scale(x,unit):
    return int(x.replace('.','')),10**len(x.split('.')[1])*unit

def ceiling(q):
    # Round the square root upward to five decimals without floating-point comparison.
    x=q*10**10
    t=isqrt(x.numerator//x.denominator)
    if t*t<x:t+=1
    return f'{t//100000}.{t%100000:05d}'

def check(m,r,n,d):
    a,b=scale(m,d)
    u,v=scale(r,d)
    assert n>=2 and 0<=a<=b and u>=0
    # Use the relaxed product H*(1-L) from BoundedSEM.passes.
    h=F(2*a+1,2*b)
    l=F(max(0,2*a-1),2*b)
    small=F(max(0,2*u-1),2*v)
    bound=h*(1-l)
    cap=None if not small else 1+bound//(small*small)
    hit=(n-1)*small*small>bound
    assert hit==(cap is not None and n>cap)
    # Independent maximization of mu*(1-mu) on the rounded interval.
    peak=min(h,max(l,F(1,2)))
    tight=(n-1)*small*small>peak*(1-peak)
    assert not hit or tight
    return hit,ceiling(bound*d*d/(n-1)),cap,tight,(n,a,b,u,v)

def replay(source,lean=None):
    meta={x[0]:x[3] for x in read('sample') if x[1]=='ok'}
    proofs=['import BoundedSEM','open FraudLib.BoundedSEM']
    rows=[]
    for r in candidates():
        p=r['pmc']
        key=f"{p}-{r['index']}"
        if key not in source['tables']:continue
        digest,n,d=source['tables'][key]
        assert digest==meta[p] and not r['route']
        hit,high,cap,tight,args=check(r['mean'],r['spread'],n,d)
        proofs.append('theorem bounded_' + r['id'].replace('-', '_') + ' : passes '+' '.join(map(str,args))+' = '+str(not hit).lower()+' := by decide')
        row={k:r[k] for k in ('pmc','doi','table','row','col','id','mean','spread','metric')}
        where=source['matches'].get(r['id'])
        assert bool(where)==hit==tight,r
        row.update(n=n,scale=d,ceiling=high,excluded=hit,maxN=cap,
                   context=where[1] if where else r['label'],pdfPage=where[0] if where else None)
        rows.append(row)
    assert Counter(x['pmc'] for x in rows)=={
        'PMC8288516':192,'PMC11842445':100,'PMC9080177':27,'PMC7865037':22,'PMC9664829':2}
    assert len(source['tables'])==11 and len(source['matches'])==9
    assert {x['pmc'] for x in rows if x['excluded']}==set(source['pdf'])
    assert {x['id'] for x in rows if x['excluded']}==set(source['matches'])
    if lean:Path(lean).write_text('\n'.join(proofs)+'\n')
    return rows

def verify_pdf(source,rows,folder):
    for p,digest in source['pdf'].items():
        path=Path(folder,p+'.pdf')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
        pages=subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode().split('\f')
        for r in rows:
            if r['pmc']!=p or not r['excluded']:continue
            tokens=' '.join(pages[r['pdfPage']-1].split())
            assert r['mean']+' ('+r['spread']+')' in tokens,r

def controls():
    assert protocol('Mean over 20 simulations (standard error)')==[20,1]
    assert protocol('Mean over 20 simulations (standard error), all entries are multiplied by 100')==[20,100]
    for s in ['Mean (standard error) n=100','Mean (standard deviation) over 100 simulations',
              'Mean (standard error) for 20 replicates and 100 simulations',
              'Mean (standard error) from 100 bootstrap replicates',
              'Mean (standard error) as a percentage over 20 simulations']:
        assert protocol(s) is None
    # SD interpretation of the 100 sensitivity values, with 10 true predictors.
    values=[F(i,10) for i in [10]*80+[9]*17+[8]*3]
    mu=sum(values)/len(values)
    var=sum((x-mu)**2 for x in values)/99
    assert mu==F('0.977') and F('0.0485')**2<var<F('0.0495')**2
    assert check('0.977','0.049',100,1)[:3]==(True,'0.01524',10)
    tpr=[F(i,16) for i in [4]*2+[14]*68+[16]*30]
    assert sum(tpr)/100==F('0.90')
    v=sum((x-F('0.90'))**2 for x in tpr)/99
    assert F('.1095')**2<v<F('.1105')**2
    assert check('7.5','8.0',200,100)[0]
    assert not check('0.977','0.049',10,1)[0]

if __name__=='__main__':
    controls()
    source=json.loads(Path('sem_sources.json').read_text())
    if '--xml' in sys.argv:assert extract()==source['tables']
    rows=replay(source,sys.argv[sys.argv.index('--lean')+1] if '--lean' in sys.argv else None)
    if '--pdf' in sys.argv:verify_pdf(source,rows,sys.argv[sys.argv.index('--pdf')+1])
    if '--build' in sys.argv:Path('../../../docs/sem.json').write_text(json.dumps({'rows':rows},ensure_ascii=False))
    print('Bounded proportion SE checks',len(rows),Counter(r['pmc'] for r in rows if r['excluded']))
