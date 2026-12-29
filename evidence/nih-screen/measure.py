# SPDX-License-Identifier: 0BSD
"""Geometric screen. Similarities include legends, controls and other expected reuse."""
from pathlib import Path
import concurrent.futures as cf
import hashlib
import json
import re
import threading
import time
import requests
import numpy as np
import cv2 as cv

pool = threading.local()
out = Path('measurements')
cv.setNumThreads(1)

def get(key):
    if not hasattr(pool, 'session'):
        pool.session = requests.Session()
    url = 'https://pmc-oa-opendata.s3.amazonaws.com/' + key + '.jpg'
    try:
        with pool.session.get(url, timeout=20, stream=True, allow_redirects=False) as r:
            if r.status_code != 200:
                return str(r.status_code), None
            b = r.raw.read(5000001)
        if len(b)>5000000 or not b.startswith(b'\xff\xd8'):
            return 'format', None
        im = cv.imdecode(np.frombuffer(b,np.uint8),0)
        if im is None:
            return 'decode', None
        return hashlib.sha256(b).hexdigest(), im
    except (requests.RequestException, OSError, cv.error) as e:
        return type(e).__name__, None

def features(im):
    # Suppress nearly blank neighborhoods. A textured plot can still pass.
    p,d = cv.SIFT_create(nfeatures=1150,contrastThreshold=.025).detectAndCompute(im,None)
    if d is None:
        return None
    return np.float32([k.pt for k in p]), d, im

def compare(a,b,same):
    if a is None or b is None:
        return []
    p,d,u = a
    q,e,v = b
    if min(len(d),len(e)) < 10:
        return []
    m = cv.FlannBasedMatcher(dict(algorithm=1,trees=3),dict(checks=40))
    pairs = m.knnMatch(d,e,k=4 if same else 2)
    votes = []
    for i,row in enumerate(pairs):
        if same:
            row = [z for z in row if np.linalg.norm(p[i]-q[z.trainIdx])>36]
        if len(row)>=2 and row[0].distance < .74*row[1].distance:
            j = row[0].trainIdx
            if not same or tuple(p[i]) < tuple(q[j]):
                votes.append((i,j))
    hits=[]
    for _ in range(3):
        if len(votes)<7:
            break
        x,y=zip(*votes)
        A,B=p[list(x)],q[list(y)]
        M,mask=cv.estimateAffinePartial2D(A,B,ransacReprojThreshold=2,maxIters=800)
        if M is None or mask.sum()<7:
            break
        keep=mask.ravel().astype(bool)
        votes=[z for z,k in zip(votes,keep) if not k]
        if not .45 < np.linalg.det(M[:,:2]) < 2.25:
            continue
        a1,b1=A[keep],B[keep]
        if cv.contourArea(cv.convexHull(a1))<280:
            continue
        w=cv.warpAffine(u,M,v.shape[::-1],borderMode=cv.BORDER_CONSTANT,borderValue=255)
        candidates=[]
        for X,Y in b1[::max(1,len(b1)//24)]:
            x,y=round(float(X)),round(float(Y))
            if min(x,y,v.shape[1]-x,v.shape[0]-y)<32:
                continue
            l,r=[im[y-32:y+32,x-32:x+32].astype(np.float32) for im in (w,v)]
            if min(l.std(),r.std())<9:
                continue
            hp=[t-cv.GaussianBlur(t,(7,7),1.6) for t in (l,r)]
            if min(t.std() for t in hp)<2:
                continue
            c,h=[float(cv.matchTemplate(i,j,cv.TM_CCOEFF_NORMED)[0,0]) for i,j in [(l,r),hp]]
            texture=float(((r>12)&(r<240)).mean())
            candidates.append((min(c,h)*min(1,texture/.72),c,h,texture,x,y))
        if candidates:
            best=max(candidates)
            hits.append([*[round(float(z),4) for z in best],len(a1),M.round(5).tolist()])
    return hits

def process(line):
    pmc,base,figs=line.split()
    assert re.fullmatch(r'PMC\d+',pmc) and re.fullmatch(r'p[a-z]+\.\d+',base)
    assert re.fullmatch(r'\d{3}(,\d{3})*',figs)
    cv.setRNGSeed(42)
    inputs={}
    fs=[]
    hits=[]
    for fig in figs.split(','):
        key=pmc+'.1/'+base+'.g'+fig
        h,im=get(key)
        inputs[fig]=h
        if im is not None:
            fs.append((fig,features(im)))
    for i,(f,a) in enumerate(fs):
        for g,b in fs[i:]:
            for row in compare(a,b,f==g):
                hits.append([row[0],base,f,g,*row[1:]])
    return [pmc,base,inputs,hits]

def main():
    out.mkdir(exist_ok=True)
    lines=Path(__file__).with_name('cohort.tsv').read_text().splitlines()
    hits=[]
    decoded=0
    with cf.ThreadPoolExecutor(5) as executor, (out/'results.jsonl').open('w') as log:
        for n,r in enumerate(executor.map(process,lines),1):
            print(json.dumps(r),file=log,flush=True)
            hits.extend(r[-1])
            decoded+=sum(len(h)==64 for h in r[2].values())
            if n%50==0:
                print('papers, decoded, regions',n,decoded,len(hits))
    print('total',len(lines),decoded,len(hits))
    print('Similarity measurements only. Common graphics, controls and annotation can match.')
    for z in sorted(hits,reverse=True)[:35]:
        print('REGION',json.dumps(z))
    if not decoded:
        raise RuntimeError('No source decoded')

if __name__=='__main__':
    main()
