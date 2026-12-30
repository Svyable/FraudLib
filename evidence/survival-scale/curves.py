"""Check Figure 1 risk rows against the independent Figure 3 partition.
Reproduce the published pseudo-event test using reverse cumulative risk sums.
"""
from math import erfc,sqrt
from pathlib import Path
import json
def embedded(path,tag):
    return json.loads(Path('docs/'+path+'.html').read_text().split('id="'+tag+'">')[1].split('</script>')[0])

rows=embedded('survival-scale','evidence')['curves']
for label,pct,all_at,low,high in rows:
    assert len(all_at)==len(low)==len(high)==7
    assert [l+h for l,h in zip(low,high)]==all_at
    assert all(x>=y for seq in (all_at,low,high) for x,y in zip(seq,seq[1:]))
    print(label, (all_at[0]*(pct*2-1)+199)//200-all_at[3])
assert [(a[0]*(2*p-1)+199)//200-a[3] for _,p,a,_,_ in rows]==[75,26,124]

def pseudo(group,omit):
    # Read trial tables in arm order N, I, combination, months 0–21.
    a,b,c=group
    if omit:
        assert b[9]==31
        b=b[:9]+b[10:]+[0]
    product=[(a[0]-x)*(b[0]-y) for x,y in zip(a,b)]
    denom=a[0]*b[0]
    x=y=0
    score=variance=0.0
    for i in reversed(range(1,22)):
        u=c[i-1]-c[i]
        num=315*(product[i]-product[i-1])
        assert 2*(num%denom)!=denom
        w=(2*num+denom)//(2*denom) if u else 0
        x+=u
        y+=w
        t=x+y
        if t>1:
            score+=(u*y-w*x)/t
            variance+=x*y*(u+w)*(t-u-w)/(t*t*(t-1))
    return erfc(abs(score)/sqrt(2*variance))

trial=embedded('survival','numbers')['risk']
tails=[[[14,9,6,2,1,1,1,0],[7,4,3,0,0,0,0,0],[18,11,7,2,1,0,0,0]],[[9,5,4,2,1,1,1,0],[3,1,0,0,0,0,0,0],[13,9,6,2,1,0,0,0]]]
full=[[r+t for r,t in zip(group,extra)] for group,extra in zip(trial,tails)]
for i,omit,expected in [(0,False,.584317187863),(1,True,.372014513778),(1,False,.680937531864)]:
    p=pseudo(full[i],omit)
    assert abs(p-expected)<1e-12
    print('Pseudo-event sensitivity',i,omit,p)

f=embedded('survival-scale','evidence')['colorectal']['figure2']
for k in ['low','high']:
    pooled,ii,iii=f[k]
    assert [x+y for x,y in zip(ii,iii)]==pooled
    assert all(len(row)==6 for row in f[k])
assert [(a[0]*(2*p-1)+199)//200-a[-1] for a,p in zip(
    [f['low'][0],f['high'][0],f['overallSurvivalLow'],f['overallSurvivalHigh']],
    [54,71,78,85])]==[19,54,30,65]
