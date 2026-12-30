"""Integer outcome sensitivity for Wang Table 4. Only aggregate arithmetic.
Never interpret the constructed histograms as participant data.
"""
from fractions import Fraction as F
from itertools import product
from math import ceil, floor
from same_outcome import pair, MASK, WASH, h


def possibilities(n, start):
    # Normalize each partition independently by subtracting an integer
    # from every score to bring its reference sum into [0,9).
    cells = [pair(start+i) for i in range(4)]
    centers = [-abs(b) for b,t in cells]
    assert all(t<0 for b,t in cells)
    moments = []
    examined = 0
    for ref in range(n[-1]):
        mu = F(ref,n[-1])
        choices = [range(ceil(k*(mu+b-h)),floor(k*(mu+b+h))+1)
                   for k,b in zip(n[:-1],centers,strict=True)]
        for sums in product(*choices):
            examined += 1
            g = list(sums)+[ref]
            q0 = sum(F(x*x,m) for x,m in zip(g,n,strict=True))
            low,high = [],[]
            for a,k,(_,t) in zip(sums,n[:-1],cells,strict=True):
                coef = F(a,k)-mu
                factor = 856*coef**2/(F(1,k)+F(1,n[-1]))
                low.append(q0+factor/(t-h)**2)
                high.append(q0+factor/(t+h)**2)
            s = sum(g)
            for q in range(ceil(max(low)),floor(min(high))+1):
                if (q-s)%2:
                    continue
                # A translation-invariant fingerprint of the outcome vector.
                moments.append((s%861,861*q-s*s))
    return examined, sorted(moments)


def witness(n,start,hist):
    # Histogram columns are scores 0..4. The two partitions have
    # identical margins for each score, so they can be coupled within score.
    assert len(hist)==5 and all(len(row)==5 for row in hist)
    assert all(type(x) is int and x>=0 for row in hist for x in row)
    assert list(map(sum,hist)) == n
    totals = list(map(sum,zip(*hist)))
    g = [sum(i*c for i,c in enumerate(row)) for row in hist]
    q = sum(i*i*c for i,c in enumerate(totals))
    assert (sum(g),q) == (482,1084)
    residual = (q-sum(F(a*a,k) for a,k in zip(g,n,strict=True)))/856
    assert residual > 0
    for i,k in enumerate(n[:-1]):
        b,t = pair(start+i)
        v = F(g[i],k)-F(g[-1],n[-1])
        assert v < 0 and abs(v+abs(b)) < h
        t2 = v*v/(residual*(F(1,k)+F(1,n[-1])))
        if start+i == 34:
            assert t == F('-3.61')
            assert F('3.61528')**2 < t2 < F('3.61529')**2
            t = F('-3.62')
        assert (t+h)**2 < t2 < (t-h)**2
    return totals


if __name__ == '__main__':
    m,mask = possibilities(MASK,28)
    w,wash = possibilities(WASH,34)
    print('Mask',m,mask,'Wash',w,wash)
    assert (m,w)==(12,14)
    assert mask == [(482,861*1084-482**2)]
    assert wash == [(482,861*1086-482**2),(483,861*1085-483**2),
                    (483,861*1087-483**2),(484,861*1086-484**2)]
    assert set(mask).isdisjoint(wash)
    a = witness(MASK,28,[[408,175,0,47,0],[123,0,1,37,0],[35,0,1,9,0],
                         [11,2,1,2,0],[4,0,1,4,0]])
    b = witness(WASH,34,[[434,145,0,57,0],[135,1,4,37,0],[8,20,0,0,0],
                         [0,11,0,0,0],[4,0,0,5,0]])
    assert a==b
    print('Constructed common histogram after one additional change',a)
