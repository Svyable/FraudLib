"""Independent publication-to-application join."""
import requests
def query(kind,criteria):
    r=requests.post('https://api.reporter.nih.gov/v2/'+kind+'/search',json={'criteria':criteria,'limit':500},timeout=90)
    r.raise_for_status()
    return r.json()['results']
pubs=query('publications',{'pmids':[23956241,24691606,24470004,27044935]})
links=sorted(set((str(x['pmid']),x['coreproject'],int(x['applid'])) for x in pubs))
print('LINKS',links)
expected={8508189:('5U10CA037422-26',2013,2811894),8602887:('3U10CA021661-36S2',2013,37538),8396629:('3R01CA126857-06S1',2012,47225)}
for pmid in ('23956241','24691606'):
    assert (pmid,'U10CA037422',8508189) in links
    assert (pmid,'U10CA021661',8602887) in links
assert ('24470004','R01CA126857',8396629) in links
for x in query('projects',{'appl_ids':sorted(set(a for _,_,a in links))}):
    print('APP',x['appl_id'],x['project_num'],x['fiscal_year'],x['award_amount'],x['organization']['org_name'])
    if x['appl_id'] in expected:
        assert expected.pop(x['appl_id'])==(x['project_num'],x['fiscal_year'],x['award_amount'])
assert not expected
