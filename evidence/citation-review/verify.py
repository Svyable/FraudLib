# SPDX-License-Identifier: 0BSD
"""Independent audit of the archived screening result and its top pair."""
import json, hashlib, base64, zlib, io, subprocess
from pathlib import Path
from collections import Counter
from PIL import Image, ImageChops
import numpy as np
import requests

def sha(b):
    return hashlib.sha256(b).hexdigest()

def summarize():
    raw = Path('measurements/results.jsonl').read_bytes()
    assert sha(raw)=='b9d9480972133084b0d20f8d0c045b2ea0663b51e2c64167f7a35b792576d77d'
    old = {l.split()[0] for l in Path('evidence/nih-screen/cohort.tsv').read_text().splitlines()}
    rows = list(map(json.loads,raw.splitlines()))
    assert len(set(r[0][0] for r in rows)-old)==len(rows)==1200
    print('MISSING',Counter(h if len(h)!=64 else 'no standard figures' for _,h,inputs,_,_ in rows if not inputs))
    print('RANGE',min(r[0][2] for r in rows),max(r[0][2] for r in rows))
    manifest=[]
    best=[]
    for row,h,inputs,hits,caps in rows:
        assert all(len(d)==64 for d in inputs.values())
        manifest.append([*row,','.join(inputs),len(hits)])
        for hit in hits:
            if hit[2]!=hit[3] and hit[0]>.75:
                best.append([hit[0],hit[9],row[1],hit[2],hit[3],caps.get(hit[2],'')[:55],caps.get(hit[3],'')[:55]])
    print('CROSS',len(best))
    for v in sorted(best,reverse=True)[:18]:
        print('PAIR',json.dumps(v))
    b=''.join('\t'.join(map(str,r))+'\n' for r in manifest).encode()
    print('MANIFEST',sha(b))
    encoded=base64.b64encode(zlib.compress(b,9)).decode()
    for i in range(0,len(encoded),2000):
        print('BATCH',i,encoded[i:i+2000])

def fetch(url):
    r=requests.get(url,timeout=40)
    r.raise_for_status()
    print('SOURCE',url,len(r.content),sha(r.content))
    return r.content

def check(name,a,b):
    a,b=[i.convert('RGB') for i in [a,b]]
    print('SIZE',name,a.size,b.size)
    if a.size!=b.size:
        return
    d=ImageChops.difference(a,b)
    print('DIFF',name,d.getbbox(),d.getextrema(),int(np.any(np.asarray(d)>0,axis=-1).sum()))
    for i in [a,b]:
        x=np.asarray(i).astype(int)
        for c in [0,1,2]:
            m=(x[:,:,c]-np.delete(x,c,axis=2).max(2)>50)
            print('MASK',name,c,int(m.sum()),sha(m.tobytes())[:18])
    print('ROWS',name,[int(np.any(y>20,axis=-1).sum()) for y in np.array_split(np.asarray(d),12)])

def replay():
    root='https://journals.plos.org/plosone/article/'
    doi='10.1371/journal.pone.0224137'
    urls=['https://pmc-oa-opendata.s3.amazonaws.com/PMC6876842.1/pone.0224137.g00{}.jpg',
          root+'figure/image?size=original&id='+doi+'.g00{}']
    for name,url in zip(['PMC','TIFF'],urls):
        try:
            check(name,*[Image.open(io.BytesIO(fetch(url.format(i)))) for i in (8,9)])
        except Exception as e:
            print('Unavailable',name,str(e))
    pdf=fetch(root+'file?id='+doi+'&type=printable')
    Path('study.pdf').write_bytes(pdf)
    subprocess.run(['pdfimages','-f','15','-l','20','-png','study.pdf','fig'],check=True)
    images=[]
    for p in sorted(Path('.').glob('fig-*.png')):
        im=Image.open(p)
        if im.width>300:
            print('PDF_IMAGE',p,im.size)
            images.append(im)
    if len(images)>=2:
        check('PDF',*images[-2:])
    for key in ['P30CA023108','U01CA196386','R01LM012371','R01CA200994']:
        try:
            a=json.loads(fetch('https://api.usaspending.gov/api/v2/awards/ASST_NON_'+key+'_075/'))
            print('AWARD',key,a['description'][:100],a['recipient']['recipient_name'],a['total_obligation'],a['period_of_performance'])
        except Exception as e:
            print('No award verified',key,str(e))
    r=requests.post('https://api.reporter.nih.gov/v2/publications/search',json={'criteria':{'pmids':[31765385]},'limit':500},timeout=45)
    print('NIH',r.status_code,r.text[:900])
    if r.ok:
        print('LINKS',[(x.get('coreproject'),x.get('appl_id')) for x in r.json()['results']])

if __name__=='__main__':
    if Path('measurements/results.jsonl').exists():
        summarize()
    replay()
