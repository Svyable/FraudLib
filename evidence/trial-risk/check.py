"""Second read by individual trial, separate from bulk search and screen."""
import requests, json, gzip, collections, re
from math import log,erfc,sqrt
from hashlib import sha256

def read(n):
    r=requests.get('https://clinicaltrials.gov/api/v2/studies/'+n,timeout=60)
    r.raise_for_status()
    s=r.json()
    p=s['protocolSection']
    print('ID',n,p['identificationModule']['briefTitle'],p['statusModule']['lastUpdatePostDateStruct'],sha256(r.content).hexdigest())
    print('REF',[(x.get('pmid'),x['type']) for x in p.get('referencesModule',{}).get('references',[]) if x['type']!='BACKGROUND'][:15])
    return s['resultsSection']

if __name__=='__main__':
    with gzip.open('trials.json.gz','rt') as f:
        data=json.load(f)
    titles=collections.Counter(m['title'] for s in data.values() for m in s['resultsSection'].get('baselineCharacteristicsModule',{}).get('measures',[]))
    print('TITLES',titles.most_common(10))
    for n in ['NCT00068770','NCT00331773','NCT00566852','NCT00931528','NCT00486525','NCT01485627','NCT01156142']:
        r=read(n)
        if n=='NCT01485627':
            b=r['baselineCharacteristicsModule']
            print('AGE',str(b)[:2400])
        for m in r['outcomeMeasuresModule']['outcomeMeasures']:
            for x in m.get('analyses',[]):
                if x.get('pValue') in ['0.11','0.008','0.025','0.49','0.2','0.0297']:
                    print('TEST',m['title'],x)
    for core in ('R01CA140419','U01CA062475','R01CA126857'):
        res=requests.post('https://api.reporter.nih.gov/v2/projects/search',json={'criteria':{'project_nums':[core]},'limit':100},timeout=60)
        res.raise_for_status()
        apps=[(x['project_num'],x['appl_id'],x['fiscal_year'],x['award_amount'],x['organization']['org_name'],x['project_title']) for x in res.json()['results'] if x['core_project_num']==core]
        print('AWARDS',core,len(apps),sorted(apps,key=lambda x:x[2])[:2])
