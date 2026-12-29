"""Refresh the 157 application pointers in the published FraudLib research sample."""
import sys, json, gzip, argparse, subprocess, hashlib, datetime
from pathlib import Path
from collections import defaultdict
def snapshot():
    p=Path(__file__).resolve().parents[2]/'docs/observatory-data.gz'
    return json.loads(gzip.decompress(p.read_bytes()))['nih']
def project(h,updates=None,receipts=None,private=False):
    links=defaultdict(set)
    for p,k in h['links']:links[k].add(p)
    papers={p['pmid']:p for p in h['papers']}
    out=[]
    for a in h['applications']:
        k=a['id']
        if k not in links:continue
        if updates is not None:
            u=updates[k]
            if not (u['core_project_num']==a['core'] and u['subproject_id'] is None
                    and u['project_num']==a['number'] and u['fiscal_year']==a['fy']
                    and u['organization']['org_ipf_code']==a['ipf']
                    and type(u['award_amount'])==int and u['award_amount']>0):
                raise ValueError('reconcile application identity before replacement')
        roles=[dict(role='Contact PI' if x['contact']else 'PI',name=x['name'] if private else '',
                    id=str(x['id']))for x in a['pis']]
        refs=[]
        for pid in sorted(links[k]):
            x=papers[pid]
            if a['core'] not in x['cores']:raise ValueError('pointer project')
            refs.append(dict(doi=x['doi'],pmid=pid,url='https://pubmed.ncbi.nlm.nih.gov/'+pid+'/',
                     title=x['title'] if private else '',grantTag=a['core']))
        out.append(dict(id=str(k),core=a['core'],title=a['title'] if private else a['number'],currency='USD',
          amount=str(updates[k]['award_amount'] if updates is not None else a['usd']),org=a['org'],orgId=a['ipf'],
          start=str(a['fy']),end='',unit=a['dept'],people=roles,papers=refs,
          url='https://reporter.nih.gov/project-details/'+str(k)))
    if len(out)!=157:raise ValueError('reference cohort size')
    return dict(grants=out,receipts=receipts or [],scope='157 application IDs from the December 2026 discovery sample. Refresh amounts only. Project links and PI roles are frozen. Fiscal year is not the year of spending on a paper.')
def collect():
    h=snapshot()
    ids=sorted({n for _,n in h['links']})
    query={'criteria':{'appl_ids':ids,'exclude_subprojects':True,'fiscal_years':list(range(1980,2027))},
           'include_fields':'ApplId FiscalYear AwardAmount CoreProjectNum ProjectNum Organization SubprojectId'.split(),'limit':500}
    url='https://api.reporter.nih.gov/v2/projects/search'
    data=subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','75','--max-filesize','18000000',
                                 url,'-H','Content-Type: application/json','--data',json.dumps(query)])
    resp=json.loads(data)
    updates={z['appl_id']:z for z in resp['results']}
    if not (sorted(updates)==ids and len(ids)==len(resp['results'])==resp['meta']['total']):
        raise ValueError('incomplete agency response')
    return project(h,updates,[dict(url=url,query=query,sha256=hashlib.sha256(data).hexdigest(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat())])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--public',action='store_true',required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    args.out.write_text(json.dumps(collect(),ensure_ascii=False))
