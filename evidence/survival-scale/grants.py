import requests
ids=[8729052,11326650,8138193,10253251,11362155]
r=requests.post('https://api.reporter.nih.gov/v2/projects/search',json={'criteria':{'appl_ids':ids},'limit':10},timeout=60)
r.raise_for_status()
for x in r.json()['results']:
    print('AWARD',x['appl_id'],x.get('project_num'),x.get('fiscal_year'),x.get('award_amount'),x.get('award_notice_date'),x['organization'].get('org_name'))
for pid in [26930647,29649281,22039425,31765385]:
    p=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':'SRC:MED AND EXT_ID:'+str(pid),'format':'json','resultType':'core'},timeout=45)
    p.raise_for_status()
    x=p.json()['resultList']['result'][0]
    print('STATUS',pid,x.get('doi'),x.get('pubTypeList'),x.get('commentCorrectionList',{}).get('commentCorrection',[])[:1])
