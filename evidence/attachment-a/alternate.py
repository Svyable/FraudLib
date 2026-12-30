"""Recover additional publisher-linked figure URLs via the public NLM HTML."""
from sources import *
from urllib.parse import urlparse, urljoin
from html import unescape
def extra(pid):
    record=json.loads((out/(pid+'.json')).read_text())
    pmc=record['pmcid']
    for url in ['https://pmc.ncbi.nlm.nih.gov/articles/'+pmc+'/', 'https://pubmed.ncbi.nlm.nih.gov/'+pid+'/']:
        try:
            time.sleep(.7)
            html=get(url).text
            links=re.findall(r'<img[^>]*?\bsrc=["\x27]([^"\x27]+)',html,re.I)
            print("NLM",pid,len(html),len(links),[x[:130] for x in links if 'jpg' in x][:1])
            data=[]
            for link in links:
                link=urljoin(url,unescape(link))
                loc=urlparse(link)
                if loc.hostname!='cdn.ncbi.nlm.nih.gov' or loc.scheme!='https' or not re.search(r'\.(jpg|png|jpeg)$',loc.path,re.I):continue
                if 'thumb' in link or 'logo' in link:continue
                name=pid+'_'+pmc+'.nlm_'+loc.path.split('/')[-1]
                if not re.fullmatch('[a-zA-Z0-9_.-]+',name):continue
                raw=get(link).content
                (out/name).write_bytes(raw)
                data.append([name,link,hashlib.sha256(raw).hexdigest()])
            if data: return data
        except Exception:traceback.print_exc()
    return []
assets=json.loads((out/'assets.json').read_text())
for pid in ids:
    if not any(a and a[0].startswith(pid) for a in assets):
        for a in extra(pid):
            if a not in assets:
                assets.append(a)
                print('EXTRA',json.dumps(a))
save('assets',assets)
