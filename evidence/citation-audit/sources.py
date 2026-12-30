"""Pin the primary images and assert the matched article, target, date and locator."""
from pathlib import Path
import csv
import hashlib
import sys
import urllib.request
from screen import catalog, digest, DIGEST, fetch, FRAMES, screen_one

PLOTS = {
    4:'bb3aa466fae2b9d43b2b9016ccf1b657c34a538dc26fee57f8543b5168cdb79e',
    9:'c3f1ebb65d7109e5a8b84d2a2037861245adeb038ce52840d12e952b43198798',
    13:'b80fa33a0f8e2dc703c1fc96314ca1b82534c8bde7baa0b38814b416d25a4bfb'
}
# PMCID, reference, database record, original PMID, notice PMID, position, timing.
CASES = [
    ('PMC11025279','CR16','52764','32855737','38590558','table','during_review'),
    ('PMC11025279','CR35','56826','32477139','39257388','table','later'),
    ('PMC12602825','CR87','66454','32451660','39379573','body','before_receipt'),
    ('PMC12602825','CR88','70440','26963897','41785717','body','later')
]


def verify(cache):
    path = cache/'retraction_watch.csv'
    assert digest(path)==DIGEST
    with path.open(encoding='utf-8-sig',newline='') as f:
        db = catalog(csv.DictReader(f))
    frame = dict(line.split() for path in FRAMES['synthesis'] for line in path.read_text().splitlines())
    for pid,rid,key,pmid,notice,location,when in CASES:
        raw = (cache/(pid+'.xml')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==frame[pid]
        tree = fetch.parse(raw,pid)
        matches = [r for _,r in screen_one(tree,db) if r and r['rid']==rid]
        assert len(matches)==1
        r = matches[0]
        assert (r['record'],r['identifiers'],r['location'],r['date'])==(key,2,location,when)
        row = db[2][key][1]
        assert (row['OriginalPaperPubMedID'],row['RetractionPubMedID'])==(pmid,notice)
    primary = 'PMC7444346'
    fetch.get(cache,primary,'dce3fc84b5ae157337dfec7823dc9e8fe9471962a5c7773749e7fc4d6c74b579')
    original = fetch.parse((cache/(primary+'.xml')).read_bytes(),primary)
    body = next(t for t in original.iter('table-wrap') if t.findtext('label').strip().rstrip('.')=='Table V')
    cells = [[''.join(c.itertext()).strip() for c in row] for row in body.iter('tr')]
    assert any(r[:3]==['POCD','7 (13.2)','19 (35.8)'] for r in cells),cells
    assert sum('n=53' in c.replace(' ','') for r in cells for c in r)==2
    for number,sha in PLOTS.items():
        path = cache/('plot%d.jpg'%number)
        if not path.exists():
            url = 'https://pmc-oa-opendata.s3.amazonaws.com/PMC11025279.1/40001_2024_1838_Fig%d_HTML.jpg'%number
            with urllib.request.urlopen(url,timeout=40) as response:
                raw = response.read(8_000_001)
            if hashlib.sha256(raw).hexdigest()!=sha:
                raise ValueError('Figure changed')
            path.write_bytes(raw)
        assert digest(path)==sha
    print('Verified four linked records and three source image hashes. Transcription remains manual.')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
