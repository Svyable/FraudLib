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
    for i in (8,9,71,80):
        a=source(i)
        r,g,b=a.transpose(2,0,1)
        ink=(a.max(axis=2)<140)
        red=(r-b>35)
        blue=(b-r>35)
        print('GRID',i,a.shape,int(red.sum()),int(blue.sum()),[sorted(np.argsort(ink.sum(axis=d))[-10:].tolist()) for d in (0,1)])
        mask=np.where(red,2,np.where(blue,3,ink.astype(int)))
        im=Image.fromarray(mask.astype('uint8'),'P')
        im.putpalette([255,255,255,0,0,0,217,55,12,16,85,187])
        buf=io.BytesIO()
        im.save(buf,format='PNG',bits=2)
        print('MASK',i,base64.b64encode(buf.getvalue()).decode())
        p=figs[i][0]
        url=f'https://pmc-oa-opendata.s3.amazonaws.com/{p}.1/{p}.1.xml'
        doc=ET.fromstring(requests.get(url,timeout=35).content)
        print('METADATA',i,doc.findtext('.//article-id[@pub-id-type="pmid"]'),doc.findtext('.//article-title'),[x.text for x in doc.iter('award-id')])
        for f in doc.iter('fig'):
            if any(g.get('{http://www.w3.org/1999/xlink}href','?').split('.')[0] in figs[i][2] for g in f.iter('graphic')):
                print('LABEL',i,' '.join(f.itertext())[:250])
