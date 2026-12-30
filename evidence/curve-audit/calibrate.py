"""Inspect axis projections and color segmentation before choosing landmarks."""
import hashlib,io
import numpy as np
from PIL import Image
from read import figs
import requests

def source(i):
    pmc,ids,url,digest,_,_=figs[i]
    r=requests.get(url,timeout=30)
    r.raise_for_status()
    assert hashlib.sha256(r.content).hexdigest()==digest
    return np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')).astype(int)


def sample(a,x0):
    data=[]
    for m in range(1,25):
        x=round(x0+m*215.2/12)
        block=a[190:530,x-4:x+5,:]
        color=block[:,:,2]-block[:,:,0]
        pair=[]
        for mask in (color>100,color< -100):
            y=np.where(mask)[0]
            pair.append(round(float(np.median(y))+190,1) if y.size>=10 else None)
        data.append(pair)
    return data

def landmark(a,x):
    # Longest horizontal support in each color, independent of median pixel height.
    from collections import Counter
    counts=[Counter(),Counter()]
    for col in range(x-8,x+9):
        for y in range(300,500):
            r,g,b=map(int,a[y,col])
            if b>145 and max(r,g)<65:
                counts[0][y]+=1
            if r>120 and max(g,b)<65:
                counts[1][y]+=1
    return [[y for y in sorted(c) if c[y]==max(c.values())] for c in counts]

if __name__=='__main__':
    a=source(8)
    traces=[]
    for dx in (0,1961):
        y=np.where((a[100:1015,451+dx:465+dx,:].max(axis=2)<145).sum(axis=1)>9)[0]+100
        ticks=[int(np.median(z)) for z in np.split(y,np.where(np.diff(y)>1)[0]+1)]
        assert ticks==[218,375,532,691,849,1008]
        d=sample(a,571+dx)
        mode=landmark(a,1002+dx)
        print('MODE',dx,mode)
        print('START',dx,[(x,np.where(a[175:250,x+dx,:].min(axis=1)<90)[0].tolist()) for x in [572,579,587]])
        traces.append(dict(ticks=ticks,pixels=d,mode=mode))
    print('RESULT',json.dumps(traces,separators=(',',':')))
