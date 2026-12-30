"""Rebuild public bibliographic metadata and amendment pointers. Never label conduct."""
import json, re, time, hashlib, base64, zlib
import xml.etree.ElementTree as ET
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def query(ids):
    client=requests.Session()
    client.mount('https://', HTTPAdapter(max_retries=Retry(total=4,backoff_factor=2,status_forcelist=[429,500,502,503,504])))
    for i in range(0,len(ids),70):
        r=client.get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',
            params={'db':'pubmed','retmode':'xml','id':','.join(ids[i:i+70])},timeout=70)
        r.raise_for_status()
        for paper in ET.fromstring(r.content).findall('PubmedArticle'):
            c=paper.find('MedlineCitation')
            a=c.find('Article')
            pid=c.findtext('PMID')
            title=' '.join(''.join(a.find('ArticleTitle').itertext()).split())
            author=a.find('AuthorList/Author')
            name=''
            if author is not None:
                name=author.findtext('CollectiveName') or ' '.join([author.findtext(k,'') for k in ('ForeName','LastName')]).strip()
            notes=[[x.get('RefType'),x.findtext('PMID','')] for x in c.iter('CommentsCorrections')
                   if x.get('RefType') in ('ErratumIn','RetractionIn','ExpressionOfConcernIn','CorrectedandRepublishedIn','UpdateIn','PartialRetractionIn')]
            if notes:
                print('NOTICE',pid,notes)
            yield pid,[title,name,a.findtext('Journal/ISOAbbreviation',''),notes]
        time.sleep(.5)

if __name__=='__main__':
    graph=json.loads(Path('docs/evidence-map.json').read_text())['queue']
    ids=sorted({p for edges in graph.values() for p,y,f in edges})
    records=dict(query(ids))
    assert set(records)==set(ids)
    meta=json.dumps(records,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
    Path('metadata.json').write_bytes(meta)
    print('TOTAL',len(ids),sum(bool(v[3]) for v in records.values()),hashlib.sha256(meta).hexdigest())
    payload=base64.b64encode(zlib.compress(meta,9)).decode()
    for i in range(0,len(payload),3500):
        print('BIB',payload[i:i+3500])
