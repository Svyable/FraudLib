# SPDX-License-Identifier: 0BSD
"""Independent exhaustive template search on the interiors of five by four dishes."""
import hashlib
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
base=Path(__file__).resolve().parent
pins={name:h for _,name,h in (s.split() for s in (base/'inputs.tsv').read_text().splitlines())}

def read(i):
    name=f'pone.0041171.g00{i}'
    file=base.parents[1]/'docs/colonies'/(name+'.jpg')
    assert hashlib.sha256(file.read_bytes()).hexdigest()==pins[name]
    return cv.imread(str(file),cv.IMREAD_GRAYSCALE)

a,b=read(1),read(7)
targets=[(189,154),(323,154),(189,279),(323,279)]
def find(src,u,v):
    tile=b[v-56:v+56,u-60:u+60]
    candidates=[]
    for w in range(55,86):
        z=cv.resize(src,(w,w),interpolation=cv.INTER_LINEAR)
        corr=cv.matchTemplate(tile,z,cv.TM_CCOEFF_NORMED)
        _,r,_,(i,j)=cv.minMaxLoc(corr)
        candidates.append((r,w,u-60+i,v-56+j))
    r,w,x,y=max(candidates)
    # Recalculate on a nearest-neighbor sample grid using a separate formula.
    idx=np.floor((np.arange(w)+.5)*50/w).astype(int)
    check=np.corrcoef(src[np.ix_(idx,idx)].ravel(),b[y:y+w,x:x+w].ravel())[0,1]
    return r,check,w,x,y

for i,x in enumerate([177,265,353,515,604]):
    for j,(u,v) in enumerate(targets):
        r,q,w,left,top=find(a[344:394,x-25:x+25],u,v)
        print(i,j,round(r,4),round(q,4),w,left,top)
        if (i,j) in {(1,0),(2,2)}:
            assert r>.95 and q>.90
        else:
            assert r<.50 and q<.55

def bars(im,baseline,windows,depth=220):
    return [baseline-int(np.where((im[baseline-depth:baseline,x:x+20]<120).sum(axis=1)>=17)[0][0]+baseline-depth)
            for x in windows]

one=bars(a,610,[222,272,322],160)
seven=bars(b,340,[509,581,655,728])
print('Bar heights (pixels)',one,seven)
assert one==[136,105,30] and seven==[215,75,81,16]
assert (one[2]+2)/(one[1]-2)<(seven[2]-2)/(seven[0]+2)
