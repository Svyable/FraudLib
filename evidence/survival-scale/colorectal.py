"""Read the public sources, no patient data."""
from xml.etree import ElementTree as ET
from subprocess import run
from hashlib import sha256
import requests
from pathlib import Path
import base64,zlib,json
manifest=zlib.decompress(base64.b64decode(Path('evidence/citation-review/papers.tsv.zlib.b64').read_bytes())).decode()
print('COHORT',next(r for r in manifest.splitlines() if r.startswith('PMC3463512\t')))
def get(url):
    r=requests.get(url,timeout=50)
    r.raise_for_status()
    print('HASH',sha256(r.content).hexdigest(),url)
    return r.content
bucket='https://pmc-oa-opendata.s3.amazonaws.com/PMC3463512.1/'
raw=get(bucket+'PMC3463512.1.xml')
assert sha256(raw).hexdigest()=='03912633fea381e1f17295a9f35ad74b7e5c614ccd8f79aebb505c0f902beef5'
root=ET.fromstring(raw)
age=[]
table=root.findall('.//table-wrap')[1]
for row in table.iter('tr'):
    cells=[' '.join(''.join(e.itertext()).split()) for e in row]
    if '58' in cells or '143' in cells: age.append((cells[1],cells[2],cells[7]))
assert age==[('>60','143','33'),('<60','58','92')]
print('AGE',age)
pdf=get('https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0046684&type=printable')
txt=run(['pdftotext','-layout','-','-'],input=pdf,capture_output=True,check=True).stdout.decode()
assert sha256(pdf).hexdigest()=='283ec957efcef9d6e0ce382798a98a678c264e3ba19d581aa643376a5f846e70'
assert '58 1.57 (0.97–2.56) 0.071 1.78 (1.09–2.92) 0.022b 92' in ' '.join(txt.split())
for l in txt.splitlines():
    if '143' in l or ('58' in l and '92' in l): print('PRINT',' '.join(l.split())[:160])
def query(endpoint,params):
    r=requests.post('https://api.reporter.nih.gov/v2/'+endpoint+'/search',json={'criteria':params,'limit':50},timeout=60)
    r.raise_for_status()
    return r.json()['results']
links=query('publications',{'pmids':[23056401]})
print('LINKS',[(x['coreproject'],x['applid']) for x in links])
if links:
    for x in query('projects',{'appl_ids':list({x['applid'] for x in links})}):
        print('AWARD',x['appl_id'],x['project_num'],x['award_amount'],x['award_notice_date'])
e=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':'SRC:MED AND EXT_ID:23056401','format':'json','resultType':'core'},timeout=40).json()['resultList']['result'][0]
print('INDEX',e['doi'],e['pubTypeList'],len(e.get('commentCorrectionList',{}).get('commentCorrection',[])))
for pmc,stem,fig in [('3463512','0046684','002'),('5896920','0195149','001'),('5896920','0195149','003')]:
    raw=get(f'https://pmc-oa-opendata.s3.amazonaws.com/PMC{pmc}.1/pone.{stem}.g{fig}.jpg')
    lines=run(['tesseract','stdin','stdout','--psm','6'],input=raw,capture_output=True,check=True).stdout.decode().splitlines()
    if pmc=='3463512':
        assert sha256(raw).hexdigest()=='1b8b1dad6add4312cae2aab1140652c3336f2ce6eece7bceb7f516d28e8505b1'
        for row in ['62 57 47 32 21 15 63 61 53 45 29 19','138 125 108 92 71 44 138 136 126 109 82 52']:
            assert row in ' '.join(' '.join(lines).split())
    for l in lines:
        if sum(ch.isdigit() for ch in l)>5: print('RISKROW',l[:130])
