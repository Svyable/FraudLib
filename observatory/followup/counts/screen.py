"""First-pass triage. Do not interpret an unreviewed cell as a discrepancy."""
import re,json,hashlib,concurrent.futures as cf,threading,time,sys
import xml.etree.ElementTree as ET
from collections import Counter
import requests
local=threading.local()
def get(url,params=None):
    if not hasattr(local,'session'):
        local.session=requests.Session()
    for i in range(3):
        try:
            r=local.session.get(url,params=params,timeout=18)
            if r.status_code in (403,404):return None
            r.raise_for_status()
            return r
        except requests.RequestException:
            time.sleep(2**i)
    return None
def ids():
    seen=set()
    for topic,limit in [('(TITLE_ABS:"variable selection" OR TITLE_ABS:"feature selection" OR TITLE_ABS:"model selection")',2000),('(TITLE_ABS:"simulation study" OR TITLE_ABS:"simulation studies" OR TITLE_ABS:"Monte Carlo simulations")',5000)]:
        query=topic+' AND OPEN_ACCESS:Y AND (simulations OR simulated) AND FIRST_PDATE:[2005-01-01 TO 2026-06-30]'
        cursor='*'
        for page in range(limit//1000):
            params=dict(query=query,format="json",pageSize=1000,cursorMark=cursor)
            url='https://www.ebi.ac.uk/europepmc/webservices/rest/search'
            r=get(url,params)
            if not r or not r.json().get('hitCount'):
                params['query']=query.replace(' AND (simulations OR simulated)','')
                query=params['query']
                r=get(url,params)
            if not r:break
            data=r.json()
            print('SEARCH',query,data.get('hitCount'),flush=True)
            for x in data['resultList']['result']:
                p=x.get('pmcid') or ''
                if re.fullmatch('PMC[0-9]+',p) and p not in seen and x.get('doi') and x.get('journalTitle') and x.get('source')=='MED':
                    seen.add(p)
                    yield p
            cursor=data.get('nextCursorMark')
            if not cursor:break
def text(e):
    return '' if e is None else ' '.join(''.join(e.itertext()).split())
sim=re.compile(r'\bsimulat|\bmonte[ -]carlo|\breplicat(?:ions|es)\b|\bdata.generating',re.I)
num=re.compile(r'(?<![\d.])(\d{1,4}\.\d{1,4})\s*(?:±|\+/-|\()\s*(\d{1,4}\.\d{1,4})(?![\d.])')
count=re.compile(r'number of|no\. of|#\s*(?:var|sel)|model size|false positives|true positives|selected (?:features|variables)|non.zero|estimated rank|cardinality|active (?:features|variables)',re.I)
sd=re.compile(r'standard deviations?|\bSDs?\b|std\.? dev',re.I)
def below(m,r):
    # Minimize (mu-k)(k+1-mu) over the entire rounding cell.
    a,b=10**len(m.split('.')[1]),10**len(r.split('.')[1])
    x=int(m.replace('.',''))%a
    if x==0:return False
    y=int(r.replace('.',''))
    return min(i*(2*a-i) for i in [2*x-1,2*x+1])*b*b>(2*y+1)**2*a*a
def scan(p):
    key=p+'.1'
    r=get(f'https://pmc-oa-opendata.s3.amazonaws.com/{key}/{key}.xml')
    if not r:return [p,'fetch']
    try:root=ET.fromstring(r.content)
    except ET.ParseError:return [p,'xml']
    if root.get('article-type') not in ('research-article','methods-article','brief-report'):return [p,'type']
    doi=text(root.find('.//article-id[@pub-id-type="doi"]'))
    if not doi:return [p,'doi']
    rows=[]
    for j,t in enumerate(root.findall('./body//table-wrap')):
        caption=text(t.find('caption'))
        context=caption+' '+text(t.find('table-wrap-foot'))
        if not sim.search(context):continue
        heads=' '.join(map(text,t.findall('.//thead')))
        if not t.findall('.//tbody'):continue
        flags=[];pairs=0
        for i,tr in enumerate(t.findall('.//tbody/tr')):
            for k,td in enumerate(tr):
                for m,r0 in num.findall(text(td)):
                    pairs+=1
                    if below(m,r0):flags.append([i,k,m,r0])
        hint=bool(count.search(context+' '+heads+' '+text(t)[:500]))
        rows.append([j,pairs,len(flags),int(hint),int(bool(sd.search(context+' '+heads))),flags[:4] if hint else []])
    return [p,'ok',doi,hashlib.sha256(r.content).hexdigest(),rows]
if __name__=='__main__':
    assert below('1.85','0.30') and not below('1.85','0.36') and not below('4.00','0.00')
    papers=list(ids()) if len(sys.argv)==1 else open(sys.argv[1]).read().split()
    if not papers:raise RuntimeError('empty search')
    print('N',len(papers),flush=True)
    with cf.ThreadPoolExecutor(10) as pool:
        records=list(pool.map(scan,papers))
    json.dump(records,open('manifest.json','w'),separators=(',',':'))
    print('STATUS',Counter(x[1] for x in records))
    tables=[t for x in records if x[1]=='ok' for t in x[4]]
    print('SUMMARY',len(tables),sum(t[1] for t in tables),sum(t[1]>0 for t in tables),sum(t[3] for t in tables),sum(t[3]*t[4] for t in tables))
    for x in records:
        if x[1]=='ok':
            for t in x[4]:
                if t[-1]: print('REVIEW',x[0],t)
    import gzip,base64
    payload=base64.b64encode(gzip.compress(open('manifest.json','rb').read(),mtime=0)).decode()
    for i in range(0,len(payload),3000):print('PACK',payload[i:i+3000])
