# SPDX-License-Identifier: 0BSD
"""Trace only direct RePORTER publication links, preserving application IDs."""
import json, hashlib, time, subprocess
from xml.etree import ElementTree as ET
from datetime import datetime, timezone

def fetch(url, body=None):
    time.sleep(1.2)
    args=['curl','--fail','-sSL','--max-time','65','--retry','2',url]
    if body:
        args+=['-H','Content-Type: application/json','-d',json.dumps(body)]
    data=subprocess.check_output(args)
    print('SOURCE', datetime.now(timezone.utc).isoformat(), url, body, hashlib.sha256(data).hexdigest())
    return data

def nih(endpoint,**criteria):
    response=json.loads(fetch('https://api.reporter.nih.gov/v2/'+endpoint+'/search',dict(criteria=criteria,limit=500)))
    assert response['meta']['total']==len(response['results'])
    return response['results']

def trace(pmid):
    edges=nih('publications',pmids=[pmid])
    assert all(str(x['pmid'])==str(pmid) for x in edges)
    keys={(x['applid'],x['coreproject']) for x in edges}
    print('LINKS',pmid,sorted(keys,key=str))
    ids=sorted({i for i,c in keys if i})
    if ids:
        seen=set()
        for a in nih('projects',appl_ids=ids,exclude_subprojects=True):
            i=a['appl_id']
            assert i in ids and i not in seen and a['subproject_id'] is None
            if (i,a['core_project_num']) not in keys:
                continue
            seen.add(i)
            print('APPLICATION',pmid,i,a['project_num'],a['core_project_num'],a['fiscal_year'],a['award_amount'],a['organization']['org_name'])
        print('UNRESOLVED',sorted(set(ids)-seen))

def status(pmid):
    x=ET.fromstring(fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id='+str(pmid)+'&retmode=xml'))
    assert x.findtext('.//MedlineCitation/PMID')==str(pmid)
    print('GRANTS',[a.text for a in x.findall('.//GrantID')])
    print('TYPES',[a.text for a in x.findall('.//PublicationType')])
    print('NOTICES',[(a.get('RefType'),a.findtext('PMID')) for a in x.findall('.//CommentsCorrections')])

if __name__=='__main__':
    try:
        trace(22174909)
    finally:
        status(22174909)

if __name__=='__main__':
    # Candidate context only. Do not impute a project from the truncated grant.
    for a in nih('projects',project_nums=['U01CA113913'],fiscal_years=[2010,2011,2012],exclude_subprojects=True):
        if a['core_project_num']=='U01CA113913' and a['subproject_id'] is None:
            print('CONTEXT_ONLY',a['appl_id'],a['project_num'],a['fiscal_year'],
                  a['award_amount'],a['organization']['org_name'],a['project_title'])
