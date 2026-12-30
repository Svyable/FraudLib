"""Public source replay. Emit only selected bibliographic and award fields."""
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

PMIDS = [16338411,17110166,17483313,17485325,19038361,19595465,25840984,30928388]
PROJECTS = ['R01GM072614','P30CA023168','R01NS090998','R21NS095321']
receipts = {}

def capture(name, url, parse, body=None):
    entry = {'url':url,'query':body,'utc':datetime.now(timezone.utc).isoformat()}
    receipts[name] = entry
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
            headers={'User-Agent':'FraudLib/1.0 (https://github.com/Svyable/FraudLib)',
                     'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as f:
            raw=f.read()
        entry['sha256']=hashlib.sha256(raw).hexdigest()
        entry['result']=parse(raw)
    except Exception as ex:
        entry['failure']=type(ex).__name__+' '+str(ex)[:150]
    print(name,json.dumps(entry.get('result',entry.get('failure')),ensure_ascii=True),flush=True)

def awards(raw):
    d=json.loads(raw)
    if d['meta']['total']>len(d['results']):
        raise ValueError('incomplete page')
    print('Matched award records before parent selection',d['meta']['total'])
    return [{k:r.get(k) for k in ['appl_id','project_num','fiscal_year','award_amount','award_notice_date','subproject_id','core_project_num']} |
            {'org':(r.get('organization') or {}).get('org_name')} for r in d['results'] if r.get('subproject_id') in (None,0,'','0')]

def articles(raw):
    return [{'pmid':a.findtext('MedlineCitation/PMID'),
             'doi':a.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']"),
             'grants':[g.text for g in a.findall('.//Grant/GrantID')],
             'links':[(c.get('RefType'),c.findtext('PMID'),c.findtext('RefSource')) for c in a.findall('.//CommentsCorrections')]}
            for a in ET.fromstring(raw).iter('PubmedArticle')]

def europe(raw):
    return [{k:r.get(k) for k in ('id','doi','commentCorrectionList','grantsList','pubTypeList')}
            for r in json.loads(raw)['resultList']['result']]

if __name__=='__main__':
    ids=','.join(map(str,PMIDS))
    capture('PubMed','https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='+ids,articles)
    capture('EuropePMC','https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urllib.parse.urlencode(dict(query='SRC:MED AND ('+' OR '.join('EXT_ID:'+str(i) for i in PMIDS)+')',format='json',resultType='core')),europe)
    for core in PROJECTS:
        time.sleep(2)
        capture(core,'https://api.reporter.nih.gov/v2/projects/search',awards,
                {'criteria':{'project_num_split':{'activity_code':core[:3],'ic_code':core[3:5],'serial_num':core[5:]},'fiscal_years':list(range(2005,2021))},'limit':500})
    for pmid,doi in zip(PMIDS,["10.1016/j.str.2005.08.018","10.1016/j.bioeng.2006.09.004","10.1158/0008-5472.CAN-07-0345","10.2741/2338","10.1016/j.drudis.2008.10.008","10.1016/j.tips.2009.06.001","10.1158/0008-5472.CAN-14-3076","10.1016/j.expneurol.2019.03.015"]):
        time.sleep(1)
        capture('Crossref-'+str(pmid),'https://api.crossref.org/works/'+doi,
            lambda raw:{k:v for k,v in json.loads(raw)['message'].items()
                        if k in ('DOI','update-to','updated-by','relation','update-policy')})
    for doi in ['10.1016/j.drudis.2013.09.006','10.1016/j.str.2006.05.006','10.1158/0008-5472.CAN-13-2601']:
        time.sleep(1)
        capture('Notice-'+doi,'https://api.crossref.org/works/'+doi,
            lambda raw:{k:v for k,v in json.loads(raw)['message'].items()
                        if k in ('DOI','title','update-to','updated-by','published')})
    capture('Dependencies','https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id=35802895,35486829,35486824,38670006,35978094',articles)
    Path('outcome-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
    if any('failure' in r or not r.get('result') for r in receipts.values()):
        print('Incomplete source coverage. Review receipts before use.')
