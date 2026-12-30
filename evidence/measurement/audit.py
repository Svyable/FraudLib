"""CI checks. Optional --cache compares the pinned JATS sources to hand readings."""
import argparse
from fractions import Fraction as F
from itertools import product
from math import erfc,sqrt,ceil
from pathlib import Path
import json
import hashlib
from lxml import etree as ET
from screen import IDS, OUT, cell, grid, scan, extract, classify, Counter
from replica import replay, check
from fetch import parse, get

rows = json.loads((OUT/'examples.json').read_text())
ex = {r['id']:r for r in rows}
paths = json.loads((OUT/'paths.json').read_text())
counts = json.loads((OUT/'counts.json').read_text())
modes = 'PE EE SI FC PR BI UB'.split()

def minimum(row):
    a=cell(row['ave'])[1]
    r=cell(row['cr'])[0]
    return ceil(r*(1-a)/((1-r)*a))

def verify():
    assert hashlib.sha256(IDS.read_bytes()).hexdigest()=='705ed3fd746bd8859dc50f3ce5993e06916f80374c4861e611c560d316708d6c'
    assert counts['frame']==counts['retrieved']==len(IDS.read_text().splitlines())==999
    assert counts['blocks']==831 and counts['no_exclusion']==577 and counts['joint']==46
    assert all(sum(counts[t+'_'+k] for k in ('low','high','overlap'))==counts['blocks'] for t in 'ar')
    for row in rows:
        r=classify(row)
        assert all(r[k]==v for k,v in replay(row).items())
    assert [minimum(ex[m]) for m in modes]==[10,10,10,3,10,10,10]
    assert minimum(ex['EW'])==6 and minimum(ex['ISQ'])==5
    for code in ('ISQ','Plant'):
        c=classify(ex[code])
        assert c['a']==c['r']=='overlap' and c['joint']
    assert classify(ex['EW'])['above']
    # A hypothetical undisplayed sixth item is a countermodel to a stronger claim.
    q=ex['EW']['loads']+['0.10']
    v=list(map(F,q))
    assert round(sum(x*x for x in v)/6,2)==F(43,100)
    assert round(sum(v)**2/(sum(v)**2+6-sum(x*x for x in v)),2)==F(80,100)
    for code in ('F1','F2','F3'):
        row=ex[code]
        assert classify(row)['below']==(code!='F2')
        # Free residual mass per construct, outside the standardized model.
        xs=list(map(F,row['loads']))
        noise=sum(x*x for x in xs)*(1/F(row['ave'])-1)
        assert round(sum(xs)**2/(sum(xs)**2+noise),2)==F(row['cr'])
    assert max(cell(x)[1] for x in ex['F1']['loads'])**2<F(1,2)
    assert F(str(classify(ex['F1'])['ave'][1])) < cell('0.66')[0]**2
    for code,a,d in paths['diagonals']:
        lo,hi=cell(d)
        assert hi*hi<cell(a)[0] or lo*lo>cell(a)[1]
        x,y=cell(ex[code]['ave'])
        assert lo*lo<=y and hi*hi>=x
    beta=paths['beta']
    assert list(beta)==['PE','EE','SI','PR'] and paths['h5']=='3.070'
    # Signed matrix multiplication, independent of the sign-flipped Lean polynomial.
    def endpoint(x,j):
        v=F(x)
        return v+F(j,2000)*(1 if v>0 else -1)
    def variance(j):
        b={k:endpoint(v,j) for k,v in beta.items()}
        def R(u,v):
            if u==v: return 1
            matrix=paths['correlations']
            return endpoint(matrix.get(u,{}).get(v) or matrix[v][u],j)
        return sum(b[u]*R(u,v)*b[v] for u in b for v in b)
    assert variance(0)==F('1.099591928') and variance(-1)==F(8768050528,2000**3)>1
    assert all(.001<erfc(z/sqrt(2))<.00625 for z in (3.0695,3.0705))
    print('Verified all examples, thresholds, alternative residuals, diagonals and path variance.')

def parser_test():
    def case(label='CR',size=2,second='0.8',header='FL'):
        xml=f"""<table><thead><tr><th rowspan="2">Item</th><th colspan="3">Summary</th></tr>
        <tr><th>{header}</th><th>{label}</th><th>AVE</th></tr></thead><tbody>
        <tr><td>a</td><td>0.8</td><td rowspan="{size}">0.78</td><td rowspan="{size}">0.64</td></tr>
        <tr><td>b</td><td>{second}</td></tr></tbody></table>"""
        return list(extract(ET.fromstring(xml),Counter()))
    assert len(case())==len(case(label='Composite reliability (rho_c)'))==1
    assert not case('rho_A') and not case('Alpha') and not case('Critical ratio')
    assert not case(header='CR') and not case(size=3) and not case(second='-0.8')
    assert not case(second='') and not case(second='0.82*')
    for x in ('0.543','0.54','0.50','0.70'):
        assert cell(x)[0]<F(x)<cell(x)[1]

def calibration():
    # Synthetic exact host values, 2–9 items. Both directions and two scales.
    # Derive true values independently in exact thousandths.
    report=Counter()
    def printed(q):
        n=round(100*q)
        return f'{n//100}.{n%100:02d}'
    for n,j in product(range(2,10),range(100)):
        z=[350+((i*91+j*53+n*43)%500) for i in range(n)]
        Q=sum(a*a for a in z)
        S=sum(z)
        a=F(Q,1000000*n)
        c=F(S*S,S*S+1000000*n-Q)
        base=dict(loads=[printed(F(x,1000)) for x in z],ave=printed(a),cr=printed(c))
        def flag(row):
            k=classify(row)
            return k['joint'] or k['a']!='overlap' or k['r']!='overlap'
        report['clean']+=1
        report['clean_flags']+=int(flag(base))
        for delta in (-5,-1,1,5):
            modified={**base,'ave':printed(F(base['ave'])+F(delta,100))}
            report[str(delta)]+=int(flag(modified))
    assert dict(report)==dict(clean=800,clean_flags=0,**{'-5':800,'-1':343,'1':342,'5':800})
    return dict(report)

def evidence(cache):
    """Verify pinned sources against the index or a targeted supplementary file."""
    assert scan(cache)==counts
    def table(pid,n):
        root=parse((cache/(pid+'.xml')).read_bytes(),pid)
        return [[c[0].strip().replace('−','-') for c in row]
                for row in grid(root.xpath('//table-wrap')[n-1].find('table'))]
    for code in modes+['ISQ']:
        n=6 if code=='ISQ' else 4
        t=table('PMC11869421' if n==6 else 'PMC12135879',n)
        rr=[r for r in t if r[1].startswith(code) and r[1][len(code):].isdigit()]
        assert [r[3 if n==6 else 2] for r in rr]==ex[code]['loads']
        assert rr[0][-2:]==[ex[code]['cr'],ex[code]['ave']]
    t=table(paths['study'],5)
    bykey={r[0]:r for r in t[1:]}
    for c,a,d in paths['diagonals']:
        assert bykey[c][1]==a and bykey[c][t[0].index(c)]==d
    for key,col in paths['correlations'].items():
        for c,v in col.items():
            assert bykey[key][t[0].index(c)]==v
    t=table(paths['study'],6)
    assert t[5][4]==paths['h5']
    assert {r[1].split()[0]:r[2] for r in t if r[1].endswith('→ BI')}==paths['beta']
    pid='PMC7908233'
    get(cache,pid,'c6384e7c55b2f400ac76f441cc4c3576b585a53dc35a89e49abd546660b79d7f')
    t=table(pid,2)
    assert t[0][3:]==['FL','CR','p','CR','AVE']
    for code,i in [('F1',2),('F2',13),('F3',18)]:
        assert [r[3] for r in t[i:i+len(ex[code]['loads'])]]==ex[code]['loads']
        assert t[i][-2:]==[ex[code]['cr'],ex[code]['ave']]
    print('Rebuilt aggregate and reviewed PMC rows from versioned files.')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path)
    args=parser.parse_args()
    verify()
    parser_test()
    print(calibration())
    check()
    if args.cache: evidence(args.cache)
