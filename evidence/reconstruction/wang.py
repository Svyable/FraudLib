"""Wang et al. Rebuild the receipt with --fetch (requires Poppler).
For an archive use --directory with xml/PMC*.xml and pdf/PMC*.pdf.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
from subprocess import check_output
from urllib.request import urlopen
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sources = {
    'PMC7084952': {
        'doi': '10.3390/ijerph17051729',
        'xml': '37fed4b8a5b76d15a37af1aeddc79b25b7e9c86ece2b0cc10d1a57d3ab7a1545',
        'pdf': '4d7e14d1f4dc965cd9655c826ef0225c2a60b5731925776df922d672c0f118f7'},
    'PMC7153528': {
        'doi': '10.1016/j.bbi.2020.04.028',
        'xml': '655093c06055f6fb02a585a611a4a85cae4c34746bc49e54562b7b7d9d30652c',
        'pdf': '2e62f9eaa8dd26528812e1aac5b88ab742f8dae8e74ee25cefbe06eb0a4c4bd4'}
}
outcomes = ['Impact of event', 'Stress', 'Anxiety', 'Depression']


def clean(s):
    return ' '.join(s.split()).replace('−','-')


def load(key, directory):
    def get(ext):
        stem = key + '.1'
        url = f'https://pmc-oa-opendata.s3.amazonaws.com/{stem}/{stem}.{ext}'
        b = ((directory/ext/(key+'.'+ext)).read_bytes() if directory
             else urlopen(url, timeout=60).read())
        assert sha256(b).hexdigest() == sources[key][ext]
        return b
    doc = ET.fromstring(get('xml'))
    assert sources[key]['doi'] in [e.text for e in doc.findall('.//article-id')]
    tables = [[[clean(''.join(c.itertext())) for c in row] for row in t.findall('.//tr')]
              for t in doc.findall('.//table-wrap')]
    pdf = check_output(['pdftotext', '-layout', '-', '-'], input=get('pdf')).decode()
    return tables, pdf.split('\f')


def unpack(x):
    return tuple(F(v.rstrip('*')) for v in x.split('/'))


def opposite(x):
    return x != '.' and unpack(x)[0]*unpack(x)[1] < 0


def extract(directory):
    paper, pdf = load('PMC7084952', directory)
    tab = paper[4]
    assert tab[0][2:] == ['Impact of Event', 'Stress', 'Anxiety', 'Depression']
    assert tab[1] == ['R2', 'AR2', 'B (95% CI)'] * 4
    assert '0.22 0.019' in clean(pdf[15])
    assert '0.24 (-0.76 to 0.28)' in clean(pdf[16])
    blocks = {}
    for name, header, col, cue in [('sign',32,3,'after touching contaminated objects'),
                                   ('fit',20,2,'immediately after coughing')]:
        assert cue in tab[header][0]
        group = tab[header+1:header+6]
        assert [r[0][:4] for r in group] == ['Alwa','Most','Some','Occa','Neve']
        assert group[-1][col-4] == 'Reference'
        start = 2+3*col
        cells = [group[0][start+2]]+[r[col-4] for r in group[1:-1]]
        blocks[name] = dict(n=[int(r[1].split()[0]) for r in group],
                            outcome=outcomes[col], r=group[0][start:start+2],
                            b_ci=[re.findall(r'-?\d+\.\d+', c) for c in cells])
    follow, pdf = load('PMC7153528', directory)
    assert len(follow) == 4
    series = []
    for j, table in enumerate(follow, 1):
        assert '1210' in ' '.join(table[0]) and '861' in ' '.join(table[0])
        assert [v for v in table[1] if v in outcomes] == outcomes*2
        assert [v.lower() for v in table[2] if v] == ['b','t']*8
        gap = int(j > 2)
        for i, row in enumerate(table[3:], 3):
            if len(row) != 17+gap:
                assert not any(re.fullmatch(r'-?\d+\.\d+\**', s) for s in row[1:])
                continue
            if gap:
                assert row[9] in ('','Reference')
            pairs = []
            for k in range(8):
                offset = 1+2*k+gap*(k >= 4)
                bt = row[offset:offset+2]
                if all(re.fullmatch(r'-?\d+\.\d+\**', s) for s in bt):
                    pairs.append('/'.join(bt))
                else:
                    assert set(bt) <= {'Reference', 'NA', '', '<0.001'}, bt
                    pairs.append('.')
            if all(x == '.' for x in pairs):
                continue
            if any(opposite(x) for x in pairs):
                line = ' '.join(pairs).replace('/', ' ')
                assert '.' not in pairs
                assert any(line in clean(s) for s in pdf[{1:4,4:7}[j]].splitlines()), line
            series.append([j, i, ' '.join(pairs)])
    return dict(sources=sources, table5=blocks, follow=series)


def scan(series):
    hits, parsed, n = {}, {}, Counter()
    for table, index, s in series:
        assert len(s.split()) == 8
        for k, x in enumerate(s.split()):
            if x == '.':
                continue
            key = (table, index, k//4+1, outcomes[k%4])
            assert key not in parsed
            parsed[key] = unpack(x)
            n[table] += 1
            if opposite(x):
                hits[key] = x
    assert n == {1:155, 2:148, 3:208, 4:240}
    assert list(hits.values()) == [
        '0.03*/-0.15','0.09*/-0.31','1.05*/-3.25**','0.85*/-2.58*','0.91*/-2.58*',
        '0.24*/-0.92','-0.15/0.43*','-0.21/0.16*','-0.06/0.58*','-0.08/0.33*']
    assert hits[4,37,1,'Depression'] == '0.24*/-0.92'
    print(len(parsed), 'numeric pairs,',len(hits),'opposite signs')
    for key, pair in hits.items():
        print(*key,pair)
    return [parsed[4,i,1,'Depression'] for i in range(34,38)]


def recover(n, a, b, low, high, r):
    # The withheld coefficient and its interval are deliberately not arguments.
    assert n == [806,283,66,37,18] and (a,b,low,high,r) == tuple(
        map(F, ['-.53','-.41','-.96','-.10','.012']))
    h = F(1,200)
    x, y, _, z, ref = n
    gap = b-a-2*h
    assert a+h < b-h < b+h < 0
    minimum = (x*y*gap**2+(z+ref)*(x*(a+h)**2+y*(b+h)**2))/sum(n)
    w = (high-low)/2+h
    mse_max = (w/F('1.95'))**2/(F(1,x)+F(1,ref))
    rmax = r+F(1,2000)
    maximum = 1205*mse_max*rmax/(1-rmax)
    assert rmax == F(1,80) and w == F('.435')
    assert minimum*1210*200**2 == 701259647
    assert minimum > maximum
    print('If nonnegative, SS >=',float(minimum),'but SS <=',float(maximum))


def witness(block, beta, residual, follow=None):
    """Feasible aggregate inputs only. Quantile bracket assumed."""
    n = block['n']
    df = sum(n)-len(n)
    assert df == 1205 and sum(n) == 1210
    b = list(map(F,beta))+[F(0)]
    mse = F(residual)
    ss = sum(n[i]*n[j]*(b[i]-b[j])**2 for i,j in combinations(range(5),2))/sum(n)
    mean = sum(a*z for a,z in zip(n,b,strict=True))/sum(n)
    assert ss == sum(a*(z-mean)**2 for a,z in zip(n,b,strict=True))
    r = ss/(ss+df*mse)
    adj = 1-(1-r)*(sum(n)-1)/df
    report, adjusted = map(F,block['r'])
    if not follow:
        report = F('.022')
    assert abs(r-report)<F('.0005') and abs(adj-adjusted)<F('.0005')
    print('Alternative summaries, R² and adjusted',float(r),float(adj))
    h = F('.005')
    for i,(estimate,lo,hi) in enumerate(block['b_ci']):
        target = F(estimate)
        se2 = mse*(F(1,n[i])+F(1,n[-1]))
        if follow:
            published,t = follow[i]
            assert target == published
            if i == 3:
                target = -target
            assert t < -h and b[i] < 0
            assert (t+h)**2*se2 < b[i]**2 < (t-h)**2*se2
        assert abs(b[i]-target) < h
        for delta in [b[i]-F(lo), F(hi)-b[i]]:
            assert delta > h
            assert (delta-h)**2 < F('1.9619346')**2 * se2
            assert F('1.9619347')**2 * se2 < (delta+h)**2


def check(data):
    assert data['sources'] == sources
    sign, fit = (data['table5'][key] for key in ('sign','fit'))
    assert (sign['outcome'],fit['outcome']) == ('Depression','Anxiety')
    a,lo,hi = map(F,sign['b_ci'][0])
    recover(sign['n'], a, F(sign['b_ci'][1][0]), lo, hi, F(sign['r'][0]))
    x,l,u = map(F,sign['b_ci'][3])
    assert x == F('.24') and (l+u)/2 == -x
    follow = scan(data['follow'])
    witness(sign, ['-.5286','-.4110','-.2737','-.2432'], '.8538', follow)
    assert fit['r'] == ['0.22','0.019'] and fit['n'] == [496,227,227,185,75]
    bounds = [1-(1-a)*1205/1209 for a in (F('.0185'),F('.0195'))]
    assert bounds[0] < F('.022') < bounds[1] < F('.215')
    print('R² interval from adjusted', *map(float,bounds))
    witness(fit, ['-.62855','-.44219','-.41219','-.29046'], '1.294')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--fetch', action='store_true')
    group.add_argument('--directory', type=Path)
    args = parser.parse_args()
    receipt = json.loads((HERE/'wang.json').read_text())
    if args.fetch or args.directory:
        assert extract(args.directory) == receipt
    check(receipt)
