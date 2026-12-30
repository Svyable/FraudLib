"""Check the five candidate table layouts and the melanoma project links."""
import hashlib, json, re
from xml.etree import ElementTree as ET
import requests
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import check_output
leads=[["PMC4275227","pone.0115383","25536104","374","1475767c81185818e01f90a227d1a29831a002c23557ab55239c123d259a4a8a"],["PMC4773190","pone.0149886","26930647","107","7edc69ebcef20f36b82a34121c23e4dcf4b59eac5512582a9626a8234652a40e"],["PMC3167830","pone.0024217","21915300","107","168b8e4f222fcd7019043a2a5723b2c0b276bf494d779a7bf9b6b139505c00f2"],["PMC5896920","pone.0195149","29649281","104","5da61bdc7af18ac8c0b2e3e666ea0ca2c4482c576ce086005c2fd634f90d4be6"],["PMC3198456","pone.0025806","22039425","75","f7bdc0d0949a18c2518cae37dae14f6ab26b968a5d45c2333954730993ea1da2"]]
def source(url):
    r=requests.get(url,timeout=50)
    r.raise_for_status()
    return r.content
for pmc,stem,pid,cites,digest in leads:
    xml=source(f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{pmc}.1.xml')
    assert hashlib.sha256(xml).hexdigest()==digest
    root=ET.fromstring(xml)
    print('BIB',stem,pid)
    for t in root.findall('.//table-wrap'):
        if not re.search(r'hazard|\bHRs?\b|survival|Cox',''.join(t.itertext()),re.I): continue
        print('TABLE',t.get('id'))
        for row in t.findall('.//tr'):
            cells=[' '.join(''.join(e.itertext()).split()) for e in row if e.tag in ('td','th')]
            if any(e.tag=='th' for e in row) or re.search(r'(?:0\.3531|0\.031825|1\.98|0\.77|0\.30|17\.1|11\.1|0\.94|0\.09|9\.5|8\.9)',str(cells)):
                print('ROW',str(cells)[:240])
    try:
        pdf=source('https://journals.plos.org/plosone/article/file?id=10.1371/journal.'+stem+'&type=printable')
        print('PDF',stem,hashlib.sha256(pdf).hexdigest())
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'p.pdf'
            path.write_bytes(pdf)
            lines=check_output(['pdftotext','-layout',str(path),'-']).decode().splitlines()
            for line in lines:
                if re.search(r'1\.98.{0,5}1\.81|0\.99.{0,5}3\.17|0\.83.{0,5}1\.80|1\.07.{0,5}1\.27|1\.00.{0,5}0\.77|0\.10.{0,5}0\.89',line):
                    print('PRINT',' '.join(line.split())[:180])
    except Exception as err:
        print('PDF unavailable',stem,type(err).__name__)
r=requests.post('https://api.reporter.nih.gov/v2/publications/search',json={'criteria':{'pmids':[31765385]+[int(l[2]) for l in leads]},'limit':500},timeout=60)
r.raise_for_status()
for x in r.json()['results']:
    print('PROJECT',x.get('pmid'),x.get('coreproject'),x.get('applid'))
