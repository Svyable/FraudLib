"""Match registry NIH identifiers to exact project cores. Never infer trial spending."""
import gzip, json, re, time, requests, collections
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

with gzip.open('trials.json.gz','rt') as f:
    studies=json.load(f)
by_core=collections.defaultdict(set)
for n,s in studies.items():
    for x in s['protocolSection']['identificationModule'].get('secondaryIdInfos',[]):
        if x.get('type')!='NIH':
            continue
        m=re.fullmatch(r'\d?([A-Z][A-Z0-9]{2}[A-Z]{2}\d{6})(?:-\d{2}[A-Z0-9]*)?',x['id'].strip().upper())
        if m:
            by_core[m[1]].add(n)
cores=sorted(by_core)
print('CORES',len(cores))
client=requests.Session()
client.mount('https://',HTTPAdapter(max_retries=Retry(total=4,allowed_methods=['POST'],backoff_factor=2,status_forcelist=(429,500,502,503,504))))
matched={}
for i in range(0,len(cores),45):
    batch=cores[i:i+45]
    print('batch',i)
    offset=0
    while True:
        r=client.post('https://api.reporter.nih.gov/v2/projects/search',
            json={'criteria':{'project_nums':batch},'include_fields':['CoreProjectNum','ApplId','ProjectNum'],
            'limit':500,'offset':offset},timeout=100)
        if r.status_code==400:
            print('FAILED',i,offset,r.text[:300])
            break
        r.raise_for_status()
        data=r.json()
        for x in data['results']:
            if x['core_project_num'] in batch:
                key=x['core_project_num']
                matched[key]=min(matched.get(key,x['appl_id']),x['appl_id'])
        time.sleep(1.1)
        offset+=len(data['results'])
        if offset>=data['meta']['total'] or not data['results']:
            break
for core,a in sorted(matched.items()):
    print('CORELINK',core,a,','.join(n[3:] for n in sorted(by_core[core])))
print('MATCHED',len(matched),len(set().union(*(by_core[c] for c in matched))))
