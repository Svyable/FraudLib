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
    assert sha(b)=='da26ae6486e1e5d4ed80e41ba6810548f143b67145223d8e43b834bd60a04882'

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
    assert sha(pdf)=='de659555224f7608ea1880b354cb1643539790b196c81b1a32d6cd35e2404ba6'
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
    for key in ['P30CA023108','U01CA196386']:
        try:
            a=json.loads(fetch('https://api.usaspending.gov/api/v2/awards/ASST_NON_'+key+'_075/'))
            print('AWARD',key,a['description'][:100],a['recipient']['recipient_name'],a['total_obligation'],a['period_of_performance'])
        except Exception as e:
            print('No award verified',key,str(e))
    r=requests.post('https://api.reporter.nih.gov/v2/publications/search',json={'criteria':{'pmids':[31765385]},'limit':500},timeout=45)
    print('NIH',r.status_code,r.text[:900])
    if r.ok:
        print('LINKS',[(x.get('coreproject'),x.get('applid')) for x in r.json()['results']])


def read_curves():
    # Months 1-12. At month 13 the sampling window intersects the legend.
    # Published at-risk rows, NEJMoa1504030 Fig 1A and 1C, N, I, N+I.
    counts=[[[316,292,271,177,170,160,147,136,132,124,106,86,50,38],[315,285,265,137,118,95,77,68,63,54,47,42,24,17],[314,293,275,219,208,191,173,164,163,151,137,116,65,54]],[[208,192,178,108,105,98,88,80,76,74,63,50,31,24],[202,183,166,82,72,59,44,39,35,31,26,22,12,8],[210,195,181,142,134,123,112,106,105,96,88,79,42,36]]]
    page=Path('docs/survival.html').read_text()
    record=json.loads(page.split('<script type="application/json" id="numbers">')[1].split('</script>')[0])
    assert record['risk']==counts
    for g,group in enumerate(counts):
        url='https://journals.plos.org/plosone/article/figure/image?size=original&id=10.1371/journal.pone.0224137.g00'+str(8+g)
        t=fetch(url)
        assert sha(t)==['f67d1c840666149572baff445e7c81b44d467d1a5fbfa321ecdb33cd809cf2da','7a3a0697319b00dbe0680746f9f4448b695caff36ef5e6dae90f9bb90e61d4c0'][g]
        for label,im in [('TIFF',Image.open(io.BytesIO(t))),('PDF',Image.open(f'fig-00{2+g}.png'))]:
            x=np.asarray(im.convert('RGB')).astype(int)
            assert im.size==(1909,1229)
            # Shared 100% and 0% anchors, in vertical pixel coordinates.
            one,zero=27.5,1052.5
            for c,row in enumerate(group):
                centers=[]
                observed=[]
                for m in range(1,13):
                    xc=round(201+81*(m+.5))
                    window=x[:1120,xc-12:xc+13]
                    ink=window[:,:,c]-np.delete(window,c,axis=2).max(2)>60
                    pos=np.where(ink.sum(1)>16)[0]
                    center=float(np.median(pos)) if len(pos) else None
                    centers.append(center)
                    observed.append((zero-center)/(zero-one) if center is not None else None)
                assert centers==record['pixels'][6*g+(3 if label=='PDF' else 0)+c]
                for month,o in enumerate(observed,1):
                    if o is None:
                        assert (g,c,month)==(0,2,11)
                        continue
                    shift = g==1 and c==1 and month>=9
                    assert (abs(o-row[month]/row[0])>.003)==shift
                    if shift:
                        assert abs(o-row[month+1]/row[0])<.003
                errors=[abs(o-n/row[0]) for o,n in zip(observed,row[1:]) if o is not None]
                print('CURVE',g,label,c,observed,len(errors),max(errors,default=None))

def audit():
    data=zlib.decompress(base64.b64decode(Path(__file__).with_name('papers.tsv.zlib.b64').read_text()))
    assert sha(data)=='da26ae6486e1e5d4ed80e41ba6810548f143b67145223d8e43b834bd60a04882'
    records=[l.split('\t') for l in data.decode().splitlines()]
    old={l.split()[0] for l in Path('evidence/nih-screen/cohort.tsv').read_text().splitlines()}
    assert len(set(r[0] for r in records)-old)==len(records)==1200
    assert sum(bool(r[4]) for r in records)==1143
    assert sum(len(r[4].split(',')) for r in records if r[4])==6609
    assert sum(int(r[5]) for r in records)==21523
    for n in [50,100,250,500,1000]:
        sub=[r for r in records if int(r[2])>=n and r[4]]
        print('COVERAGE',n,len(sub),sum(len(r[4].split(',')) for r in sub))

if __name__=='__main__':
    audit()
    if Path('measurements/results.jsonl').exists():
        summarize()
    replay()
    read_curves()
    subprocess.run(["python", str(Path(__file__).with_name("supplement_replay.py"))], check=True)
