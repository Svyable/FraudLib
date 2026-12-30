"""Independent publication-to-application join."""
import requests
def query(kind,criteria):
    r=requests.post('https://api.reporter.nih.gov/v2/'+kind+'/search',json={'criteria':criteria,'limit':500},timeout=90)
    r.raise_for_status()
    return r.json()['results']
pubs=query('publications',{'pmids':[23956241,24691606,24470004,27044935]})
links=sorted(set((str(x['pmid']),x['coreproject'],int(x['applid'])) for x in pubs))
print('LINKS',links)
for x in query('projects',{'appl_ids':sorted(set(a for _,_,a in links))}):
    print('APP',x['appl_id'],x['project_num'],x['fiscal_year'],x['award_amount'],x['organization']['org_name'])
