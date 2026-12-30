"""Separate plot transcription, decimal arithmetic and cross-review checks."""
from decimal import Decimal as D, localcontext
import delirium

# Fig 3, PMC11025279.1. Events, total, events, total in display order.
FIRST = [
    (11,148,24,148),(26,183,43,183),(7,80,14,80),(1,23,0,22),
    (15,77,32,75),(15,60,15,60),(9,95,27,109),(17,309,32,310),
    (15,99,43,98),(5,60,8,60),(41,344,43,331),(1,99,2,97),
    (4,53,6,53),(11,366,24,366),(8,54,12,52),(5,80,9,40),
    (16,120,31,120),(0,30,1,30),(2,48,4,48),(3,30,10,30),
]
# Fig 4, PMC10885557.1. A separate synthesis of regional anaesthesia.
SECOND = [
    (11,148,24,148),(26,183,43,183),(3,21,7,42),(1,41,8,41),
    (11,366,24,366),(3,40,4,40),(2,59,9,59),(7,57,15,57),(4,52,12,52),
]
# Verify these against DOI and PMID pairs, as well as the four cells.
JOIN = [(1,1,28,21,'29528863'),(2,2,29,22,'31714323'),(14,5,31,23,'36534899')]
QUANTILE = D('1.95996398454005423552459443052055152795555007786954839847695')


def mh(rows, correction=True):
    with localcontext() as ctx:
        ctx.prec=60
        numerator=denominator=variance=D(0)
        for events,n,controls,m in rows:
            offset=D('0.5') if correction and not min(events,controls) else D(0)
            a,b=events+offset,controls+offset
            n,m=n+2*offset,m+2*offset
            p=n/(n+m)
            numerator+=a*(1-p)
            denominator+=b*p
            variance+=p*(1-p)*(a+b)-a*b/(n+m)
        ratio=numerator/denominator
        spread=(variance/numerator/denominator).sqrt()*QUANTILE
        return tuple(float(x) for x in (ratio,ratio/spread.exp(),ratio*spread.exp()))


def check_full(report):
    assert FIRST==[tuple(row[k] for k in delirium.KEYS) for row in report['rows']]
    assert [sum(x) for x in zip(*SECOND)]==[68,967,146,988]
    assert tuple(round(x,2) for x in mh(SECOND))==(.48,.37,.63)
    assert set(FIRST)&set(SECOND)=={FIRST[i-1] for i,_,_,_,_ in JOIN}
    assert all(FIRST[i-1]==SECOND[j-1] and report['rows'][i-1]['ref']==ra for i,j,ra,_,_ in JOIN)
    variants={**{(i,):row for i,row in enumerate(report['leave_one_out'],1)},
              ():report['scenarios']['all'],(13,17):report['scenarios']['omit_both'],
              (4,17):report['scenarios']['subgroup']}
    for drop,result in variants.items():
        values=mh([v for i,v in enumerate(FIRST,1) if i not in drop])
        assert all(abs(v-result[k])<1e-12 for v,k in zip(values,('rr','lo','hi')))
    for correction in (False,True):
        hits=[]
        for i in range(len(FIRST)):
            value=mh(FIRST[:i]+FIRST[i+1:],correction)
            if tuple(round(x,2) for x in value)==(.54,.46,.64):
                hits.append(i+1)
        assert hits==[2],hits
    target=sum(n+m for _,n,_,m in FIRST)-4304
    subsets=[]
    def search(start,amount,path):
        if amount==0:
            subsets.append(path)
        else:
            for i in range(start,len(FIRST)):
                cost=FIRST[i][1]+FIRST[i][3]
                if cost<=amount:
                    search(i+1,amount-cost,path+[i+1])
    search(0,target,[])
    return dict(rows=SECOND,estimate=mh(SECOND),shared=JOIN,
                shared_slots=sum(FIRST[i-1][1]+FIRST[i-1][3] for i,*_ in JOIN),
                total_only=subsets)


if __name__=='__main__':
    print(check_full(delirium.build()))
