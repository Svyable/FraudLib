"""Public metadata and source receipts. No award allocation inferred."""
import hashlib, json, time, requests, re, pathlib, traceback
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
ids = ["27668268","37890146","32060401","30135465","30872779","27287071","27418644","24569262"]
cores = ["P01CA078378","P01CA155258","P50CA100707","R01CA050947","R01CA178264","R01CA207237"]
out = pathlib.Path("out")
out.mkdir(exist_ok=True)
def save(key, rows):
    (out/(key+'.json')).write_text(json.dumps(rows, indent=2))
def get(url, **kw):
    for n in range(3):
        try:
            r=requests.request('POST' if 'json' in kw else 'GET',url,timeout=35,**kw)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if n==2: raise
            time.sleep(2+n)
def nih():
    for key,criteria in [('publications',dict(pmids=list(map(int,ids)))),('projects',dict(project_nums=cores))]:
        try:
            time.sleep(1.5)
            a=get('https://api.reporter.nih.gov/v2/'+key+'/search',json=dict(criteria=criteria,limit=500)).json()
            assert a['meta']['total']==len(a['results'])
            if key=='projects':
                rows=[[r['appl_id'],r['project_num'],r['core_project_num'],r['fiscal_year'],r['organization']['org_name'],r['award_amount'],r['subproject_id']] for r in a['results']]
            else: rows=[[r['pmid'],r['coreproject'],r['applid']] for r in a['results']]
            for row in rows: print('NIH',key,json.dumps(row))
            save(key,rows)
        except Exception: traceback.print_exc()
def meta(pid):
    r=get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params=dict(query='EXT_ID:'+pid+' AND SRC:MED',format='json',resultType='core')).json()['resultList']['result'][0]
    data={k:r.get(k) for k in ['pmid','doi','pmcid','citedByCount','commentCorrectionList','pubTypeList']}
    data['grants']=[x.get('grantId') for x in r.get('grantsList',{}).get('grant',[])]
    try:
        cr=get('https://api.crossref.org/works/'+r['doi']).json()['message']
        data['relations']=[cr.get(k) for k in ('relation','update-to','updated-by')]
    except Exception: traceback.print_exc()
    print('PAPER',json.dumps(data))
    save(pid,data)
    pmc=r.get('pmcid')
    if not pmc: return []
    host='https://pmc-oa-opendata.s3.amazonaws.com/'
    listing=get(host,params={'list-type':2,'prefix':pmc+'.'})
    keys=re.findall('<Key>(.*?)</Key>',listing.text)
    print('KEYS',pid,[k for k in keys if k.endswith(('.xml','.pdf'))])
    return [(pid,host+k) for k in keys if k.lower().endswith(('.jpg','.jpeg','.png'))]
def fetch(item):
    pid,url=item
    try:
        raw=get(url).content
        name=pid+'_'+url.split('/')[-2]+'_'+url.split('/')[-1]
        assert re.fullmatch('[a-zA-Z0-9_.-]+',name)
        (out/name).write_bytes(raw)
        result=[name,url,hashlib.sha256(raw).hexdigest()]
        print('IMG',json.dumps(result))
        return result
    except Exception: traceback.print_exc()
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        funding=pool.submit(nih)
        jobs=[pool.submit(meta,i) for i in ids]
        targets=[]
        for job in jobs:
            try: targets.extend(job.result())
            except Exception: traceback.print_exc()
        save('assets',list(pool.map(fetch,targets)))
        funding.result()
    