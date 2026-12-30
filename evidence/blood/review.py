"""Review public article assets. No experimental data inferred from image scores."""
import json, re, requests, cv2 as cv, numpy as np, base64, hashlib, fitz
from urllib.parse import urljoin,urlparse
from concurrent.futures import ThreadPoolExecutor
from html import unescape
cv.setNumThreads(1)
cv.setRNGSeed(82)
def digest(data):return hashlib.sha256(data).hexdigest()
def get(url):
    r=requests.get(url,timeout=18)
    return r
def preview(k,a,w=620):
    if a.shape[1]>w:a=cv.resize(a,(w,round(w*a.shape[0]/a.shape[1])),interpolation=cv.INTER_AREA)
    s=base64.b64encode(cv.imencode('.jpg',a,[cv.IMWRITE_JPEG_QUALITY,74])[1]).decode()
    for i in range(0,len(s),24000):print("SEE",k,s[i:i+24000])
assets={}
for name,url,h in json.load(open('docs/attachment-a.json'))['assets']:
    if name[:8] not in ['24569262','27418644']:continue
    key=('G' if name.startswith('245') else 'O')+name[-5]
    b=get(url).content
    assert digest(b)==h
    a=cv.imdecode(np.frombuffer(b,np.uint8),0)
    assets[key]=a
    print("ASSET",key,a.shape)
    preview(key,a,520)
def probe(item):
    k,url=item
    try:
        r=get(url)
        print('URL',k,r.status_code,len(r.content),r.url[:155],digest(r.content))
        if r.content.startswith(b'%PDF'):
            doc=fitz.open(stream=r.content,filetype='pdf')
            for p in doc:
                for ref,_,w,h,*_ in p.get_images():
                    if w*h>85000:
                        print('PDF',k,p.number,ref,w,h)
            return
        if not r.ok:return
        if k.endswith('supp'):print("SUP",r.text[:300])
        if k.endswith('html'):
            print('CAP',k,re.findall(r'<figcaption.*?</figcaption>',r.text,re.S) and [re.sub('<[^>]*>','',x)[:800] for x in re.findall(r'<figcaption.*?</figcaption>',r.text,re.S)])
            for line in r.text.splitlines():
                if 'pdf' in line.lower() and len(line)<650:print('REF',k,line[:430])
        links=set(urljoin(r.url,unescape(x)) for x in re.findall(r'(?:src|href|content|data-large-src)=["\x27]([^"\x27]+)',r.text,re.I) if re.search(r'pdf|\.jpg|\.tif|supplement|\.zip|\.xlsx|\.fcs',x,re.I))
        for x in sorted(links):
            if not x.startswith('https://') or 'thumb' in x:continue
            print("LINK",k,x[:230])
            if '.pdf' in x.lower() and k.endswith('html') and urlparse(x).hostname in ('pmc.ncbi.nlm.nih.gov','cdn.ncbi.nlm.nih.gov','ashpublications.org'):probe((k+'pdf',x))
    except Exception as e:print('MISS',k,str(e)[:100])
def sources():
    urls=[('Gsup','https://ars.els-cdn.com/content/image/1-s2.0-S0006497120356299-mmc1.pdf'),('Gfirst','https://citeseerx.ist.psu.edu/document?doi=c0442c08ccd9e3af59342ebe81919c255679ce30&repid=rep1&type=pdf'),('Osup','https://ars.els-cdn.com/content/image/1-s2.0-S0006497120341197-mmc1.pdf')]
    for k,pmc,doi in [('G','PMC4023420','10.1182/blood-2013-10-535088'),('O','PMC5034739','10.1182/blood-2016-03-707547')]:
        urls.extend([(k+'html',f'https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/'),(k+'ep',f'https://europepmc.org/articles/{pmc}?pdf=render'),(k+'ashhtml','https://doi.org/'+doi),(k+'supp',f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/supplementaryFiles')])
    with ThreadPoolExecutor(3) as pool:list(pool.map(probe,urls))
sources()
from itertools import combinations
def hp(a):
    a=a.astype('f')
    return a-cv.GaussianBlur(a,(7,7),1.35)
def r(a,b):
    return round(float(np.corrcoef(a.ravel(),b.ravel())[0,1]),5)
def group(name,key,positions,w,h):
    im=assets[key]
    for i,j in combinations(range(len(positions)),2):
        x,y=positions[i];u,v=positions[j]
        a=im[y:y+h,x:x+w]
        b=im[v:v+h,u:u+w]
        print('REGION',name,i,j,r(a,b),r(hp(a),hp(b)))
group('G7B','G7',[(36,248),(139,248),(239,248),(139,317),(239,317)],60,48)
group('G7tl','G7',[(37,249),(140,249),(240,249),(140,318),(240,318)],27,18)
group('G7br','G7',[(71,272),(174,272),(274,272),(174,341),(274,341)],21,19)
group('G7tr','G7',[(71,249),(174,249),(274,249),(174,318),(274,318)],21,18)
group('G2C','G2',[(286,110),(341,110),(396,110),(286,162),(341,162),(396,162)],38,31)
group('O1D','O1',[(x,y) for y in [1086,1144,1203,1262,1320] for x in [423,484,546,608]],53,51)
group('O6D','O6',[(341,149),(408,149),(341,213),(408,213)],62,45)
group('G7A','G7',[(x,y) for y in [12,55,97,140,184] for x in [110,161,211,260,310,360,409]],41,37)
preview('blot',assets['O1'][1940:2138,55:461])
preview('micro',assets['O1'][1080:1380,415:672])
preview('G7big',cv.resize(assets['G7'][245:368,32:303],None,fx=3,fy=3,interpolation=0),830)
preview('G2big',cv.resize(assets['G2'][100:204,279:440],None,fx=4,fy=4,interpolation=0),700)
for doi in ['10.1182/blood-2013-10-535088','10.1182/blood-2016-03-707547']:
    try:
        z=get('https://api.datacite.org/dois?query=relatedIdentifiers.relatedIdentifier:%22'+doi+'%22')
        print('RELATED',doi,z.status_code,z.json()['meta']['total'],[x['id'] for x in z.json()['data']])
        q=get('https://api.openalex.org/works/https://doi.org/'+doi)
        print('LOCATIONS',doi,q.status_code,[x['pdf_url'] for x in q.json()['locations'] if x['pdf_url']],q.json()['is_retracted'])
    except Exception as e:print('LIMIT',str(e)[:100])
# SIFT similarities from keypoint scale and orientation, refined on clustered votes.
from collections import defaultdict
def scan(assets):
    names=sorted(assets)
    images=[assets[k] for k in names]
    matcher=cv.SIFT_create(nfeatures=3400,contrastThreshold=.012)
    points=[]; features=[]
    for flip in (0,1):
        for i,a in enumerate(images):
            k,d=matcher.detectAndCompute(cv.flip(a,1) if flip else a,None)
            if d is None:continue
            points.extend((i,flip,complex(*p.pt),p.size,np.radians(p.angle)) for p in k)
            features.append(d)
    d=np.vstack(features)
    index=cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=96))
    hist=defaultdict(list)
    for ms in index.knnMatch(d[:len(d)//2],d,k=9):
        i,f,x,s,t=points[ms[0].queryIdx]
        if f:continue
        for m in ms:
            j,g,y,u,v=points[m.trainIdx]
            if i>j or m.distance>265 or not .42<u/s<2.4:continue
            z=complex(images[j].shape[1]-1-y.real,y.imag) if g else y
            if i==j and (abs(z-x)<36 or z.real<x.real):continue
            a=(u/s)*np.exp(1j*(v-t))
            p=complex(round(x.real/100),round(x.imag/100))*100
            q=y+a*(p-x)
            key=(i,j,g,p,round(q.real/12),round(q.imag/12),round(np.log(u/s)*4),round(np.angle(a)*5))
            hist[key].append([x.real,x.imag,y.real,y.imag])
    results=[]
    for (i,j,g,*_),pairs in hist.items():
        if len(pairs)<4:continue
        data=np.unique(np.float32(pairs),axis=0)
        if len(data)<4:continue
        M,mask=cv.estimateAffinePartial2D(data[:,:2].copy(),data[:,2:].copy(),ransacReprojThreshold=1.8)
        if M is None or mask.sum()<4:continue
        pts=data[mask.ravel()>0,:2]
        if np.linalg.norm(np.ptp(pts,axis=0))<15:continue
        x,y=np.round(pts.mean(0)).astype(int)
        A=images[i]; B=images[j]
        if g:B=cv.flip(B,1)
        u,v=M@[x,y,1]
        scale=np.linalg.norm(M[0,:2])
        if not .4<scale<2.5:continue
        w=int(min(35,x,y,A.shape[1]-x,A.shape[0]-y,min(u,v,B.shape[1]-u,B.shape[0]-v)/scale))
        if w<12:continue
        T=M.copy()
        T[:,2]=M@[x-w,y-w,1]
        a=A[y-w:y+w,x-w:x+w]
        b=cv.warpAffine(B,T,(2*w,2*w),flags=cv.WARP_INVERSE_MAP|cv.INTER_LINEAR)
        def hp(z):
            z=z.astype('f')
            z=z-cv.GaussianBlur(z,(9,9),1.7)
            return z-z.mean(0)-z.mean(1)[:,None]+z.mean()
        r=np.corrcoef(a.ravel(),b.ravel())[0,1]
        h=np.corrcoef(hp(a).ravel(),hp(b).ravel())[0,1]
        score=float(np.sqrt(mask.sum())*max(0,h)*max(0,r)*np.mean((a>5)&(a<245)))
        results.append((score,[names[i],names[j],g,int(x),int(y),w,round(u,1),round(v,1),round(scale,4),round(r,4),round(h,4),int(mask.sum()),M.tolist()],a,b))
    for n,(s,meta,a,b) in enumerate(sorted(results,key=lambda x:-x[0])[:100]):
        print("MATCH",n,json.dumps(meta))
        preview("m"+str(n),np.hstack([a,b]))
scan(assets)
