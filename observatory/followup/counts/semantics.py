"""Evidence-scoped types for JATS pairs with abstention."""
import base64, gzip, hashlib, json, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from collect import read

PAIR=re.compile(r'(?<![\d.])(\d{1,4}\.\d{1,4})\s*(?:±|\+/-|\()\s*(\d{1,4}\.\d{1,4})(?![\d.])')
RULES={
 'count':r'\b(?:counts?|model size|numbers? of (?:bound molecules|(?:true |total )?(?:valid )?(?:IVs|positives|negatives)|features selected|selected (?:features|variables)|variables selected|factors|clusters|events|administered items|noise features)|(?:true|total) valid IVs|non.zero variables)\b',
 'proportion':r'\b(?:percentages?|proportions?|fractions?|prevalence|precision|recall|specificity|sensitivity|positive predictive value|negative predictive value|m?FDR|TDR|T[PN]R|F[PN]R|PPV|NPV|false discovery rate|true discovery rate|coverage probability|rejection rate|empirical power)\b',
 'timeAverage':r'\b(?:time[- ]averag(?:e[ds]?|ing)|averag(?:ed|ing|e) (?:over|across) (?:time|snapshots|the (?:last|final) \d+ (?:s|seconds|days|minutes))|temporal average)\b',
 'continuous':r'\b(?:RMSE|MCC|s?MSE|MAE|AUC|AUROC|F1[- ]?scores?|reconstruction error|prediction error|bias|slope parameter|within.item thresholds?|normalized separation index|odds ratio|hazard ratio|correlation coefficient|log.likelihood)\b',
 'sd':r'\b(?:s\.?\s?d\.?s?|standard deviations?|std\.? dev\.?)\b',
 'sem':r'\b(?:s\.?e\.?m\.?s?|standard errors? of (?:the )?means?)\b',
 'se':r'\b(?:s\.?e\.?s?|standard errors?)\b',
 'other':r'\b(?:confidence intervals?|credible intervals?|CIs?|IQR|interquartile range|median|percentiles?|random effects are in parentheses)\b',
 'mean':r'\b(?:means?|averages?|averaged)\b',
 'scaled':r'\b(?:scaled|standardized|normalised|normalized|per cent|per 100|log.transformed|millions?)\b|%',
}
RX={k:re.compile(v,re.I) for k,v in RULES.items()}
def text(node):
    return '' if node is None else ' '.join(''.join(node.itertext()).split())
def hints(s):
    return {k:m.group(0) for k,r in RX.items() if (m:=r.search(s))}
def layout(rows):
    """Expand row and column spans, rejecting malformed layouts."""
    taken={}; cols={}; valid=True
    for i,row in enumerate(rows):
        c=0
        for j,cell in enumerate(row):
            while (i,c) in taken:c+=1
            try:
                w=int(cell.get('colspan','1'));h=int(cell.get('rowspan','1'))
                if not (1<=w<=128 and 1<=h<=len(rows)-i):raise ValueError()
            except ValueError:
                valid=False;w=h=1
            cols[i,j]=range(c,c+w)
            for a in range(i,i+h):
                for b in cols[i,j]:
                    if (a,b) in taken:valid=False
                    taken[a,b]=(i,j)
            c+=w
    return cols,taken,valid

def tables(root,rr):
    ts=root.findall('./body//table-wrap')
    for j,source in rr:
        t=ts[j]
        head=t.findall('.//thead/tr'); body=t.findall('.//tbody/tr')
        _,heads,hgood=layout(head)
        pos,owner,good=layout(body)
        good=good and hgood and len(t.findall('.//table'))==1 and len(t.findall('.//tbody'))==1
        cap=text(t.find('caption')); foot=text(t.find('table-wrap-foot'))
        tab=text(t.find('label'))[:35] or 'Body table '+str(j+1)
        entries=[]
        for i,tr in enumerate(body):
            for k,cell in enumerate(tr):
                s=text(cell)
                for match in PAIR.finditer(s):
                    a,b=match.groups()
                    col=pos[i,k].start
                    hdr=[text(head[u][v]) for u,v in dict.fromkeys(heads[y,col] for y in range(len(head)) if (y,col) in heads)]
                    stub=[]
                    for x in range(min(col,3)):
                        if (i,x) in owner:
                            u,v=owner[i,x];z=text(body[u][v])
                            if PAIR.search(z):break
                            if z and z not in stub and not re.match(r'^[-+−]?\d',z):stub.append(z)
                    label=next((z for z in reversed(hdr) if 1<len(z)<61 and '\\' not in z),'')
                    flags=[]
                    if not good or len(pos[i,k])!=1 or (head and not hdr):flags.append('layout')
                    if len(PAIR.findall(s))!=1 or re.search(r'[-−+]\s*$',s[:match.start()]) or re.search(r'^[,;–−-]',s[match.end():].strip()): flags.append('compound')
                    if '%' in s:flags.append('percent')
                    if re.search(r'\s*\(\s*$',s[:match.start()]):flags.append('wrapped')
                    entries.append([i,k,a,b,hints(' '.join(hdr)),hints(' '.join(stub)),label,flags])
        if [e[:4] for e in entries]!=source:raise ValueError('source coordinates or cells changed')
        yield [j,tab,hints(cap),hints(foot),[e[4:] for e in entries]]

def extract():
    hashes={x[0]:x[3] for x in read('sample') if x[1]=='ok'}
    out={}
    for p,rr in read('cells'):
        raw=Path('xml',p+'.xml').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=hashes[p]:raise ValueError(p)
        out[p]=list(tables(ET.fromstring(raw),rr))
    return out

def packed(data):
    return base64.b64encode(gzip.compress(json.dumps(data,separators=(',',':'),sort_keys=True).encode(),mtime=0))

def classify(head,row,cap,foot,flags,unit=None):
    levels=[head,row,cap,foot]
    cues=[where+' · '+v for where,d in zip(('Column','Row','Caption','Note'),levels)
          for v in dict.fromkeys(d[k] for k in sorted(d))]
    issues=set(flags)&{'layout','compound'}
    def choices(d):
        return set(d)&{'count','proportion','continuous','timeAverage'}
    q=choices(head)|choices(row)
    if not q:q=choices(cap)
    if 'timeAverage' in choices(cap)|q:q={'timeAverage'}
    if 'percent' in flags:q={'proportion'}
    if len(q)>1:issues.add('mixed units')
    quantity=next(iter(q)) if len(q)==1 else 'unknown'
    stats=set().union(*levels)&{'sd','se','sem','other'}
    if 'sem' in stats:stats.discard('se')
    if 'se' in stats:
        stats.remove('se')
        stats.add('sem' if any('mean' in d and 'se' in d for d in levels) else 'other')
    if len(stats)>1:issues.add('multiple spread definitions')
    stat=next(iter(stats)) if len(stats)==1 else 'unknown'
    if 'compound' in flags:stat='other'
    if 'wrapped' in flags and 'count' in cap and 'continuous' in cap:
        quantity='unknown';issues.add('nested metrics')
    if quantity=='count' and any('scaled' in d for d in levels):issues.add('scale needs review')
    if unit:cues.append(unit)
    verified=bool(unit and quantity=='count' and any('mean' in d for d in levels))
    reasons=sorted(issues)
    if quantity!='count':reasons.append('No single raw count identified')
    elif not verified:reasons.append('Integer observation per replicate unverified')
    if stat!='sd':reasons.append('SD not established')
    return dict(quantity=quantity,stat=stat,unitVerified=verified,conflict=bool(issues),
                reasons=reasons,cues=cues,route=verified and stat=='sd' and not issues)

def below(m,r):
    a=int(m.replace('.',''));b=10**len(m.split('.')[1])
    u=int(r.replace('.',''));c=10**len(r.split('.')[1])
    h=abs(2*(a%b)-b)+1
    return c*c*h*h+b*b*(2*u+1)**2 < b*b*c*c

# Scope the reviewed unit to one version, table and display field. Pointers
# use zero-based positions in the JATS body, consistent with cells.b64.
REVIEWS={
 'PMC12145707':('3895604f9663d81d56491de7c054d8ed3ac3b39dcec901d27a0249ec4efd3145',
   [(53,'number of true and total estimated valid IVs'),(53,'1,000 simulations'),
    (53,'false selection rate is given by NF/(NF+NT)'),(69,'total valid IVs for both directions in Tables 9 and 10')]),
 'PMC7456085':('17721ebcf751f5a57b7fea3df3fb9ffc873a949e6579d5c1d61c70de0b3b284c',
   [(57,'model size (# of genes discovered)')]),
 'PMC7399191':('befb1a07c50ffe05cabbb0c479a3d928960f4c14bf18b89ee92b009240d5345a',
   [(16,'last 75 s of the run')])
}

def verify_sources():
    assert extract()==read('fields')
    for pmc,(digest,anchors) in REVIEWS.items():
        raw=Path('xml',pmc+'.xml').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        paragraphs=ET.fromstring(raw).findall('./body//p')
        for index,phrase in anchors:
            assert phrase in text(paragraphs[index]),(pmc,index)
    raw=Path('xml/PMC4365049.xml').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='dcc2c05a1142ecf0dc9736b35082ef3ad3cf097fee4c16781e6353c8360becbd'
    t=ET.fromstring(raw).findall('./body//table-wrap')[1]
    assert 'timeAverage' in hints(text(t.find('caption')))
    assert 'sd' in hints(text(t.find('table-wrap-foot')))
    assert [PAIR.fullmatch(text(tr[1]).removesuffix(")")).groups() for tr in t.findall('.//tbody/tr')]==[
        (r['mean'],r['spread']) for r in time_controls()]

def article_rows():
    contexts=read('fields')
    meta={x[0]:x[2] for x in read('sample') if x[1]=='ok'}
    for pmc,_,_,digest,*_ in (x for x in read('sample') if x[1]=='ok'):
        if pmc in REVIEWS and digest!=REVIEWS[pmc][0]:raise ValueError('unit review expired for '+pmc)
    for pmc,rr in read('cells'):
        for (j,pairs),(index,tab,cap,foot,entries) in zip(rr,contexts[pmc],strict=True):
            assert index==j
            for ix,((i,k,m,r),(head,stub,label,flags)) in enumerate(zip(pairs,entries,strict=True)):
                unit=None
                if pmc=='PMC12145707' and j in (3,4,8,9) and k in (3,4) and 'valid IVs' in label:
                    unit='JATS body ¶53 and ¶69 (zero-based) · true or total instruments selected per simulation'
                if pmc=='PMC7456085' and j==2 and k==4 and label=='Model size' and 1<=i<=10:
                    unit='JATS body ¶57 (zero-based) and public exports · genes selected per method row, assuming pooling in Table 3A'
                e=classify(head,stub,cap,foot,flags,unit)
                if pmc=='PMC7399191':e['cues'].append('JATS body ¶16 (zero-based) · fixed times and a steady-state window both described')
                yield dict(pmc=pmc,doi=meta[pmc],table=tab,index=j,row=i,col=k,mean=m,spread=r,
                    below=below(m,r),label=label or 'Column '+str(k+1),
                    source='https://pmc.ncbi.nlm.nih.gov/articles/'+pmc+'/',id=f'{pmc}-{j}-{ix}',**e)

def controls():
    data=json.loads(Path('publisher.json').read_text())
    for i,values in enumerate(data['rows']):
        for k,label in enumerate(('Shared','Group 1','Group 2')):
            m,r=values[2*k:2*k+2]
            e=classify({}, {},hints('Number of factors, mean (SD)'),{},[],
                       'Methods §2.4 and §3 · joint mode per replicate, 100 replicates')
            yield dict(pmc='',doi='10.1007/s10260-026-00861-0',table='Table 1',index=0,row=i,col=k,
                  mean=m,spread=r,below=below(m,r),label=label+' factors',
                  source=data['source'],id=f'BMGFFM-{i}-{k}',**e)

def build():
    rows=list(article_rows())
    assert len(rows)==23076 and sum(x['below'] for x in rows)==11843
    for key in ('stat','quantity','conflict','route'):
        print(key,Counter(x[key] for x in rows))
    print('Routed by article',Counter(x['pmc'] for x in rows if x['route']))
    print('Below floor after routing',Counter(x['pmc'] for x in rows if x['route'] and x['below']))
    priority=['','PMC7399191','PMC12145707','PMC7456085','PMC9664829','PMC11951945']
    rows.extend(controls())
    rows.extend(time_controls())
    rows.sort(key=lambda x:(priority.index(x['pmc']) if x['pmc'] in priority else len(priority),not x['below']))
    assert len(set(x['id'] for x in rows))==len(rows)
    Path('../../../docs/semantics.json').write_text(json.dumps({'rows':rows},separators=(',',':'),ensure_ascii=False))
    return rows

def time_controls():
    # Separately sampled DOI 10.1371/journal.pone.0120635, Table 2, note a.
    for i,(m,r) in enumerate([('0.8','0.4'),('0.4','0.3'),('3.5','1.2'),('2.7','0.8')]):
        e=classify(hints('Count'),{},hints('Time-averaged count'),hints('Standard deviation'),[])
        e['cues'].append('Table 2 footnote · averages every 1 ns')
        yield dict(pmc='PMC4365049',doi='10.1371/journal.pone.0120635',table='Table 2',index=1,row=i,col=1,mean=m,
             spread=r,below=below(m,r),label='Time window control',id=f'window-{i}',
             source='https://doi.org/10.1371/journal.pone.0120635.t002',**e)

if __name__=='__main__':
    if '--verify-xml' in sys.argv:verify_sources()
    build()

