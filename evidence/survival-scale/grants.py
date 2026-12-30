"""Verify the seven publication pointers and exact administrative values."""
from pathlib import Path
import json
import requests
data=json.loads(Path('docs/survival-scale.html').read_text().split('id="evidence">')[1].split('</script>')[0])
def query(endpoint,criteria):
    res=requests.post('https://api.reporter.nih.gov/v2/'+endpoint+'/search',
        json={'criteria':criteria,'limit':500},timeout=60)
    res.raise_for_status()
    return res.json()['results']

links=query('publications',{'pmids':list(map(int,data['pointers']))})
observed={(str(row['pmid']),int(row['applid'])): row['coreproject'] for row in links}
ids={int(row[0]):row for row in data['awards']}
assert len(ids)==7
for pmid,targets in data['pointers'].items():
    for app in targets:
        assert observed[pmid,app] in ids[app][1]
        print('POINTER',pmid,observed[pmid,app],app)
apps=query('projects',{'appl_ids':list(ids)})
assert set(ids)=={row['appl_id'] for row in apps}
for x in apps:
    _,num,fy,usd,date,label=ids[x['appl_id']]
    assert (num,int(fy),usd,date)==(x['project_num'],x['fiscal_year'],x['award_amount'],x['award_notice_date'][:10])
    print('AWARD',x['appl_id'],num,fy,usd,date)
for pid in data['pointers']:
    p=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':'SRC:MED AND EXT_ID:'+pid,'format':'json','resultType':'core'},timeout=45)
    p.raise_for_status()
    x=p.json()['resultList']['result'][0]
    assert str(x['id'])==pid
    types=x['pubTypeList']['pubType']
    assert not any(t.lower()=='retracted publication' for t in types)
    print('INDEX',pid,x['doi'],types,len(x.get('commentCorrectionList',{}).get('commentCorrection',[])))
