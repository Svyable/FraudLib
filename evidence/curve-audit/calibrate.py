"""Inspect axis projections and color segmentation before choosing landmarks."""
import hashlib,io,base64
import numpy as np
from PIL import Image
from read import figs
import requests,xml.etree.ElementTree as ET

def source(i):
    pmc,ids,url,digest,_,_=figs[i]
    r=requests.get(url,timeout=30)
    r.raise_for_status()
    assert hashlib.sha256(r.content).hexdigest()==digest
    return np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')).astype(int)

if __name__=='__main__':
    for i in [8,9,71]:
        a=source(i)
        im=Image.fromarray(a.astype('uint8'))
        im.thumbnail((1300,1200))
        buf=io.BytesIO()
        im.quantize(16).save(buf,format='PNG')
        print('PANEL',i,base64.b64encode(buf.getvalue()).decode())
        x=1002 if i==8 else 1054 if i==9 else 547
        for dx,dy in ([(0,0),(1961,0)] if i==8 else [(0,1632),(2013,1632)] if i==9 else [(0,0)]):
            crop=a[dy:dy+550,x+dx-3:x+dx+4] if i!=71 else a[1390:1720,x-3:x+4]
            print('PIX',i,dx,[(j+dy,tuple(map(int,c[3]))) for j,c in enumerate(crop) if c[3].min()<180][:60])
    for pmid in (38471061,41746629):
        r=requests.post('https://api.reporter.nih.gov/v2/publications/search',json={'criteria':{'pmids':[pmid]},'limit':500},timeout=55)
        print('PUB',pmid,[(x['coreproject'],x['applid']) for x in r.json()['results']][:20])
