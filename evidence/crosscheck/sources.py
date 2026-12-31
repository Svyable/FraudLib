"""Check the numbers against the pinned PMC XML and PDF pages. No full texts committed."""
from pathlib import Path
import argparse, json, re, subprocess, hashlib, urllib.request
import xml.etree.ElementTree as ET
import screen

BASE = Path(__file__).resolve().parent
PAGES = {
    '1704.01705': (6,'v4'), '1605.06636': (7,'v2'), '1712.02170': (8,'v1'),
    '1807.01544': (12,'v2'), '1903.12473': (7,'v2'), '1911.08947': (6,'v2'),
    'ct': (8, 'https://papers.neurips.cc/paper_files/paper/2021/file/03227b950778ab86436ff79fe975b596-Paper.pdf'),
    'plos': (11, 'https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0302234&type=printable')
}
XML = ['PMC4123215','PMC6762027','PMC6433466','PMC9779781','PMC3033534','PMC3076221']


def rows(path, ident):
    table = ET.parse(path).find(f'.//table-wrap[@id="{ident}"]')
    return [[' '.join(''.join(td.itertext()).split()) for td in tr] for tr in table.findall('.//tr')]


def extract(cache, download):
    digests = json.loads((BASE/'hashes.json').read_text())
    def source(name):
        path = cache / name
        if download and not path.exists():
            if name.endswith('.xml'):
                screen.fetch(cache, path.stem)
            else:
                url = PAGES[path.stem][1]
                if url.startswith('v'):
                    url = 'https://arxiv.org/pdf/' + path.stem
                with urllib.request.urlopen(url, timeout=60) as f:
                    path.write_bytes(f.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != digests[name]:
            raise ValueError(f'Changed source {name}. Inspect before accepting any new version.')
        return path
    def page(name, num=None):
        idx, version = PAGES[name]
        p = source(name+'.pdf')
        def read(i):
            return subprocess.check_output(['pdftotext','-layout','-f',str(i),'-l',str(i),p,'-'],text=True)
        if version.startswith('v'):
            assert name+version in read(1)
        return read(num or idx)
    xml = {p:source(p+'.xml') for p in XML}
    for pmc, entry in [('PMC4123215',(2,11,2,217,501,'44.3')),
                       ('PMC6762027',(2,24,3,1,24,'2')),('PMC9779781',(3,6,3,5,28,'15')),
                       ('PMC3033534',(2,3,2,2316,2695,'11.7'))]:
        assert entry in list(screen.extract(xml[pmc]))
    for key, reason in screen.review().items():
        assert key[1:] in list(screen.extract(xml[key[0]]))
    assert any('person-years (n)' in r[0] and '10/102 (97)' in r for r in rows(xml['PMC3076221'],'T2'))
    acc = next(r for r in rows(xml['PMC4123215'],'T2') if r[0].startswith('Dizziness'))
    assert acc[1:] == ['217/501 (44.3)','188/467 (40.3)','0.36']
    aspirin = xml['PMC6433466']
    causes = rows(aspirin,'T1')
    assert causes[3][1:4] == ['522','295 (3.1)','227 (2.3)']
    assert '9589' in causes[0][3] and '9525' in causes[0][2]
    paragraph = ' '.join(''.join(ET.parse(aspirin).getroot().itertext()).split())
    assert '44,007' in paragraph and '44,382' in paragraph
    rates = [[r[0],int(r[1]),r[2],int(r[3]),r[4]] for r in rows(aspirin,'T2')[2:]]
    def centers(line):
        return [int(x.replace('.','')) for x in re.findall(r'(\d\d\.\d)(?=\s*±|\s*$)',line)]
    office = [centers(line) for line in page('1704.01705').splitlines() if line.count('±') == 6]
    assert len(office) == 9
    jan = next(centers(l) for l in page('1605.06636').splitlines() if 'DDC' in l and '75.6' in l)
    for key in list(PAGES)[2:]:
        lines = [l for l in page(key).splitlines() if 'seglink' in l.lower()]
        a,b = ('40.0','42.3') if key=='1712.02170' else ('42.3','40.0')
        assert any(f'{a} {b} 40.8' in ' '.join(re.findall(r'\d+\.\d+',l)) for l in lines),key
    assert 'results from [42]' in page('plos')
    assert re.search(r'42\.\s+Li .*Dice loss',page('plos',18))
    assert re.search(r'47\..*Detecting curve text',page('plos',18))
    return dict(office=office, jan=jan, rates=rates)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('--fetch',action='store_true')
    opts=ap.parse_args()
    opts.cache.mkdir(exist_ok=True,parents=True)
    assert extract(opts.cache,opts.fetch)==json.loads((BASE/'inputs.json').read_text())
    print('Matched six XML records and eight PDFs including five later benchmark rows.')
