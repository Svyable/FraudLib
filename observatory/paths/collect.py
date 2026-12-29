"""Refresh linked records in a separate, private scratch directory."""
import json, gzip, re, time, hashlib, subprocess, sys, datetime
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
BASE = json.loads(gzip.decompress((ROOT/'docs/observatory-data.gz').read_bytes()))
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True,exist_ok=True)
receipts = []
def fetch(url, payload=None):
    key = hashlib.sha256((url + json.dumps(payload)).encode()).hexdigest()
    cached = OUT / (key + '.raw')
    if not cached.exists():
        cmd = ['curl','--fail','-sSL','--max-time','100','--retry','3',url]
        if payload is not None:
            cmd += ['-H','Content-Type: application/json','-d',json.dumps(payload)]
        raw = subprocess.check_output(cmd)
        cached.write_bytes(raw)
        time.sleep(1.1)
    data = cached.read_bytes()
    receipts.append(dict(url=url,body=payload,sha256=hashlib.sha256(data).hexdigest(),
                         utc=datetime.datetime.fromtimestamp(cached.stat().st_mtime,datetime.timezone.utc).isoformat()))
    return data

def nih(endpoint, **criteria):
    response=json.loads(fetch('https://api.reporter.nih.gov/v2/'+endpoint+'/search',
                              dict(criteria=criteria,limit=500)))
    rows = response['results']
    assert response['meta']['total']==len(rows)
    return rows

def orcid(v):
    v = v.split('/')[-1].replace('-','')
    if not re.fullmatch(r'[0-9]{15}[0-9X]', v): return None
    s=0
    for k in v[:15]: s=(s+int(k))*2
    return v if '0123456789X'[(12-s%11)%11]==v[-1] else None

ns = defaultdict(set)
for study in BASE['cms']['studies']:
    for ref in study['references']:
        if ref['explicit']: ns[ref['pmid']].add(study['id'])
targets = sorted(set(ns)|{'28759400','36350591','37811114'})
all_ids = sorted(set(targets)|{p['pmid'] for p in BASE['nih']['papers']})
tree=ET.fromstring(fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id='+','.join(all_ids)+'&retmode=xml'))
records={x.findtext('MedlineCitation/PMID'):x for x in tree}
assert sorted(records)==all_ids and len(records)==len(tree)
papers=[]
same=defaultdict(list)
roles=0
for pmid in all_ids:
    x=records[pmid]
    art=x.find('MedlineCitation/Article')
    registered={a.text for a in art.findall('.//AccessionNumber') if re.fullmatch(r'NCT[0-9]{8}',a.text)}
    assert ns[pmid] <= registered
    raw=[g.findtext('GrantID') for g in art.findall('GrantList/Grant')
         if 'NIH' in g.findtext('Agency','') and g.findtext('GrantID')]
    authors=art.findall('AuthorList/Author')
    for i,au in enumerate(authors,1):
        for tag in au.findall("Identifier[@Source='ORCID']"):
            oid=orcid(tag.text)
            if oid:
                roles+=1
                same[oid].append([pmid,i])
    notes=[[t.get('RefType'),t.findtext('PMID')] for t in x.findall('MedlineCitation/CommentsCorrectionsList/CommentsCorrections') if t.findtext('PMID')]
    papers.append(dict(pmid=pmid,trial=sorted(ns[pmid]),roles=len(authors),notes=notes,
                       grants=raw if pmid in targets else []))
groups=sorted(sorted(g) for g in same.values() if len({p for p,i in g})>1)
print('PubMed records, validated roles, repeat groups',len(papers),roles,len(groups),flush=True)
links=nih('publications',pmids=list(map(int,targets)))
assert all(str(x['pmid']) in targets for x in links)
ids=sorted({x['applid'] for x in links if x['applid']})
apps=nih('projects',appl_ids=ids,exclude_subprojects=True)
print('RePORTER links, IDs, returns',len(links),len(ids),len(apps),flush=True)
assert set(x['appl_id'] for x in apps)<=set(ids)
app={x['appl_id']:x for x in apps if x['subproject_id'] is None}
assert len(app)==len(apps)
retained=[]
missing=[]
for j in links:
    aid=j['applid']
    edge=[str(j['pmid']),j['coreproject'],aid]
    if aid in app and app[aid]['core_project_num']==j['coreproject']:
        retained.append(edge)
    else:
        missing.append(edge)
selected=sorted(set(e[2] for e in retained))
profiles=sorted({pi['profile_id'] for k in selected for pi in app[k]['principal_investigators'] if pi['profile_id']})
awards=[]
for k in selected:
    x=app[k]
    org=x['organization']
    awards.append(dict(id=k,core=x['core_project_num'],fy=x['fiscal_year'],org=org['org_name'],
                       ipf=org['org_ipf_code'],usd=x['award_amount'],
                       pi=sorted(profiles.index(pi['profile_id'])+1 for pi in x['principal_investigators'] if pi['profile_id'])))
print('Application IDs, dollars, PI roles, unresolved',len(awards),sum(x['usd'] or 0 for x in awards),len(profiles),len(missing))
units=[]
# Check both organization labels on the same byline slot.
for p,unit,parent in [
 ('30148158','Epigenetics Laboratory','Howard University'),
 ('29875309','Shanghai Key Laboratory of Regulatory Biology','East China Normal University'),
 ('34769232',"ICVS/3B's-PT Government Associate Laboratory",'University of Minho'),
 ('34769232',"B'nML-Behavioral &Molecular Lab",'University of Minho'),
 ('37960997','Laboratory of Molecular Pharmacology','Kanazawa University'),
 ('38274857','Behavioral Neuropharmacology and Neuroimaging Laboratory (BNNL)','University at Buffalo'),
 ('40643764','Behavioral Neuropharmacology and Neuroimaging Laboratory on Addictions','State University of New York at Buffalo'),
 ('41212420','Behavioral Neuropharmacology and Neuroimaging Laboratory on Addictions','University at Buffalo'),
 ('41271090','Neurobiology of Memory and Addiction Laboratory','Universidad de Málaga'),
 ('41537338','Clinical Neurochemistry Laboratory','Sahlgrenska University Hospital'),
 ('28759400','College of Public Health','The University of Iowa'),
 ('28759400','Division of Gastroenterology','University of Pennsylvania'),
 ('28759400','Menninger Department of Psychiatry and Behavioral Sciences','Baylor College of Medicine')]:
    slots=[]
    for i,a in enumerate(records[p].findall('MedlineCitation/Article/AuthorList/Author'),1):
        aff=' '.join(b.text for b in a.findall('AffiliationInfo/Affiliation'))
        if unit in aff and parent in aff: slots.append(i)
    assert slots,(p,unit)
    units.append([p,unit,parent,slots])
# NEJM repeats one composite affiliation. Resolve its initials on selected slots.
composite=records['37458272'].findall('MedlineCitation/Article/AuthorList/Author')
for unit,parent,slots,initials in [
 ("Alzheimer's Therapeutic Research Institute","University of Southern California",[2,3,4,15],"M.C.D., R.R., M.S.R., P.S.A."),
 ("Florey Institute","University of Melbourne",[6],"C.L.M."),
 ("Department of Neuropathology","University of Tokyo",[8],"T.I.")]:
    for i,initial in zip(slots,initials.split(', '),strict=True):
        a=composite[i-1]
        assert a.findtext('Initials')+a.findtext('LastName')[0].upper()==initial.replace('.','')
        assert any(unit in s and parent in s and initials in s for s in a.findtext('AffiliationInfo/Affiliation').split(';'))
    units.append(['37458272',unit,parent,slots])
payload=dict(papers=papers,groups=groups,units=units,awards=awards,links=sorted(retained),unresolved=missing,
             validRoles=roles,receipts=receipts)
(OUT/'paths.json').write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
