"""Test the pooled formula and verify constructed data for a different estimator."""
import json, sys
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
from semantics import read

def rate_checks():
    reports=json.loads(Path('rate_rows.json').read_text())
    cells=dict(dict(read('cells'))['PMC12145707'])
    assert len({(r['table'],r['row']) for r in reports})==len(reports)==16
    for r in reports:
        a,b,s,v=[r[k] for k in 'absv']
        j=r['table']-1
        assert [[m,d] for i,k,m,d in cells[j] if i==r['row']]==[
            [f'{a/100:.2f}',f'{s/100:.2f}'],[f'{b/100:.2f}',f'{v/100:.2f}']]
        f=F(r['fdr'])
        r['lo']=1-F(2*a+1,2*b-1)
        r['hi']=1-F(2*a-1,2*b+1)
        r['overlap']=r['lo']<=f+F(1,20000) and r['hi']>=f-F(1,20000)
        # Test the distinct average-of-ratios interpretation with synthetic data.
        w=r['witness']
        assert all(0<=i<=10 and i<=t<=i+15 and t>0 and n>0 for i,t,n in w)
        assert sum(n for i,t,n in w)==1000
        for k,mean,sd in [(0,a,s),(1,b,v)]:
            mu=F(sum(z[k]*z[2] for z in w),1000)
            var=sum((z[k]-mu)**2*z[2] for z in w)/999
            assert abs(mu-F(mean,100))<F(1,200)
            assert F(2*sd-1,200)**2<var<F(2*sd+1,200)**2
        unweighted=sum(F(t-i,t)*n for i,t,n in w)/1000
        assert abs(unweighted-f)<F(1,20000)
        r['tdrFit']=F(sum(i*n for i,t,n in w),10000)==F(r['tdr'])
    assert Counter(x['table'] for x in reports if not x['overlap'])=={4:3,5:1,9:4,10:4}
    assert [(r['table'],r['row']) for r in reports if not r['tdrFit']]==[(10,1)]
    return reports

if __name__=='__main__':
    records=rate_checks()
    print('16 average-of-ratios witnesses verified. TDR also matches',sum(r['tdrFit'] for r in records))
    if len(sys.argv)>1:
        checks=['import Proportion','open FraudLib.Proportion']
        for r in records:
            rate=int(F(r['fdr'])*10000)
            checks.append(f"theorem pooled_{r['table']}_{r['row']} : overlap {r['a']} {r['b']} {rate} = {str(r['overlap']).lower()} := by decide")
        Path(sys.argv[1]).write_text('\n'.join(checks)+'\n')
