"""Recover all matched pairs, verify source digests, and inspect label context."""
import json, gzip, base64
from pathlib import Path
from screen import get,scan,text,num,count,sd,below,cf,ET
records=json.loads(gzip.decompress(base64.b64decode(Path('sample.b64').read_bytes())))
def recover(x):
    p,_,doi,digest,rows=x
    key=p+'.1'
    r=get(f'https://pmc-oa-opendata.s3.amazonaws.com/{key}/{key}.xml')
    import hashlib
    if r is None or hashlib.sha256(r.content).hexdigest()!=digest:
        return [p,'missing']
    root=ET.fromstring(r.content)
    tables=root.findall('./body//table-wrap')
    out=[]
    for j,n,nf,h,d,_ in rows:
        if not n:continue
        t=tables[j]
        heads=' '.join(map(text,t.findall('.//thead')))
        cap=text(t.find('caption'))+' '+text(t.find('table-wrap-foot'))
        pairs=[]
        for i,tr in enumerate(t.findall('.//tbody/tr')):
            for k,td in enumerate(tr):
                for m,s in num.findall(text(td)):
                    pairs.append([i,k,m,s])
        assert n==len(pairs)
        if nf and h:
            print('LABEL',p,j,doi,cap[:240],heads[:175],flush=True)
        out.append([j,pairs])
    return [p,out]
with cf.ThreadPoolExecutor(6) as pool:
    result=list(pool.map(recover,[x for x in records if x[1]=='ok' and any(t[1] for t in x[4])]))
payload=base64.b64encode(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0)).decode()
for i in range(0,len(payload),3000):print('CELLS',payload[i:i+3000])
