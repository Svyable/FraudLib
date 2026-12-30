"""Independently read the frozen risk row candidates using sparse text segmentation."""
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, os, re, subprocess, io
from pathlib import Path
from PIL import Image
import requests

figs=json.loads(Path('docs/trial-figures.json').read_text())

def read(i):
    pmc,ids,url,digest,_,prior=figs[i]
    assert url.startswith('https://pmc-oa-opendata.s3.amazonaws.com/'+pmc+'.1/')
    r=requests.get(url,timeout=40)
    r.raise_for_status()
    if hashlib.sha256(r.content).hexdigest()!=digest:
        raise ValueError('Changed source')
    im=Image.open(io.BytesIO(r.content)).convert('RGB')
    w,h=im.size
    buf=io.BytesIO()
    im.resize((w*2,h*2)).save(buf,format='PNG')
    tsv=subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],input=buf.getvalue(),
        stdout=subprocess.PIPE,check=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'},timeout=60).stdout.decode()
    words=[]
    for line in tsv.splitlines()[1:]:
        fields=line.split('\t')
        if len(fields)!=12 or not fields[-1].strip():
            continue
        x,y,a,b=map(int,fields[6:10])
        words.append([round((x+a/2)/2),round((y+b/2)/2),fields[-1]])
    nums=[p for p in words if re.fullmatch(r'\d{1,5}',p[2])]
    recovered=[]
    for k,row in enumerate(prior):
        for x,y,t in nums:
            if int(t)!=row[0]:
                continue
            line=sorted(p for p in nums if p[0]>=x and abs(p[1]-y)<=max(2,h*.002))
            cells=line[:len(row)]
            if [int(p[2]) for p in cells]==row:
                recovered.append([k,cells])
                break
    print('DATA',i,w,h,len(recovered),[k for k,_ in recovered])
    if i in (8,9,71,80,50,44):
        print('WORDS',i,json.dumps(sorted(words,key=lambda p:p[1]),separators=(',',':')))
    return [i,w,h,recovered]

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(read,range(len(figs))))
    Path('readback.json').write_text(json.dumps(results))
