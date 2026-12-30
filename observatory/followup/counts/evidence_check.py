"""Check the corpus, external controls and all Lean policy states without networking."""
import sys, itertools
from pathlib import Path
from fractions import Fraction as F
from semantics import time_controls, classify, hints, article_rows, controls, below, tables, ET, text, read, hashlib, json
import re

def xml_check():
    paper='PMC12145707'
    root=ET.parse('xml/'+paper+'.xml')
    digest=next(x[3] for x in read('sample') if x[0]==paper)
    assert hashlib.sha256(Path('xml/'+paper+'.xml').read_bytes()).hexdigest()==digest
    for r in json.load(open('rate_rows.json')):
        tr=root.findall('./body//table-wrap')[r['table']-1].findall('.//tbody/tr')[r['row']]
        vals=list(map(text,tr))
        assert vals[:3]==[r['method'],r['tdr'],r['fdr']]
        assert [int(v.replace('.','')) for v in re.findall(r'\d+\.\d+', ' '.join(vals[3:]))]==[r[k] for k in 'asbv']

def check(routefile=None):
    rows=list(article_rows())
    assert len(rows)==23076
    assert sum(r['route'] for r in rows)==42
    assert sum(r['route'] and r['below'] for r in rows)==10
    def lookup(p,j,i,k):
        return next(r for r in rows if (r['pmc'],r['index'],r['row'],r['col'])==('PMC'+str(p),j,i,k))
    # Held examples are as important as positive controls.
    cases=[
      (11951945,0,0,3,'continuous','sd',False),
      (7399191,0,0,3,'count','sd',False),
      (12145707,3,0,3,'count','sd',True),
      (7456085,2,2,4,'count','sd',True),
      (7456085,2,12,4,'count','sd',False),
      (7456085,2,2,2,'proportion','sd',False),
      (9664829,2,0,1,'proportion','sem',False),
      (8742466,1,0,3,'proportion','sd',False),
      (8742466,2,0,8,'continuous','sd',False)]
    for p,j,i,k,q,s,e in cases:
        r=lookup(p,j,i,k)
        assert (r['quantity'],r['stat'],r['route'])==(q,s,e),r
    assert not any(r['route'] for r in rows if r['pmc']=='PMC7399191')
    assert all(r['route'] for r in controls())
    assert sum(x['below'] for x in controls())==1
    assert classify(hints('Number of factors (SD)'),{},hints('Mean'),hints('SEM'),[],'explicit')['conflict']
    assert not classify(hints('Mean count (SD)'),{},{},{},['compound'],'explicit')['route']
    assert not classify(hints('Mean count (SD)'),{},{},{},['layout'],'explicit')['route']
    assert classify(hints('SE'),{},{},{},[])['stat']=='other'
    assert classify(hints('Mean count'),{},{},{},[])['stat']=='unknown'
    # Synthetic time windows preserve SD while removing the unit-count premise.
    avgs=[F(v,5) for v in (195,196,196,196,196,196,197,197,198,203)]
    mu=sum(avgs)/10
    assert mu==F('39.4') and F('.445')**2<=sum((x-mu)**2 for x in avgs)/9<=F('.455')**2
    assert all(x['quantity']=='timeAverage' and not x['route'] for x in time_controls())
    assert list(time_controls())[1]['below']
    if routefile:
        lines=[x.split()[1:] for x in Path(routefile).read_text().splitlines() if x.startswith('ROUTE ')]
        expected={(q,s,v,c):q=='count' and s=='sd' and v and not c
          for q,s,v,c in itertools.product(['count','timeAverage','continuous','unknown','proportion'],
                                         ['sd','sem','other','unknown'],[True,False],[True,False])}
        actual={(q,s,v=='true',c=='true'):o=='true' for q,s,v,c,o in lines}
        assert len(lines)==80 and expected==actual
        for r in rows+list(controls())+list(time_controls()):
            assert actual[r['quantity'],r['stat'],r['unitVerified'],r['conflict']]==r['route']
        tests=['import Semantics','open FraudLib.Semantics']
        def scaled(x):
            return x.replace('.','').lstrip('0') or '0', 10**len(x.split('.')[1])
        for item in rows+list(controls()):
            if item['route']:
                m,b=scaled(item['mean'])
                r,c=scaled(item['spread'])
                tests.append(f"theorem eligible_{item['id'].replace('-','_')} : flag ⟨.count, .sd, true, false⟩ {m} {b} {r} {c} = {str(item['below']).lower()} := by decide")
        assert len(tests)==80
        Path(routefile).with_name('Eligible.lean').write_text('\n'.join(tests)+'\n')
    print('Measurement control checks passed.')
if __name__=='__main__':check(*sys.argv[1:])
