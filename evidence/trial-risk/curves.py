"""Harvest candidate risk rows from trial-linked open-access figures. OCR is a lead only."""
import concurrent.futures, gzip, hashlib, json, os, re, subprocess, time
import xml.etree.ElementTree as ET
import requests

def rows(text):
    result=[]
    for line in text.splitlines():
        for block in re.findall(r'(?<![\d.,])\b\d{1,5}(?:\s+\d{1,5}){3,}\b(?![.,]\d)',line):
            v=list(map(int,block.split()))
            if v[0]>0 and v[0]>v[-1] and v==sorted(v,reverse=True):
                result.append(v)
    return result

def fetch(p):
    base='https://pmc-oa-opendata.s3.amazonaws.com/'+p+'.1/'
    answer=[]
    try:
        response=requests.get(base+p+'.1.xml',timeout=25)
        response.raise_for_status()
        xml=ET.fromstring(response.content)
        ids=sorted(set(re.findall(r'NCT\d{8}',response.text)))
        for fig in xml.iter('fig'):
            caption=' '.join(fig.itertext())
            if not re.search(r'kaplan|survival|time to progression|cumulative incidence',caption,re.I):
                continue
            for image in fig.iter('graphic'):
                file=image.get('{http://www.w3.org/1999/xlink}href','')
                if not re.fullmatch(r'[\w.-]+',file):
                    continue
                url=base+file+('' if file.endswith('.jpg') else '.jpg')
                img=requests.get(url,timeout=25)
                if not img.ok:
                    answer.append([url,img.status_code])
                    continue
                txt=subprocess.run(['tesseract','stdin','stdout','--psm','6'],input=img.content,
                    stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=25,
                    env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode()
                answer.append([url,hashlib.sha256(img.content).hexdigest(),
                    bool(re.search(r'\brisk\b',txt,re.I)),rows(txt)])
        return [p,ids,answer,'ok']
    except Exception as e:
        return [p,[],answer,type(e).__name__]

def main():
    links={}
    with gzip.open('trials.json.gz','rt') as f:
        for n,s in json.load(f).items():
            for x in s['protocolSection'].get('referencesModule',{}).get('references',[]):
                if x.get('type') in ('RESULT','DERIVED') and str(x.get('pmid','')).isdigit():
                    links.setdefault(x['pmid'],[]).append(n)
    print('PMIDS',len(links))
    papers={}
    ids=sorted(links)
    for j in range(0,len(ids),65):
        q='SRC:MED AND OPEN_ACCESS:Y AND (TITLE_ABS:survival OR TITLE_ABS:Kaplan) AND ('+' OR '.join('EXT_ID:'+x for x in ids[j:j+65])+')'
        res=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':q,'pageSize':100,'format':'json'},timeout=45)
        res.raise_for_status()
        for x in res.json()['resultList']['result']:
            if x.get('pmcid') and x['id'] in links:
                papers[x['pmcid']]=[int(x.get('citedByCount',0)),x['id'],links[x['id']]]
        time.sleep(.2)
    print('OPEN',len(papers))
    selected=sorted(papers,key=lambda p:(-papers[p][0],p))[:500]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(fetch,selected))
    ok=[x for x in records if x[3]=='ok']
    matched=[x for x in ok if set(x[1]).intersection(papers[x[0]][2])]
    good=[(p,f) for p,_,figs,_ in matched for f in figs if len(f)==4 and f[2] and f[3]]
    print('XML',len(ok),'ID MATCH',len(matched),'FIGURES',len(good),'PAPERS',len(set(x[0] for x in good)))
    for p,f in good[:10]:
        print('CURVE',p,papers[p],f)
    with open('curves.json','w') as out:
        json.dump([papers,records],out)

if __name__=='__main__':
    main()
