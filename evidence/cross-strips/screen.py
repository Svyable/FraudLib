"""Exploratory cross-paper discovery. Grouping by last author text is for search only."""
import cv2 as cv, numpy as np, requests, hashlib, re, time, json, base64, threading
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
cv.setNumThreads(1)
cv.setRNGSeed(82)
bucket='https://pmc-oa-opendata.s3.amazonaws.com/'
root=Path('scratch-screen')
root.mkdir(exist_ok=True)
local=threading.local()
def get(url,**kw):
    if not hasattr(local,'s'):local.s=requests.Session()
    r=local.s.get(url,timeout=25,**kw)
    r.raise_for_status()
    return r.content
def digest(b):return hashlib.sha256(b).hexdigest()
def select():
    groups=defaultdict(list)
    seen=set()
    api='https://www.ebi.ac.uk/europepmc/webservices/rest/search'
    for journals in ['(JOURNAL:"Oncotarget" OR JOURNAL:"Cancers" OR JOURNAL:"Cell Death Dis" OR JOURNAL:"J Exp Clin Cancer Res" OR JOURNAL:"Mol Cancer")','(JOURNAL:"PLoS One" OR JOURNAL:"Int J Mol Sci" OR JOURNAL:"Sci Rep")','IN_EPMC:Y']:
        query='SRC:MED AND '+journals+' AND (TITLE_ABS:cancer OR TITLE_ABS:tumor OR TITLE_ABS:carcinoma) AND PUB_TYPE:"Research Support, N.I.H., Extramural" AND IN_PMC:Y AND FIRST_PDATE:[2007-01-01 TO 2023-12-31] AND (TITLE_ABS:apoptosis OR TITLE_ABS:proliferation OR TITLE_ABS:invasion OR TITLE_ABS:metastasis) NOT PUB_TYPE:"Retracted Publication" NOT PUB_TYPE:"Review"'
        cursor='*'
        for page in range(7):
            try:
                z=json.loads(get(api,params=dict(query=query+' sort_cited:y',cursorMark=cursor,format='json',pageSize=1000,resultType='lite')))
                print('PAGE',page,z['hitCount'])
                for a in z['resultList']['result']:
                    k=a.get('pmcid','')
                    if not re.fullmatch(r'PMC\d+',k) or k in seen or not a.get('doi'):continue
                    seen.add(k)
                    last=a.get('authorString','').strip('. ').split(', ')[-1]
                    if not re.fullmatch('[A-Za-z-]+ [A-Z]{1,4}',last):continue
                    groups[last].append([k,a['id'],a['doi'],a['citedByCount']])
                if not z.get('nextCursorMark') or cursor==z['nextCursorMark']:break
                cursor=z['nextCursorMark']
                time.sleep(.4)
            except Exception as e:print("SEARCH",str(e)[:90]);break
    print('UNIVERSE',len(seen))
    return sorted([v[:24] for v in groups.values() if len(v)>=4],key=lambda v:-len(v))[:32]
def inventory(row):
    k,pmid,doi,n=row
    pre=k+'.1/'
    try:
        x=get(bucket+pre+k+'.1.xml')
        tree=ET.fromstring(x)
        if doi.lower() not in [str(e.text).lower() for e in tree.findall('.//article-id') if e.get('pub-id-type')=='doi']:return []
        if tree.attrib.get('article-type')!='research-article':return []
        data=[]
        for f in tree.iter('fig'):
            cap=' '.join(''.join(f.itertext()).split())
            if not re.search('blot|lysate|actin|GAPDH|immuno|protein|migration|invasion|staining|microscop|histolog|colonies|xenograft|tumor growth',cap,re.I):continue
            for g in f.iter('graphic'):
                key=g.get('{http://www.w3.org/1999/xlink}href','')
                if not re.fullmatch(r'[\w.-]+',key):continue
                if not key.lower().endswith('.jpg'):key+='.jpg'
                data.append([pre+key,cap[:240]])
        return data[:10]
    except Exception:return []
def fetch(item):
    key,cap=item
    try:
        b=get(bucket+key)
        if not b.startswith(b'\xff\xd8') or len(b)>7000000:return
        im=cv.imdecode(np.frombuffer(b,np.uint8),0)
        if im is None or im.size>7000000:return
        (root/key.replace('/','_')).write_bytes(b)
        return [key,digest(b),*im.shape]
    except Exception:return
def read(k):return cv.imread(str(root/k.replace('/','_')),0)
def preview(k,a):
    print('VIEW',k,base64.b64encode(cv.imencode('.jpg',a,[cv.IMWRITE_JPEG_QUALITY,82])[1]).decode())
def compare(keys):
    desc=[];loc=[];images=[read(k) for k in keys]
    for i,a in enumerate(images):
        # Sliding 112 x 24 windows with multiple density peaks.
        for y in range(0,a.shape[0]-23,5):
            z=a[y:y+24]
            line=z.mean(0).astype('f')
            lo=cv.erode(line,np.ones((19,1),np.uint8)).ravel()
            hi=cv.dilate(line,np.ones((19,1),np.uint8)).ravel()
            use=np.flatnonzero((hi-lo>24)&(line>25)&(line<231))[::9]
            for x in use:
                if x+112>a.shape[1]:continue
                b=z[:,x:x+112]
                if np.count_nonzero((b>10)&(b<240))<1080:continue
                d=cv.resize(b,(14,4),interpolation=cv.INTER_AREA).astype('f')
                d-=d.mean()
                desc.append(d.ravel()/(np.linalg.norm(d)+1e-6))
                loc.append((i,int(x),y))
    if len(desc)<12:return []
    d=np.stack(desc)
    hits={}
    for ms in cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=48)).knnMatch(d,d,k=9):
        i,x,y=loc[ms[0].queryIdx]
        for m in ms:
            j,u,v=loc[m.trainIdx]
            if m.distance>.58:break
            if keys[i].split('/')[0]==keys[j].split('/')[0]:continue
            A=images[i][y:y+24,x:x+112];B=images[j]
            U=max(0,u-9);V=max(0,v-5)
            _,r,_,(s,t)=cv.minMaxLoc(cv.matchTemplate(B[V:v+29,U:u+121],A,cv.TM_CCOEFF_NORMED))
            if r<.81:continue
            b=B[V+t:V+t+24,U+s:U+s+112]
            def hp(z):
                z=z.astype('f')
                z-=cv.GaussianBlur(z,(9,9),1.6)
                return z-z.mean(0)-z.mean(1)[:,None]+z.mean()
            q=np.corrcoef(hp(A).ravel(),hp(b).ravel())[0,1]
            if not q>.38:continue
            score=r*q*(.25+np.mean((A>15)&(A<235)))
            k=tuple(sorted((i,j)))
            hits[k]=max(hits.get(k,[-1]),[round(float(score),5),keys[i],x,y,keys[j],U+s,V+t,round(r,5),round(float(q),5)])
            break
    return sorted(hits.values(),reverse=True)
def main():
    groups=select()
    rows=sum(groups,[])
    print('SELECT',len(rows))
    with ThreadPoolExecutor(6) as pool:
        inv=dict(zip([r[0] for r in rows],pool.map(inventory,rows)))
        count=0;allhits=[];receipt=[]
        for n,group in enumerate(groups):
            tasks=sum([inv[r[0]] for r in group],[])
            files=[x for x in pool.map(fetch,tasks) if x]
            keys=[x[0] for x in files]
            count+=len(keys)
            receipt.append([group,files])
            print('BATCH',n,len(group),len(tasks),len(keys),len(set(k.split('/')[0] for k in keys)))
            hits=compare(keys)
            allhits.extend(hits)
            for h in hits[:6]:print("HIT",n,json.dumps(h))
            (root/'receipts.json').write_text(json.dumps(receipt))
            (root/'matches.json').write_text(json.dumps(allhits))
    print('TOTAL',count,len(allhits))
    for i,h in enumerate(sorted(allhits,reverse=True)[:60]):
        print('BEST',i,json.dumps(h))
        _,a,x,y,b,u,v,*_=h
        def roi(k,x,y):return cv.copyMakeBorder(read(k),32,32,32,32,cv.BORDER_CONSTANT,value=255)[y:y+88,x:x+176]
        preview('r'+str(i),np.vstack([roi(a,x,y),roi(b,u,v)]))
if __name__=='__main__':main()
