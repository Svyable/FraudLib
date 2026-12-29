"""Collect matched MED cohorts from Europe PMC. No author fields are persisted."""
import hashlib,json,pathlib,subprocess,sys,time,urllib.parse,concurrent.futures,threading
PANELS={
'US':'Harvard Medical School|Stanford University|Johns Hopkins University|University of Pennsylvania|University of Michigan|University of Pittsburgh|Duke University|Yale University|Columbia University|University of Washington|University of Minnesota|University of Chicago|University of Maryland|University of North Carolina at Chapel Hill|University of Texas MD Anderson Cancer Center|University of California San Francisco|University of California Los Angeles|Vanderbilt University|University of Florida|University of Miami|Boston University|Emory University|Ohio State University|Northwestern University',
'CA':'University of Toronto|McGill University|University of British Columbia|University of Alberta|University of Calgary|McMaster University|University of Ottawa|University of Manitoba|University of Saskatchewan|Dalhousie University|University of Waterloo|Memorial University of Newfoundland',
'GB':'University of Oxford|University of Cambridge|Imperial College London|University College London|University of Edinburgh|University of Manchester|University of Glasgow|University of Birmingham|University of Bristol|University of Sheffield|University of Leeds|University of Liverpool|University of Nottingham|University of Southampton|Cardiff University|King’s College London',
'AU':'University of Sydney|University of Melbourne|University of Queensland|Monash University|University of Adelaide|University of Western Australia|University of New South Wales|Australian National University|University of Newcastle Australia|Deakin University|University of Tasmania|Griffith University',
'NZ':'University of Auckland|University of Otago','IE':'Trinity College Dublin|University College Dublin','SG':'National University of Singapore|Nanyang Technological University','ZA':'University of Cape Town|University of the Witwatersrand',
'TITLE':'cancer|breast cancer|lung cancer|colorectal cancer|gastric cancer|hepatocellular carcinoma|prostate cancer|diabetes|heart failure|cardiovascular|obesity|stroke|chronic kidney disease|Alzheimer|Parkinson|depression|anxiety|schizophrenia|pregnancy|COVID-19|HIV|asthma|surgery|pain|hypertension|sepsis|inflammation|autism|vaccine|multiple sclerosis|osteoporosis|tuberculosis'}
BASE='SRC:MED AND FIRST_PDATE:[2015-01-01 TO 2020-12-31] AND PUB_TYPE:"Journal Article"'
API='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'
def query(group,name):
    return BASE+' AND '+('TITLE' if group=='TITLE' else 'AFF')+':"'+name+'"'
def url(q,n,cursor='*'):
    return API+urllib.parse.urlencode(dict(query=q,format='json',pageSize=n,resultType='idlist',cursorMark=cursor))
lock=threading.Lock()
def fetch(u):
    for retry in range(4):
        try:
            with lock: time.sleep(0.45)
            raw=subprocess.check_output(['curl','-fsSL','--max-time','60',u])
            v=json.loads(raw)
            if 'hitCount' not in v: raise ValueError('missing count')
            return v,hashlib.sha256(raw).hexdigest()
        except (subprocess.CalledProcessError,ValueError):
            if retry==3: raise
            time.sleep(2**retry)
def collect(t):
    group,name,out=t
    file=out/(group+'-'+name.replace(' ','_')+'.json')
    q=query(group,name)
    if file.exists() and json.loads(file.read_text())['query']==q: return
    s=q+' AND PUB_TYPE:"Retracted Publication"'
    a=url(q,1)
    n,h=fetch(a)
    traces=[dict(url=a,sha256=h)]
    pmids=[]; cursor='*'
    while True:
        u=url(s,1000,cursor)
        r,h=fetch(u)
        traces.append(dict(url=u,sha256=h))
        for k in r['resultList']['result']:
            if k['source']!='MED' or not k['id'].isdigit(): raise ValueError(k)
            pmids.append(k['id'])
        if len(pmids)>=r['hitCount']: break
        if not r['resultList']['result'] or r['nextCursorMark']==cursor: raise ValueError('pagination')
        cursor=r['nextCursorMark']
    assert len(set(pmids))==len(pmids)==r['hitCount']<=n['hitCount'] and n['hitCount']>0
    data=dict(group=group,name=name,query=q,subset=s,total=n['hitCount'],count=r['hitCount'],pmids=sorted(pmids),receipts=traces,retrieved=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    file.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(group,name,n['hitCount'],r['hitCount'],flush=True)
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as tp:
        tasks=[tp.submit(collect,(g,n,out)) for g,l in PANELS.items() for n in l.split('|')]
        for task in tasks: task.result()
