"""Retrieve the registry snapshot, retaining only public results and linkage modules."""
import gzip, json, time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

url = 'https://clinicaltrials.gov/api/v2/studies'
params = {'query.cond':'cancer', 'filter.advanced':
    'AREA[StudyType]INTERVENTIONAL AND AREA[HasResults]true AND (AREA[LeadSponsorClass]NIH OR AREA[CollaboratorClass]NIH)',
    'fields':'IdentificationModule,SponsorCollaboratorsModule,ConditionsModule,ReferencesModule,ResultsSection,LastUpdatePostDate',
    'pageSize':100, 'countTotal':'true'}
session = requests.Session()
session.mount('https://',HTTPAdapter(max_retries=Retry(total=5,backoff_factor=2,status_forcelist=(429,500,502,503,504))))
studies = {}
while True:
    res = session.get(url, params=params, timeout=100)
    if not res.ok:
        print(res.status_code,res.text[:300])
        res.raise_for_status()
    data = res.json()
    if not studies:
        print('eligible',data['totalCount'],res.headers.get('Date'))
    for row in data['studies']:
        p = row['protocolSection']
        sponsor = p['sponsorCollaboratorsModule']
        if not any(x.get('class')=='NIH' for x in [sponsor['leadSponsor'],*sponsor.get('collaborators',[])]):
            continue
        studies[p['identificationModule']['nctId']] = row
    print('unique',len(studies))
    if not data.get('nextPageToken'):
        break
    params['pageToken'] = data['nextPageToken']
    time.sleep(.35)
assert len(studies)>2000
with gzip.open('trials.json.gz','wt') as out:
    json.dump(studies,out,separators=(',',':'))
