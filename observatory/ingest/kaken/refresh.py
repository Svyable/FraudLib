"""Japanese KAKENHI projects with explicit PubMed grant references and KAKEN outcomes."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

BASE = 'https://kaken.nii.ac.jp/en/grant/KAKENHI-PROJECT-'
EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
SEARCH = EUTILS+'esearch.fcgi?db=pubmed&term=KAKENHI%5Bgr%5D+AND+cancer&retmax=200&retmode=json'
FETCH = EUTILS+'efetch.fcgi?db=pubmed&retmode=xml&id='
REF = re.compile(r'(?:1[89]|2[0-3])[HK]\d{5}')
DOI = re.compile(r'10\.[0-9]{4,9}/[^\s"<>]+')
NRID = re.compile(r'<a href="(https://nrid.nii.ac.jp/en/nrid/(\d{13})/)">([^<>]+)</a>')
LIMIT = 44


def require(value, text):
    if not value:
        raise ValueError(text)


def clean(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',s)).split())


def references(record):
    for grant in record.findall('MedlineCitation/Article/GrantList/Grant'):
        gid=(grant.findtext('GrantID') or '').strip().removeprefix('JP')
        if REF.fullmatch(gid) and 'kakenhi' in (grant.findtext('Agency') or '').lower():
            yield gid


def pubmed(raw, ids):
    records=ET.fromstring(raw).findall('PubmedArticle')
    require([x.findtext('MedlineCitation/PMID') for x in records]==ids, 'incomplete PubMed response')
    bygrant={}
    for x,pmid in zip(records,ids):
        dois={t.text.strip().lower() for t in x.findall(
            'PubmedData/ArticleIdList/ArticleId[@IdType="doi"]') if t.text}
        if len(dois)!=1 or not DOI.fullmatch(next(iter(dois))):
            continue
        doi=next(iter(dois))
        journal=x.find('MedlineCitation/Article/Journal')
        if journal is None:
            continue
        year=journal.findtext('JournalIssue/PubDate/Year') or ''
        p=dict(doi=doi,pmid=pmid,title=x.findtext('MedlineCitation/Article/ArticleTitle',''),
               journal=journal.findtext('Title',''),year=year if year.isdigit() else '',
               url='https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/',source='PubMed GrantList')
        for gid in references(x):
            mapping=bygrant.setdefault(gid,{})
            require(doi not in mapping or mapping[doi]['pmid']==pmid,'ambiguous DOI')
            mapping[doi]=dict(p,grantTag=gid)
    return dict(list(bygrant.items())[:LIMIT])


def outputs(page, gid):
    # Each journal article must carry its own DOI in that product's record.
    for item in page.split('class="col-sm-12 accordion"')[1:]:
        head=re.search(r'<h4>\[Journal Article\]\s*(.*?)<span class="pull-right year">(\d{4})</span>',item,re.S)
        if not head:
            continue
        links=set(t.strip().lower() for t in re.findall(r'href="https://doi.org/([^"]+)"',item))
        if len(links)!=1:
            continue
        doi=html.unescape(links.pop())
        if not DOI.fullmatch(doi):
            continue
        journal=re.search(r'>Journal Title</h5>\s*<div[^>]*>\s*<p>(.*?)</p>',item,re.S)
        yield dict(doi=doi,grantTag=gid,pmid='',title=clean(head[1]),year=head[2],
                   journal=clean(journal[1]) if journal else '',url=BASE+gid+'/',
                   source='KAKEN journal output')


def budget(cell):
    totals=re.findall(r'<h5>(.*?)</h5>',cell,re.S)
    require(len(totals)==1,'missing or ambiguous budget')
    def costs(text):
        raw=re.findall(r'¥(\d{1,3}(?:,\d{3})*)(?![\d.,])',text)
        require(len(raw)==3 and 'Direct Cost' in text and 'Indirect Cost' in text,'budget format')
        nums=[int(t.replace(',','')) for t in raw]
        require(nums[0]==sum(nums[1:]),'budget components disagree')
        return nums
    values=costs(totals[0])
    years=re.findall(r'Fiscal Year (\d{4}):([^<]+)',cell)
    require(len(years)==len({y for y,_ in years})>0, 'missing or repeated annual totals')
    rows=[costs(text) for _,text in years]
    require(values==[sum(col) for col in zip(*rows)] and values[0]>0,'annual totals disagree')
    return values


def project(gid, raw, refs):
    page=raw.decode('utf-8')
    table=page.split('<table class="summary-table">',1)[1].split('</table>',1)[0]
    cells={clean(k):v for k,v in re.findall(r'<tr>\s*<th>(.*?)</th>\s*<td>(.*?)</td>',table,re.S)}
    require(REF.fullmatch(gid) and clean(cells['Project/Area Number'])==gid,'project mismatch')
    if 'Project/Area Number (Other)' in cells:
        return None,'alternate project number'
    orgs=re.findall(r'<a [^>]*>(.*?)</a>',cells.get('Research Institution',''),re.S)
    if len(orgs)!=1 or not clean(orgs[0]):
        return None,'missing or multiple institutions'
    dates=re.findall(r'\d{4}-\d{2}-\d{2}',clean(cells['Project Period (FY)']))
    if len(dates)!=2:
        return None,'ambiguous dates'
    require(date.fromisoformat(dates[0])<=date.fromisoformat(dates[1]),'project dates')
    amount,direct,indirect=budget(next(v for k,v in cells.items() if k.startswith('Budget Amount')))
    roles={}
    for key,value in cells.items():
        if key=='Principal Investigator':
            role=key
        elif key.startswith('Co-Investigator'):
            role='Co-Investigator'
        else:
            continue
        for url,rid,name in NRID.findall(value):
            roles[(rid,role)]=dict(id=rid,name=clean(name),url=url,role=role)
    unit=''
    primary=re.findall(r'<h4>.*?</span>(.*?)</h4>',cells.get('Principal Investigator',''),re.S)
    if len(primary)==1:
        parts=clean(primary[0]).split(', ')
        if len(parts)==3 and re.search(r'\(\d{8}\)$',parts[2]):
            unit=parts[1]
    papers=refs.copy()
    for p in outputs(page,gid):
        if p['doi'] in papers:
            if papers[p['doi']]['pmid']:
                papers[p['doi']]=dict(papers[p['doi']],source='PubMed GrantList + KAKEN journal output')
        else:
            papers[p['doi']]=p
    return dict(id=gid,amount=str(amount)+'.00',directJPY=direct,indirectJPY=indirect,
                title=clean(re.search(r'<h1>(.*?)</h1>',page,re.S)[1]),
                currency='JPY',country='Japan',start=dates[0],end=dates[1],
                org=clean(orgs[0]),orgId='',unit=unit,url=BASE+gid+'/',
                people=list(roles.values()),papers=list(papers.values())),''


def public(graph):
    slots={key:'KAKEN-role-%04d'%n for n,key in enumerate(sorted(
        {p['id'] for g in graph['grants'] for p in g['people']}),1)}
    grants=[]
    for g in graph['grants']:
        grants.append(dict(g,title='KAKENHI · '+g['id'],
            people=[dict(id=slots[p['id']],role=p['role'],name='') for p in g['people']],
            papers=[dict(p,title='') for p in g['papers']]))
    return dict(graph,grants=grants,edition='public')


def download(url):
    result=subprocess.check_output(['curl','-q','-sS','--retry','1','--retry-max-time','25',
        '--max-time','26','--max-filesize','12000000','--proto','=https','-w','%{response_code}',url])
    return result[:-3],int(result[-3:]),datetime.now(timezone.utc).isoformat(timespec='seconds')


def collect(download_fn=download):
    receipts=[]
    failures=Counter()
    def record(url,result):
        raw,status,ts=result
        receipts.append(dict(url=url,utc=ts,sha256=hashlib.sha256(raw).hexdigest(),status=status))
        if status==404 and url.startswith(BASE):
            failures['unavailable project']+=1
            return None
        require(status==200,'source download failed')
        return raw

    search=record(SEARCH,download_fn(SEARCH))
    idx=json.loads(search)['esearchresult']
    ids=idx['idlist']
    require(len(ids)==len(set(ids))==200 and all(re.fullmatch(r'[1-9][0-9]{0,8}',i) for i in ids),
            'expected 200 PubMed IDs')
    if download_fn==download:
        time.sleep(.6)
    url=FETCH+','.join(ids)
    refs=pubmed(record(url,download_fn(url)),ids)
    require(len(refs)==LIMIT,'short award ID screen')
    grants=[]
    def lookup(gid):
        if download_fn==download:
            time.sleep(1)
        return download_fn(BASE+gid+'/')
    # Requests to KAKEN only use validated project identifiers, never search endpoints.
    with ThreadPoolExecutor(max_workers=2) as pool:
        for gid,response in zip(refs,pool.map(lookup,refs)):
            raw=record(BASE+gid+'/',response)
            if raw is None:
                continue
            try:
                g,why=project(gid,raw,refs[gid])
            except ValueError as error:
                if str(error)!='annual totals disagree':
                    raise
                g,why=None,'unreconciled annual coverage'
            if g is None:
                failures[why]+=1
            else:
                grants.append(g)
    require(len(grants)>=LIMIT//2,'too few reconciled projects')
    return dict(grants=grants,receipts=receipts,edition='private',
        source='KAKEN, National Institute of Informatics (Japan), and NLM PubMed',
        attribution='Processed by FraudLib from KAKEN (NII, Japan) and PubMed (NLM).',
        licence='https://support.nii.ac.jp/index.php/en/kaken/about/terms',
        scope='First 44 qualifying project IDs from 200 PubMed KAKENHI and cancer hits. '
              'KAKEN journal outputs supplement explicit PubMed references. '
              'Only single-institution projects with reconciled direct and indirect costs. '
              'Whole project budgets in nominal JPY.',
        stats=dict(pubmedHits=int(idx['count']),screened=len(ids),projectLookups=len(refs),
                   excluded=dict(failures)))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--public',action='store_true')
    cfg=ap.parse_args()
    graph=collect()
    cfg.out.write_text(json.dumps(public(graph) if cfg.public else graph,
                                  ensure_ascii=False,separators=(',',':')),encoding='utf-8')
