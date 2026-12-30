"""Reconcile two disjoint partitions of one published outcome. Python 3.10+.
Offline by default. Use --fetch with Poppler or --directory pointing at cached
PMC7098485.xml and PMC7098485.pdf for independent source comparison.
"""
import argparse
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen
from xml.etree import ElementTree as ET

BASE = 'https://pmc-oa-opendata.s3.amazonaws.com/PMC7098485.1/PMC7098485.1.'
DIGESTS = {
    'xml': '6f46a50d1f41d461c1f0611590df0f06d92ecf53962feba76540b1aedd239d1d',
    'pdf': 'c78aaef3551a1bf3176751e605be2bd87e4c663aabcf2a01634aea3e368d78f1',
}
# Table 1 (p. 5), overall / none / any. Table 2 (p. 6), one / at least two.
# Triples are events, available denominator, printed percent in tenths.
ROWS = ((50, 1590, 31), (19, 1191, 16), (31, 399, 16), (17, 269, 63), (14, 130, 108))
LABEL = 'Invasive ventilation'


def verify(rows=ROWS):
    overall, none, any_group, one, several = rows
    for parent, left, right in ((overall, none, any_group), (any_group, one, several)):
        assert tuple(x+y for x,y in zip(left[:2],right[:2])) == parent[:2]
    flags = []
    for a,n,t in rows:
        assert 0 <= a <= n and n > 0
        # Admit either convention at half ties. Compare integers and rationals.
        compatible = (2*t-1)*n <= 2000*a <= (2*t+1)*n
        assert compatible == (abs(F(100*a,n)-F(t,10)) <= F(1,20))
        flags.append(compatible)
    assert flags == [True, True, False, True, True]
    yes = F(*any_group[:2])
    no = F(*none[:2])
    choices = [t for t in range(1001) if abs(yes*1000-t) <= F(1,2)]
    assert choices == [78]
    # No integer numerator at this denominator could yield the printed 1.6%.
    assert all(abs(F(1000*a,399)-16) > F(1,2) for a in range(400))
    assert yes/no == F(12307,2527)
    assert 1460+130 == 1590
    assert abs(F(13000,1590)-F('8.2')) <= F(1,20)
    assert abs(F(3000,1590)-F('8.2')) > F(1,20)
    assert abs(F(3000,1590)-F('1.9')) <= F(1,20)
    print('Diabetes group count 130 fits 8.2% of 1590. Prose count 30 does not.')
    print('31/399 rounds to 7.8%. Four controls agree. Two partitions reconcile.')
    print('Descriptive difference %.6f percentage points, crude ratio %.6f.' %
          (float(100*(yes-no)),float(yes/no)))


def verify_sources(get):
    def source(ext):
        raw = get(ext)
        if sha256(raw).hexdigest() != DIGESTS[ext]:
            raise ValueError('Source version mismatch for '+ext)
        return raw
    def text(node):
        return ' '.join(''.join(node.itertext()).split())
    root = ET.fromstring(source('xml'))
    assert text(root.find('.//article-id[@pub-id-type="doi"]')) == '10.1183/13993003.00547-2020'
    tables = root.findall('.//table-wrap')
    pages = subprocess.run(['pdftotext','-layout','-','-'],input=source('pdf'),
                           stdout=subprocess.PIPE,check=True).stdout.decode().split('\f')
    parsed = []
    for j,headers in enumerate([['Total','No','Yes'],['1 comorbidity','≥2 comorbidities']]):
        t = tables[j]
        assert text(t.find('label')) == f'TABLE {j+1}'
        assert [text(x) for x in t.findall('.//thead/tr')[-1]][1:] == headers
        assert 'n/N (%)' in text(t.find('table-wrap-foot'))
        row, = [[text(x) for x in tr] for tr in t.findall('.//tbody/tr') if text(tr[0])==LABEL]
        for s in row[1:]:
            a,n,tenths = re.fullmatch(r'(\d+)/(\d+) \((\d+\.\d)\)',s).groups()
            parsed.append((int(a),int(n),int(tenths.replace('.',''))))
        pdf = [' '.join(l.split()) for l in pages[4+j].splitlines() if l.strip().startswith(LABEL)]
        assert pdf == [' '.join(row)]
    assert tuple(parsed) == ROWS
    prose = text(root.find('body'))
    for phrase in ['diabetes (n=30, 8.2%)','30 (8.2%) reported diabetes']:
        assert phrase in prose and phrase in ' '.join(pages[3].split())
    hdr = tables[2].findall('.//thead/tr')
    assert [text(x) for x in hdr[0]][1:3] == ['COPD','Diabetes']
    assert [text(x) for x in hdr[1]][2:4] == ['No','Yes']
    assert [text(x) for x in tables[2].find('.//tbody/tr')][3:5] == ['1460','130']
    assert 'Subjects n 1566 24 1460 130' in ' '.join(pages[6].split())
    verify(parsed)
    print('Versioned XML and PDF agree on the two rows.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--directory',type=Path)
    group.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    if args.directory:
        verify_sources(lambda ext:(args.directory/('PMC7098485.'+ext)).read_bytes())
    elif args.fetch:
        verify_sources(lambda ext:urlopen(BASE+ext,timeout=45).read())
    else:
        verify()
