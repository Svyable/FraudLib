# SPDX-License-Identifier: 0BSD
"""Retrieve pinned review inputs. Each input retains its publication and version ID."""
import json, re, hashlib, subprocess, time, shutil
from pathlib import Path
from xml.etree import ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

out=Path('renderings')
out.mkdir(exist_ok=True)
src=Path(__file__).with_name('inputs.tsv')
def read(url,body=None):
    command=['curl','--fail','--silent','--show-error','--max-time','40','--max-filesize','16000000','--retry','2',url]
    if body:
        command+=['-H','Content-Type: application/json','-d',json.dumps(body)]
    return subprocess.check_output(command)
def fetch(line):
    pmc,name,h=line.split()
    assert re.fullmatch(r'PMC\d+',pmc) and re.fullmatch(r'p[a-z]+\.\d+\.g\d{3}',name)
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}.1/{name}.jpg'
    b=read(url)
    assert hashlib.sha256(b).hexdigest()==h
    (out/(name+'.jpg')).write_bytes(b)
    return dict(source=url,figure='https://doi.org/10.1371/journal.'+name,sha256=h)

def nih(kind,**criteria):
    time.sleep(1.2)
    raw=read('https://api.reporter.nih.gov/v2/'+kind+'/search',dict(criteria=criteria,limit=500))
    print('SOURCE',kind,hashlib.sha256(raw).hexdigest())
    d=json.loads(raw)
    assert len(d['results'])==d['meta']['total']
    return d['results']

if __name__=='__main__':
    print(datetime.now(timezone.utc).isoformat())
    items=src.read_text().splitlines()
    with ThreadPoolExecutor(3) as pool:
        data=list(pool.map(fetch,items))
    (out/'sources.json').write_text(json.dumps(data,indent=2))
    (out/'README.txt').write_text('Unmodified PMC Open Data version 1 PLOS figures. Original copyrights and Creative Commons Attribution licenses apply. See individual figure DOI and byline on each article. Mixed review set including controls, expected reuse and chart labels. No inference of wrongdoing.')
    codes=sorted({line.split()[1].split('.g')[0] for line in items})
    query='+OR+'.join('10.1371/journal.'+code+'%5Bdoi%5D' for code in codes)
    raw=read('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=100&term='+query)
    ids=json.loads(raw)['esearchresult']['idlist']
    assert ids
    time.sleep(1)
    raw=read('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='+','.join(ids))
    print('NLM',hashlib.sha256(raw).hexdigest())
    keep=[]
    for a in ET.fromstring(raw):
        doi=a.findtext(".//ArticleId[@IdType='doi']",'').lower()
        if doi not in ['10.1371/journal.'+code for code in codes]:
            continue
        pmid=int(a.findtext('MedlineCitation/PMID'))
        keep.append(pmid)
        print('PAPER',pmid,doi,[x.text for x in a.findall('.//GrantID')],[(x.get('RefType'),x.findtext('PMID')) for x in a.findall('.//CommentsCorrections')],[x.text for x in a.findall('.//PublicationType')])
    assert keep
    links=nih('publications',pmids=keep)
    ids=sorted({x['applid'] for x in links if x['applid']})
    for x in links:
        print('POINTER',x['pmid'],x['applid'],x['coreproject'])
    if ids:
        for a in nih('projects',appl_ids=ids,exclude_subprojects=True):
            if a['appl_id'] in ids and a['subproject_id'] is None:
                print('APPLICATION',a['appl_id'],a['project_num'],a['core_project_num'],a['fiscal_year'],a['award_amount'],a['organization']['org_name'])
