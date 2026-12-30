"""Two tests in the same trial. Exploratory union, never an individual record."""
from decimal import localcontext
from itertools import product
import pool
import replica


def possible(n,a,b):
    """Enumerate tables by the count positive on both, independently of the union bounds."""
    tables = {}
    for both in range(min(a,b)+1):
        left,right = a-both,b-both
        neither = n-left-right-both
        if neither>=0:
            tables[n-neither] = [both,left,right,neither]
    assert set(tables)==set(range(max(a,b),min(n,a+b)+1))
    return tables


def build():
    rows = pool.read()
    r,s = [row for row in rows if row['ref']==17]
    assert (pool.cells(r),pool.cells(s))==((2,25,10,25),(6,25,5,25))
    arm = possible(25,2,6)
    control = possible(25,10,5)
    out = []
    for x,y in product(sorted(arm),sorted(control)):
        point = dict(arm=x,control=y,arm_cells=arm[x],control_cells=control[y])
        for key,omit in [('with16',()),('without16',(5,))]:
            joint = dict(arm_events=x,arm_n=25,control_events=y,control_n=25)
            values = pool.pool([row for row in rows if row['ref']!=17 and row['row'] not in omit]+[joint])
            table = {i:cells for i,cells in replica.F9.items() if i not in (2,3)}
            table[2] = (25-arm[x][-1],25,25-control[y][-1],25)
            point[key] = {}
            for model in ('random','fixed'):
                with localcontext() as ctx:
                    ctx.prec = 60
                    second = replica.estimate(table,omit,model=='random')
                value = values[model]
                assert all(abs(value[k]-second[k])<1e-12 for k in ('rr','lo','hi','p'))
                assert value['rr']<1
                assert (value['hi']>1)==(model=='random' and key=='without16')
                point[key][model] = value
        out.append(point)
    assert len(out)==18
    return out


if __name__=='__main__':
    for n in range(10):
        for a,b in product(range(n+1),repeat=2):
            possible(n,a,b)
    print('Joint count bounds checked on 385 small margin pairs.')
    points = build()
    for model,key in product(('random','fixed'),('with16','without16')):
        endpoints = [p[key][model]['hi'] for p in points]
        print(model,key,min(endpoints),max(endpoints))
