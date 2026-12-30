"""Run python3 replay.py [cache-directory] with Python 3.10+, curl and Poppler.
Empty cache fetches from PLOS and NIH. Retain files for offline replay.
The supplement parser is deliberately specific to these hash-checked RTFs.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

cache = Path(sys.argv[1] if len(sys.argv)>1 else 'wave3-cache')
cache.mkdir(exist_ok=True)
doi = '10.1371/journal.pone.0042895'
base = 'https://journals.plos.org/plosone/article/file?'
nih = 'https://api.reporter.nih.gov/v2/'
pmid = 22952619

def check(ok, message):
    if not ok:
        raise ValueError(message)

def fetch(name, url, digest=None, query=None):
    path = cache / name
    if not path.exists():
        args = ['curl','-fsSL','--retry','2',url]
        if query:
            args += ['-H','Content-Type: application/json','--data',json.dumps(query)]
        data = subprocess.check_output(args)
        if digest:
            check(hashlib.sha256(data).hexdigest()==digest, name+' changed')
        path.write_bytes(data)
    data = path.read_bytes()
    if digest:
        check(hashlib.sha256(data).hexdigest()==digest, name+' changed')
    return data

xml = fetch('w.xml',base+'id='+doi+'&type=manuscript',
            '17adb6ed4a6e2a93e7422eeb4074e6fd9b3768df2df03805aac88c76f36d6733')
fetch('w.pdf',base+'id='+doi+'&type=printable',
      '91a2e02399a302eb9c21c8eaf058f77be3b9490d70708a94899e860f29e427d4')
pdf = subprocess.check_output(['pdftotext','-layout',str(cache/'w.pdf'),'-']).decode()
root = ET.fromstring(xml)
body = ' '.join(''.join(root.find('body').itertext()).split())
def table(n):
    t = root.find(f".//table-wrap[@id='pone-0042895-t00{n}']")
    return [[''.join(c.itertext()).strip() for c in r] for r in t.iter('tr')]

a,b,cut = map(int,re.search(r'midpoint between the 75% quartile for the no distant recurrence group \((\d+)\) and the 25% quartile for distant recurrence group \((\d+)\).*?The value obtained was (\d+)',body).groups())
check((a,b,cut)==(100,240,212) and a+b!=2*cut,'threshold')
check(all(t in pdf for t in ('recurrence group (240)','212. Using','(100)')), 'PDF cutoff')
print('Printed inputs, midpoint and reported cutoff',a,b,(a+b)/2,cut)
print('Table 4 (recurrence scope may differ)',table(4)[2:4])
rows = table(5)
check(rows[2][1:3]==['1.18','(2.02,65.52)'] and 118<202,'tumor size')
check(rows[-1][1:]==['3.88','(0.78,19.33)','0.0013'],'WAVE3')
for row in (rows[2],rows[-1]):
    check(any(all(x in line for x in row[1:]) for line in pdf.splitlines()),'PDF row')
    print('XML and PDF',row)

def supplement(i, digest):
    data = fetch(f's{i}.doc',base+'type=supplementary&id='+doi+f'.s00{i}',digest)
    groups = {}
    for raw in re.split(r'\\row\b',data.decode('latin1')):
        line = ' '.join(re.sub(r'\\[a-zA-Z]+-?\d* ?|[{}]','',raw).split())
        if not line.endswith('T=122'):
            continue
        for label in ('OS','DRM','RFS'):
            if line.startswith(label):
                group = groups[label] = []
                line = line[len(label):]
                break
        group.append(line.replace(' ',''))
    return groups

one = supplement(1,'ee3cd6d1dcff9a585a62248ec799e108350cb7157a6e10ba9c0d1807d52966c5')
two = supplement(2,'cc2355109e7bb8d488b812a95332785d09baa0314ee26b9603929a5279fe35ad')
for name, events in [('OS',9),('RFS',13)]:
    for data, count in [(one,events),(two,13)]:
        check(len(data[name])>=8 and all(f'E={count}C={122-count}T=122' in s for s in data[name]),name)
shared = sorted(set(two['OS']) & set(two['RFS']))
print('Shared S2 rows after whitespace removal',*shared,sep='\n')
check(any('Wave3_212' in s and 'p=0.027' in s for s in shared),'S2 WAVE3')
check(len(shared)==6,'S2 repeats including grade placeholder')

def search(name, route, criteria):
    obj = json.loads(fetch(name,nih+route+'/search',query={'criteria':criteria,'limit':50}))
    check(obj['meta']['total']==len(obj['results'])==3,route+' link change')
    return obj['results']

links = search('pub','publications',{'pmids':[pmid]})
apps = search('exact','projects',{'appl_ids':[r['applid'] for r in links]})
expected = {7564814:(2009,3504536),9676302:(2019,1678976),11373535:(2026,5673191)}
for app in apps:
    key = app['appl_id']
    core = next(r['coreproject'] for r in links if r['applid']==key and r['pmid']==pmid)
    check(core in app['project_num'] and (app['fiscal_year'],app['award_amount'])==expected[key],core)
    print('Whole application only',key,app['project_num'],expected[key],app['organization']['org_name'])

# Independently read literal text runs instead of splitting by row controls.
for i, expected_events in [(1,[9,7,13]),(2,[13,7,13])]:
    raw = (cache/f's{i}.doc').read_text(encoding='latin1')
    runs = [s.strip() for s in re.findall(r'\\loch\\f1 ([^\\{}]+)',raw)]
    values = [(runs[j+1],runs[j+2]) for j,x in enumerate(runs) if x=='(Ref:>=212)']
    check([int(x.split()[0][2:]) for _,x in values]==expected_events,'RTF counts')
    if i==2:
        check(values[0]==values[2]==('0.18 (0.04, 0.83) p= 0.027','E=13 C=109 T=122'),'RTF results')
