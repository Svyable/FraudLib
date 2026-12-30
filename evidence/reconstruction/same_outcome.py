"""Survey 2. Cross two partitions of the SAME outcome. Pure rational checks.
--fetch also reads Table A.3 directly from the pinned DOCX in the PMC archive.
"""
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from itertools import combinations, product
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

URL = 'https://pmc-oa-opendata.s3.amazonaws.com/PMC7153528.1/mmc1.docx'
digest = '7c46bf47a679fba83c9cabb785eb350a891aa009c0a30d3f0e589226deaa5be5'
WASH = [636,177,28,11,9]
MASK = [630,161,45,16,9]
data = json.loads(Path(__file__).with_name('wang.json').read_text())
rows = {i:s.split() for t,i,s in data['follow'] if t == 4}
h = F('.005')


def supplement(raw):
    assert sha256(raw).hexdigest() == digest
    doc = ET.fromstring(ZipFile(BytesIO(raw)).read('word/document.xml'))
    for node in doc.iter():
        node.tag = node.tag.split('}')[-1]
    def txt(c):
        return ''.join(z.text or '' for z in c.iter('t')).strip()
    table = list(doc.iter('tbl'))[2]
    grid = [[txt(c) for c in r.findall('tc')] for r in table.findall('tr')]
    assert '1210' in grid[0][1] and '861' in grid[0][2]
    for start, label, second in [(27,'contaminated objects',WASH),(34,'face mask',MASK)]:
        assert label in grid[start-1][0]
        block = grid[start:start+5]
        assert [r[0] for r in block] == ['Always','Most of the time','Sometime','Occasionally','Never']
        assert [int(re.match(r'\d+',r[2])[0]) for r in block] == second
    for start, name in [(21,'fit'),(27,'sign')]:
        assert [int(re.match(r'\d+',r[1])[0]) for r in grid[start:start+5]] == data['table5'][name]['n']


def pair(i):
    return [F(x.rstrip('*')) for x in rows[i][7].split('/')]


def variance(n, i, cell, direction):
    b,t = map(abs,cell)
    assert b>h and t>h
    return ((b+direction*h)/(t-direction*h))**2/(F(1,n[i])+F(1,n[-1]))


def ss(n, b, direction):
    # Reference centered at zero with NO rounding uncertainty.
    assert sum(n) == 861 and len(n) == 5 and len(b) == 4
    z = b+[F(0)]
    return sum(n[i]*n[j]*max(0,abs(z[i]-z[j])+direction*h*(1+(j<4)))**2
               for i,j in combinations(range(5),2))/861


def recover(magnitudes, occasional, wash, sometime_t):
    # No t for Always, Most or Sometime in the mask model is an input.
    v = variance(MASK,3,occasional,-1)
    w = variance(WASH,2,(wash[2],sometime_t),1)
    limit = ss(WASH,wash,1)+856*w
    assert limit < F('821.457') and limit-856*v < 36
    allowed = []
    print('Wash total at most',float(limit))
    for signs in product((1,-1), repeat=3):
        b = [a*z for a,z in zip(magnitudes,signs,strict=True)]+[occasional[0]]
        minimum = ss(MASK,b,-1)+856*v
        print(signs, 'mask total at least',float(minimum))
        if minimum <= limit:
            allowed.append(signs)
        else:
            assert minimum > F('858.546')
    assert allowed == [(-1,-1,-1)]


def witness(n,start,beta):
    # Existence only in the summary equations. Unknown joint group memberships.
    b = list(map(F,beta))
    explained = ss(n,b,0)
    weighted_sum = sum(i*z for i,z in zip(n[:-1],b,strict=True))
    assert explained == sum(i*z*z for i,z in zip(n[:-1],b,strict=True))-weighted_sum**2/861
    residual = (F('812.55')-explained)/856
    assert residual>0
    for i,z in enumerate(b):
        center,t = pair(start+i)
        se2 = residual*(F(1,n[i])+F(1,n[-1]))
        sign = -1 if start == 28 and i<3 else 1
        assert abs(z-sign*center)<h and z<0 and t<0
        assert (t+h)**2*se2 < z*z < (t-h)**2*se2


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        supplement(urlopen(URL,timeout=40).read())
    mask = [abs(pair(i)[0]) for i in (28,29,30)]
    wash = [pair(i)[0] for i in range(34,38)]
    assert mask == list(map(F,['1.05','.85','.91']))
    assert pair(31) == [F('-.93'),F('-2.31')]
    assert wash == list(map(F,['-1.17','-.99','-.95','-.67'])) and pair(36)[1] == F('-2.58')
    recover(mask,pair(31),wash,pair(36)[1])
    witness(MASK,28,['-1.05334','-.85317','-.90953','-.92924'])
    witness(WASH,34,['-1.16703','-.98722','-.95206','-.66689'])
    print('Both sets of summaries allow the same total of 812.55 after the three sign changes.')
