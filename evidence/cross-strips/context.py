"""Inspect captions, editorial record and NIH links for pinned papers."""
import json, re, time, requests, hashlib
from xml.etree import ElementTree as ET
from pathlib import Path
from screen import get,bucket,root,read,preview,digest
import cv2 as cv,numpy as np
pairs=json.load(open('evidence/cross-strips/selected.json'))
keys=list(dict.fromkeys(h[i] for h in pairs for i in (1,4)))
pids={}
d={'sources':{},'pairs':[]}
def extract(k):
    folder=k.split('/')[0]
    pmc=folder.split('.')[0]
    x=get(bucket+folder+'/'+folder+'.xml')
    t=ET.fromstring(x)
    ids={e.get('pub-id-type'):e.text for e in t.find('front/article-meta').findall('article-id')}
    pid=ids['pmid']
    pids[pmc]=pid
    def clean(a):return ' '.join(''.join(a.itertext()).split()) if a is not None else ''
    print('PUB',pmc,pid,ids['doi'],clean(t.find('.//article-title'))[:200])
    for f in t.iter('fig'):
        for g in f.iter('graphic'):
            if g.get('{http://www.w3.org/1999/xlink}href','?').removesuffix('.jpg')==k.split('/')[1].removesuffix('.jpg'):
                print('CAPTION',k,clean(f)[:2400])
    print('ACK',pmc,clean(t.find('.//ack'))[:850],clean(t.find('.//funding-group'))[:500])
    b=get(bucket+k)
    (root/k.replace('/','_')).write_bytes(b)
    a=read(k)
    d['sources']['s'+str(keys.index(k))]=dict(url=bucket+k,sha256=digest(b),height=a.shape[0],width=a.shape[1],doi=ids['doi'],pmid=pid,xml=digest(x))
    print('FILE',k,digest(b),a.shape,digest(x))
    w=min(480,a.shape[1])
    small=cv.resize(a,(w,round(w*a.shape[0]/a.shape[1])),interpolation=cv.INTER_AREA)
    for i in range(0,len(small),320):preview(str(keys.index(k))+'p'+str(i//320),small[i:i+320])
for k in keys:
    try:extract(k)
    except Exception as e:print('MISS',k,str(e)[:110])
def info(pid):
    try:
        z=json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':'SRC:MED AND EXT_ID:'+pid,'format':'json','resultType':'core'}))['resultList']['result'][0]
        print('META',pid,json.dumps([z.get(k) for k in ['citedByCount','pubTypeList','commentCorrectionList','grantsList']])[:2200])
        r=json.loads(get('https://api.crossref.org/works/'+z['doi']))['message']
        print('CROSS',pid,json.dumps([r.get(k) for k in ['update-to','updated-by','relation']])[:500])
        r=json.loads(get('https://api.openalex.org/works/https://doi.org/'+z['doi']))
        print('OPEN',pid,r.get('is_retracted'))
    except Exception as e:print('LIMIT',pid,str(e)[:80])
def reporter(endpoint,query):
    time.sleep(1.1)
    r=requests.post('https://api.reporter.nih.gov/v2/'+endpoint+'/search',json={'criteria':query,'limit':500},timeout=35)
    r.raise_for_status()
    z=r.json()
    assert z['meta']['total']==len(z['results'])
    return z['results']
if pids:
    try:
        links=reporter('publications',{'pmids':list(map(int,pids.values()))})
        for r in links:print('GRANT',json.dumps([r['pmid'],r['coreproject'],r['applid']]))
        projects=reporter('projects',{'appl_ids':list(set(r['applid'] for r in links))})
        for r in projects:print('AWARD',json.dumps([r['appl_id'],r['project_num'],r['core_project_num'],r['fiscal_year'],r['organization']['org_name'],r['award_amount'],r['subproject_id']]))
    except Exception as e:print('REPORTER',str(e)[:160])
    for pid in pids.values():info(pid)

from replay import replay
for i,(_,a,x,y,b,u,v,*_) in enumerate(pairs):
    d['pairs'].append(dict(id='pair'+str(i),aFig='s'+str(keys.index(a)),bFig='s'+str(keys.index(b)),a=[x,y],b=[u,v],w=112,h=24))
print("DATA",json.dumps(d))
replay(d)
