"""Two-sided comparison of centered sums of squares. Python 3.10+."""
from fractions import Fraction as F
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent

def bounds(s, wide):
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',s) or F(s)<=0:
        raise ValueError("Expected a positive fixed-point value")
    r = F(1,2) if wide else F(1,2*10**len(s.partition('.')[2]))
    return F(s)-r, F(s)+r

def measure(row, wide=False):
    counts, means, sd = row['counts'], row['means'], row['spreads']
    if not (len(counts)==len(means)==len(sd)>=3 and min(counts)>0
            and sum(counts[:-1])==counts[-1]):
        raise ValueError("Nonadditive or incomplete table")
    m = [bounds(x,wide) for x in means]
    s = [bounds(x,wide) for x in sd]
    N = counts[-1]
    lo, hi = m[-1]
    floor = (N-1)*max(0,s[-1][0])**2
    cap = N*s[-1][1]**2
    least = most = 0
    for i,n in enumerate(counts[:-1]):
        a,b = m[i]
        near = max(0, a-hi, lo-b)
        far = max(b-lo, hi-a)
        least += (n-1)*max(0,s[i][0])**2 + n*near**2
        most += n*(s[i][1]**2 + far**2)
    return least, most, floor, cap

def run(baseline, review):
    ids={x['id'] for x in review}
    wide={x['id'] for x in review if x['wide']}
    assert len(ids)==len(review)==511 and len(wide)==89
    assert len(baseline)==len({x['id']for x in baseline})==4257
    assert ids<={x['id'] for x in baseline}
    out={}
    for row in baseline:
        key=row['id']
        if not row['spreads']:
            continue
        a,b,c,d=measure(row)
        u,v,w,z=measure(row,True)
        assert u<=a<=b<=v and w<=c<=d<=z
        side = 'lower' if a>d else 'upper' if b<c else 'overlap'
        out[key]=dict(side=side,old=key in ids,wide=key in wide,stress=u>z or v<w,
                      armsLow=str(a),armsHigh=str(b),totalLow=str(c),totalHigh=str(d))
    return out

def summarize(out):
    relevant=[x for x in out.values() if x['side']!='overlap']
    fresh=[x for x in relevant if not x['old']]
    def counts(xs):
        return dict(lower=sum(x['side']=='lower'for x in xs),
                    upper=sum(x['side']=='upper'for x in xs),
                    stress=sum(x['stress']for x in xs),flags=len(xs))
    def ratio(x):
        a,b,c,d=map(lambda k:F(x[k]),('armsLow','armsHigh','totalLow','totalHigh'))
        return a/d if x['side']=='lower' else c/b
    return dict(eligible=len(out), total=counts(relevant), original=counts([x for x in relevant if x['old']]),
                wide=counts([x for x in relevant if x['wide']]), fresh=counts(fresh),
                combined=511+len(fresh),
                freshRatios={k:list(map(str,sorted(ratio(x)for x in fresh if x['side']==k))) for k in ('lower','upper')})

def certificate(summary):
    gaps=[]
    for line in (HERE.parent/'registry/margins.tsv').read_text().splitlines()[1:]:
        g,r,n=line.split()
        if F(g)>1:
            assert F(r)<=1
            gaps.extend([F(g)]*int(n))
    assert len(gaps)==89
    ratios=summary['freshRatios']
    out=['import Init', '', 'namespace FraudLib.Margins', '',
         '/-- Pairs are numerator and positive denominator of a reduced ratio. -/',
         'def strict (p : Nat × Nat) : Bool := decide (0 < p.2 ∧ p.2 < p.1)', '',
         'theorem check (xs : List (Nat × Nat)) (h : xs.all strict = true) :',
         '    ∀ p ∈ xs, 0 < p.2 ∧ p.2 < p.1 := by',
         '  intro p hp', '  exact of_decide_eq_true (List.all_eq_true.mp h p hp)', '']
    for key,xs in [('meanGaps',gaps),('lowerRatios',ratios['lower']),('upperRatios',ratios['upper'])]:
        vals=[f'({F(x).numerator}, {F(x).denominator})' for x in xs]
        out += [f'def {key} : List (Nat × Nat) :=', '  ['+',\n   '.join(vals)+']','',
                f'theorem {key}_strict : {key}.length = {len(xs)} ∧',
                f'    ∀ p ∈ {key}, 0 < p.2 ∧ p.2 < p.1 := by',
                '  exact ⟨by decide +kernel, check _ (by decide +kernel)⟩','']
    return '\n'.join(out+['end FraudLib.Margins',''])

def verify(s):
    a,b,c=s['total'],s['original'],s['fresh']
    assert s['eligible']==3906 and s['combined']==511+c['flags']
    assert all(a[k]==b[k]+c[k]for k in a)
    assert all(v['lower']+v['upper']==v['flags'] and 0<=v['stress']<=v['flags']
               for v in [a,b,c,s['wide']])
    for k in ('upper','lower'):
        xs=s['freshRatios'][k]
        assert len(xs)==c[k] and all(F(x)>1 for x in xs)
    assert s['wide']['flags']<=89
    assert (HERE/'Margins.lean').read_text()==certificate(s)

if __name__=='__main__':
    src=HERE/'screen.json'
    if len(sys.argv)>1:
        folder=Path(sys.argv[1]).resolve()
        if folder.is_relative_to(HERE.parents[1]):
            raise ValueError("Use a private directory")
        result=run(*[json.loads((folder/name).read_text()) for name in ('Baseline.json','Review.json')])
        s=summarize(result)
        if sys.argv[2:]==['--write']:
            src.write_text(json.dumps(s,indent=2)+'\n')
            (HERE/'Margins.lean').write_text(certificate(s))
        assert s==json.loads(src.read_text())
    s=json.loads(src.read_text())
    verify(s)
    print({k:v for k,v in s.items()if k!='freshRatios'})
