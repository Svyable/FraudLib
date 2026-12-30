"""Verify the overlap formula on subsets of every small pair of sets."""
from collections import defaultdict


def overlap(a,b,k,x,y):
    if not all(type(v) is int and v>=0 for v in (a,b,k,x,y)) or k>min(a,b) or x>a or y>b:
        raise ValueError("Impossible report counts")
    low, high = max(0, x+y-(a+b-k)),min(k,x,y)
    return dict(shared=[low,high],distinct=[x+y-high,x+y-low])


def exhaustive(limit=6):
    pairs = margins = 0
    for a in range(limit+1):
        for b in range(limit+1):
            for k in range(min(a,b)+1):
                # First k positions shared. Place B's remaining positions after A.
                shared = (1<<k)-1
                options = defaultdict(set)
                for u in range(1<<a):
                    for v in range(1<<b):
                        w = (v & shared) | ((v >> k) << a)
                        pairs += 1
                        options[u.bit_count(),v.bit_count()].add(((u&w).bit_count(),(u|w).bit_count()))
                for (x,y),observed in options.items():
                    limits = overlap(a,b,k,x,y)
                    lo,hi = limits['shared']
                    assert observed=={(z,x+y-z) for z in range(lo,hi+1)}
                    assert sorted(n for _,n in observed)==list(range(limits['distinct'][0],limits['distinct'][1]+1))
                    margins+=1
    for bad in [(3,2,3,2,1),(1,1,0,2,0),(0,0,0,0,-1),(1,2,0.5,1,1)]:
        try:
            overlap(*bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert overlap(10,12,6,9,10)==dict(shared=[3,6],distinct=[13,16])
    return margins,pairs


if __name__=='__main__':
    print('Margins and selection pairs:',exhaustive())
