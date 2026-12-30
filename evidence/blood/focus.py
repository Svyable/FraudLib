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
def evaluate(key,xy,x2,y2,w,h):
    im=assets[key]
    x,y=xy
    a=im[y:y+h,x:x+w]
    ans=[]
    for dx in range(-4,5):
        for dy in range(-4,5):
            u,v=x2+dx,y2+dy
            b=im[v:v+h,u:u+w]
            if b.shape!=a.shape:continue
            ans.append([r(a,b),r(hp(a),hp(b)),u,v])
    print('FIND',key,x,y,w,h,sorted(ans,reverse=True)[:2])
    R,H,u,v=max(ans)
    b=im[v:v+h,u:u+w]
    preview('match'+str(x),cv.resize(np.vstack([a,b,cv.absdiff(a,b)]),None,fx=min(5,730/w),fy=min(5,730/w),interpolation=0),730)
evaluate('O1',(69,2015),69,2045,382,19)
evaluate('O1',(73,2015),73,2045,180,19)
evaluate('O1',(288,2015),288,2045,162,19)
evaluate('G2',(341,115),397,167,37,23)
evaluate('G2',(285,115),285,167,37,23)
evaluate('G2',(356,116),412,168,21,19)
preview('O1labels',assets['O1'][1850:2160,:580])
preview('G2labels',cv.resize(assets['G2'][85:210,245:479],None,fx=3,fy=3,interpolation=0),710)
for key,pmc in [('G','4023420'),('O','5034739')]:
    try:
        txt=get('https://pmc.ncbi.nlm.nih.gov/articles/PMC'+pmc+'/').text
        for idx,s in enumerate(re.findall('<figcaption.*?</figcaption>',txt,re.S)):
            if idx==(1 if key=='G' else 0): print('FULL',key,re.sub('<[^>]*>','',s)[:2800])
    except Exception:pass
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
