"""Review public article assets. No experimental data inferred from image scores."""
import json, re, requests, cv2 as cv, numpy as np, base64, hashlib, fitz
from urllib.parse import urljoin,urlparse
from concurrent.futures import ThreadPoolExecutor
from html import unescape
cv.setNumThreads(1)
cv.setRNGSeed(82)
def digest(data):return hashlib.sha256(data).hexdigest()
def get(url):
    r=requests.get(url,timeout=18)
    return r
def preview(k,a,w=620):
    if a.shape[1]>w:a=cv.resize(a,(w,round(w*a.shape[0]/a.shape[1])),interpolation=cv.INTER_AREA)
    s=base64.b64encode(cv.imencode('.jpg',a,[cv.IMWRITE_JPEG_QUALITY,74])[1]).decode()
    for i in range(0,len(s),24000):print("SEE",k,s[i:i+24000])
assets={}
for name,url,h in json.load(open('docs/attachment-a.json'))['assets']:
    if name[:8] not in ['24569262','27418644']:continue
    key=('G' if name.startswith('245') else 'O')+name[-5]
    b=get(url).content
    assert digest(b)==h
    a=cv.imdecode(np.frombuffer(b,np.uint8),0)
    assets[key]=a
    print("ASSET",key,a.shape)
    preview(key,a,520)
def probe(item):
    k,url=item
    try:
        r=get(url)
        print('URL',k,r.status_code,len(r.content),r.url[:155],digest(r.content))
        if r.content.startswith(b'%PDF'):
            doc=fitz.open(stream=r.content,filetype='pdf')
            for p in doc:
                for ref,_,w,h,*_ in p.get_images():
                    if w*h>85000:
                        print('PDF',k,p.number,ref,w,h)
            return
        if not r.ok:return
        links=set(urljoin(r.url,unescape(x)) for x in re.findall(r'(?:src|href|content|data-large-src)=["\x27]([^"\x27]+)',r.text,re.I) if re.search(r'pdf|\.jpg|\.tif|supplement|\.zip|\.xlsx|\.fcs',x,re.I))
        for x in sorted(links):
            if not x.startswith('https://') or 'thumb' in x:continue
            print("LINK",k,x[:230])
            if '.pdf' in x.lower() and k.endswith('html') and urlparse(x).hostname in ('pmc.ncbi.nlm.nih.gov','cdn.ncbi.nlm.nih.gov','ashpublications.org'):probe((k+'pdf',x))
    except Exception as e:print('MISS',k,str(e)[:100])
def sources():
    urls=[]
    for k,pmc,doi in [('G','PMC4023420','10.1182/blood-2013-10-535088'),('O','PMC5034739','10.1182/blood-2016-03-707547')]:
        urls.extend([(k+'html',f'https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/'),(k+'ep',f'https://europepmc.org/articles/{pmc}?pdf=render'),(k+'ashhtml','https://doi.org/'+doi),(k+'supp',f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/supplementaryFiles')])
    with ThreadPoolExecutor(3) as pool:list(pool.map(probe,urls))
sources()
