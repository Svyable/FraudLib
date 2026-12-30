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


def sample(a,x0,top,bottom,dy=0):
    data=[]
    for m in range(1,61):
        x=round(x0+m*215.2/12)
        block=a[dy+190:dy+555,x-4:x+5,:]
        color=block[:,:,2]-block[:,:,0]
        pair=[]
        for mask in (color>100,color< -100):
            y=np.where(mask)[0]
            pair.append(round(float(np.median(y))+dy+190,1) if y.size>=10 else None)
        data.append(pair)
    return data

if __name__=='__main__':
    a=source(8)
    for dx in (0,1961):
        y=np.where((a[100:1015,451+dx:465+dx,:].max(axis=2)<145).sum(axis=1)>9)[0]+100
        print('TICKS',dx,y.tolist())
        d=sample(a,571+dx,218,1005)
        print('TRACE',dx,d)
        for x in (995,1002,1009):
            b=a[300:500,x+dx-4:x+dx+5]
            h=b[:,:,2]-b[:,:,0]
            print('READ',x+dx,[np.median(np.where(mask)[0])+300 for mask in [h>100,h< -100]])
    res=requests.post('https://api.reporter.nih.gov/v2/projects/search',json={'criteria':{'appl_ids':[11383577,9087307,11291204]},'limit':10},timeout=45)
    for x in res.json()['results']:
        print('AWARD',x['appl_id'],x['project_num'],x['organization']['org_name'],x['award_amount'],x['fiscal_year'])
