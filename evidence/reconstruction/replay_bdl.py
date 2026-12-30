"""Reproduce the CVPR 2019 Table 2 numerical comparison. Standard library, Python 3.10+.
Optional --fetch checks the arXiv mirror using Poppler and downloads the authors' code as data only.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen

data = json.loads(Path(__file__).with_name("bdl.json").read_text())
rows, names = data['rows'], data['labels']
assert len(rows) == len(names) == 7 and len(data['classes']) == 19
assert all(len(r) == 20 and all(isinstance(x, int) and 0 <= x <= 1000 for x in r) for r in rows)


def get(key):
    raw = urlopen(data[key], timeout=60).read()
    assert hashlib.sha256(raw).hexdigest() == data[key+'_sha256']
    return raw


if '--fetch' in sys.argv:
    pdf = get('source')
    pages = subprocess.check_output(['pdftotext', '-layout', '-', '-'], input=pdf).decode().split('\f')
    page = pages[data['page']-1]
    assert 'Table 2:' in page and 'GTA5' in page and 'Cityscapes' in page
    cells = [[int(t.replace('.', '')) for t in re.findall(r'\d+\.\d', s)] for s in page.splitlines()]
    assert [c for c in cells if len(c)==20] == rows
    assert re.search(r'M1 .*?79%\s+46\.8', pages[5])
    assert re.search(r'M2 .*?81%\s+47\.2', pages[5])
    assert b'np.nanmean(mIoUs)' in get('code')


def interval(row, columns=range(19)):
    center = F(sum(row[i] for i in columns), 10*len(columns))
    return center-F(1,20), center+F(1,20)


def compatible(row, columns=range(19)):
    lo,hi = interval(row,columns)
    return lo <= F(2*row[-1]+1,20) and hi >= F(2*row[-1]-1,20)


for name, row in zip(names,rows,strict=True):
    # Independent cross-multiplied form. Residual in tenths, both ties included.
    assert compatible(row) == (abs(sum(row[:-1])-19*row[-1]) <= 19)
    print(name, 'printed', row[-1]/10, 'class-derived interval', interval(row), 'overlap', compatible(row))
assert [i for i,row in enumerate(rows) if not compatible(row)] == [2,3]
a,b = rows[2:4]
assert (sum(a[:-1]),sum(b[:-1])) == (8920,8937)
lo1,hi1 = interval(a)
lo2,hi2 = interval(b)
assert (lo2-hi1,hi2-lo1) == (F(-1,95),F(18,95))
assert hi2-lo1 < F(3,10)  # Minimum change implied by the mIoU column.

# A shift strictly within the rounding cells can reverse the sign.
assert F(sum(a[:-1]),190)+F(49,1000) > F(sum(b[:-1]),190)-F(49,1000)
for omitted in [{9,14,16}, {3,4,5,9,14,16}]:
    idx = sorted(set(range(19))-omitted)
    assert not compatible(a,idx) and not compatible(b,idx)

# Sensitivity test only. Swapping a single class between the two rows can
# reproduce the printed aggregates at the displayed class centers.
swaps = []
for i,label in enumerate(data['classes']):
    x,y = a.copy(),b.copy()
    x[i],y[i] = y[i],x[i]
    if all(abs(sum(z[:-1])-19*z[-1])*2 < 19 for z in [x,y]):
        swaps.append(label)
assert swaps == ['wall','fence','traffic-sign']
print('Difference support',lo2-hi1,hi2-lo1,'vs [3/10,1/2]. Feasible hypothetical swaps:',swaps)
