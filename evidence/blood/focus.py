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
assets={};raw={}
for name,url,h in json.load(open('docs/attachment-a.json'))['assets']:
    if name[:8] not in ['24569262','27418644']:continue
    key=('G' if name.startswith('245') else 'O')+name[-5]
    b=get(url).content
    assert digest(b)==h
    a=cv.imdecode(np.frombuffer(b,np.uint8),0)
    assets[key]=a;raw[key]=b
    print("ASSET",key,a.shape)

from itertools import combinations
def hp(a):
    a=a.astype('f')
    return a-cv.GaussianBlur(a,(7,7),1.35)
def r(a,b):
    return round(float(np.corrcoef(a.ravel(),b.ravel())[0,1]),5)
from PIL import Image
import statistics,io
for p in json.load(open('docs/blood.json'))['pairs']:
    key=p['fig']
    w,h=p['w'],p['h']
    def region(pt):
        x,y=pt
        return assets[key][y:y+h,x:x+w]
    a,b=region(p['a']),region(p['b'])
    assert a.shape==b.shape==(h,w)
    im=Image.open(io.BytesIO(raw[key])).convert('L')
    def values(pt):
        x,y=pt
        return list(im.crop((x,y,x+w,y+h)).getdata())
    second=statistics.correlation(values(p['a']),values(p['b']))
    print('PAIR',p['id'],r(a,b),r(hp(a),hp(b)),round(second,5))
    assert abs(second-r(a,b))<.015
    if 'r' in p:
        assert abs(p['r']-r(a,b))<.0001 and abs(p['hp']-r(hp(a),hp(b)))<.0001
def residual(z):
    a=z.astype(float)
    return a-a.mean(0)-a.mean(1)[:,None]+a.mean()
def compare_rows():
    im=assets['O1']
    levels=[1952,1984,2015,2045,2075,2108]
    for i,j in combinations(range(6),2):
        def crop(x,y,w):return im[y:y+19,x:x+w]
        a=crop(69,levels[i],382)
        candidates=[]
        for dx in range(-4,5):
            for dy in range(-4,5):
                b=crop(69+dx,levels[j]+dy,382)
                candidates.append([r(a,b),dx,dy,r(residual(a),residual(b)),r(hp(a),hp(b))])
        print("ROWS",i,j,json.dumps(max(candidates)))
compare_rows()
# Multi-scale tissue comparison. Fit on the center, score the held-out ring.
def challenge(key,positions,w,h):
    im=assets[key]
    patches=[im[y:y+h,x:x+w] for x,y in positions]
    scores=[]
    for i,a in enumerate(patches):
        H,W=a.shape
        A=hp(a)
        c=8
        t=A[c:-c,c:-c]
        for flip in [False,True]:
            for rot in range(4):
                for scale in [.67,.8,.9,1.,1.1,1.25,1.5]:
                    for j,b in enumerate(patches):
                        if i>=j:continue
                        z=np.rot90(b[:,::-1] if flip else b,rot)
                        z=cv.resize(z,None,fx=scale,fy=scale)
                        if min(z.shape[0]-t.shape[0],z.shape[1]-t.shape[1])<0:continue
                        Z=hp(z)
                        _,fit,_,(u,v)=cv.minMaxLoc(cv.matchTemplate(Z,t,cv.TM_CCOEFF_NORMED))
                        if fit<.25:continue
                        X,Y=np.mgrid[:H,:W]
                        mask=((X<c)|(Y<c)|(X>=H-c)|(Y>=W-c))&(X+v-c>=0)&(Y+u-c>=0)&(X+v-c<z.shape[0])&(Y+u-c<z.shape[1])
                        if mask.sum()<200:continue
                        check=r(A[mask],Z[(X+v-c)[mask],(Y+u-c)[mask]])
                        scores.append([round(min(fit,check),5),i,j,flip,rot,scale,u,v,round(fit,5),check])
    print("CHALLENGE",key,len(scores),json.dumps(sorted(scores,reverse=True)[:5]))
challenge("G7",[(x,y) for y in [12,55,97,140,184] for x in [110,161,211,260,310,360,409]],41,37)
challenge("O1",[(x,y) for y in [1086,1144,1203,1262,1320] for x in [423,484,546,608]],53,51)
challenge("O6",[(341,149),(408,149),(341,213),(408,213)],62,45)

for doi in ['10.1182/blood-2013-10-535088','10.1182/blood-2016-03-707547']:
    for endpoint in ['https://api.openalex.org/works/https://doi.org/','https://pubpeer.com/api/publications/']:
        try:
            q=get(endpoint+doi)
            print('STATUS',endpoint,doi,q.status_code)
            if q.ok:
                z=q.json()
                if 'locations' in z:print('LOCATIONS',doi,[x['pdf_url'] for x in z['locations'] if x['pdf_url']],z['is_retracted'])
                else:print('PRIOR',list(z)[:10],z.get('total_comments'))
        except Exception as e:print('LIMIT',str(e)[:90])
