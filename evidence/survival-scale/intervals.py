"""Reconcile exact printed statistics in JATS cells and PDF rows."""
from pathlib import Path
from decimal import Decimal
from subprocess import check_output
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import requests, re, json, hashlib

base=Path('docs/survival-scale.html')
data=json.loads(base.read_text().split('id="evidence">')[1].split('</script>')[0])
pdfhash={"pone.0115383":"422a2ac6ad753685db8c4a75a624e11f18e36d73411a1839c4db522a5d1d4535","pone.0149886":"154d888869b3581e70896e22e53cbc07cd542af911c38c8627be578da2213efd","pone.0024217":"f9f425192e9eb8b8eb91c75ff015edcd1f1ee0070b848d95d934b829cc41da69","pone.0195149":"2a74c0f71532228382fd73d265b3f751742cb5eeb097ea160c68052b82af8928","pone.0025806":"468e5e2deb7a753d29857f6387640b9f854f9d0a6bc20227e27467f436dc52b4"}
def fetch(url,h):
    response=requests.get(url,timeout=60)
    response.raise_for_status()
    assert hashlib.sha256(response.content).hexdigest()==h,url
    return response.content

def tidy(s):
    return re.sub(r'\s+',' ',s.replace('–','-').replace('−','-')).strip()

assert len(data['cases'])==8
assert len({tuple(row) for row in data['cases']})==8
inversions=0
for i in [1,3,4]:
    pmc,stem,pid,cites,digest=data['papers'][i]
    raw=fetch(f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{pmc}.1.xml',digest)
    root=ET.fromstring(raw)
    doi='10.1371/journal.'+stem
    assert root.find('.//article-id[@pub-id-type="doi"]').text==doi
    pdf=fetch('https://journals.plos.org/plosone/article/file?id='+doi+'&type=printable',pdfhash[stem])
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'paper.pdf'
        path.write_bytes(pdf)
        pages=check_output(['pdftotext','-layout',str(path),'-']).decode().split('\f')
    for j,table,page,label,endpoint,a,b,c in data['cases']:
        if j!=i: continue
        tab=next(t for t in root.iter('table-wrap') if t.get('id','').endswith(f't{table:03d}'))
        pattern=re.escape(a)+r'\s+\(?'+re.escape(b)+r'\s*-\s*'+re.escape(c)+r'(?!\d)'
        rows=[tidy(' '.join(''.join(e.itertext()) for e in tr if e.tag=='td')) for tr in tab.iter('tr')]
        lines=list(map(tidy,pages[page-1].splitlines()))
        for source in [rows,lines]:
            assert any(label.lower() in s.lower() and re.search(pattern,s) for s in source),(stem,label,page)
        x,lo,hi=map(Decimal,(a,b,c))
        assert not lo<=x<=hi
        inversions+=int(lo>hi)
        print('Verified',pid,table,page,label,a,b,c)
assert inversions==4
