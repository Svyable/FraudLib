"""Regenerate in private scratch. Supply the review IDs as a JSON list of {id: NCT}."""
from pathlib import Path
from urllib.parse import urlencode
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
import csv, hashlib, json, re, gzip, subprocess, sys, time, os, io

os.umask(0o077)
root=Path(sys.argv[1]).resolve()
if root.is_relative_to(Path(__file__).resolve().parents[3]):
    raise ValueError('Use a separate private destination')
root.mkdir(exist_ok=True,parents=True)
ids=sorted({r['id'] for r in json.loads(Path(sys.argv[2]).read_text())})
assert len(ids)==511 and all(re.fullmatch('NCT[0-9]{8}',i) for i in ids)
def write(name,data):
    (root/name).write_text(json.dumps(data,ensure_ascii=False,indent=1,sort_keys=True))
def batches(xs,n):
    for i in range(0,len(xs),n):
        yield xs[i:i+n]
receipts=[]
def fetch(url,body=None):
    key=hashlib.sha256((url+json.dumps(body,sort_keys=True)).encode()).hexdigest()
    f=root/(key+'.gz')
    if not f.exists():
        cmd=['curl','--retry','3','--retry-delay','3','--max-time','100','--compressed','-fsSL',url]
        if body: cmd+=['-H','Content-Type: application/json','-d',json.dumps(body)]
        b=subprocess.check_output(cmd)
        f.write_bytes(gzip.compress(b))
        time.sleep(1.2 if 'reporter.nih.gov' in url else .65)
    b=gzip.decompress(f.read_bytes())
    receipts.append(dict(url=url,body=body,sha256=hashlib.sha256(b).hexdigest(),
        utc=datetime.fromtimestamp(f.stat().st_mtime,timezone.utc).isoformat()))
    return b
def reporter(path,criteria):
    rows=[]
    expected=None
    while True:
        body=dict(criteria=criteria,limit=500,offset=len(rows))
        d=json.loads(fetch('https://api.reporter.nih.gov/v2/'+path+'/search',body))
        if expected is None:expected=d['meta']['total']
        if expected!=d['meta']['total'] or d['meta']['offset']!=len(rows):raise ValueError('Page drift')
        rows.extend(d['results'])
        if len(rows)==expected:return rows
        if not d['results'] or len(rows)>expected:raise ValueError('Truncation')
def trialrefs():
    result={}
    for group in batches(ids,70):
        fields='IdentificationModule,ReferencesModule,SponsorCollaboratorsModule,ResultsFirstPostDate'
        url='https://clinicaltrials.gov/api/v2/studies?'+urlencode({'filter.ids':','.join(group),'pageSize':100,'fields':fields})
        data=json.loads(fetch(url))
        assert not data.get('nextPageToken') and len(data['studies'])==len(group)
        for s in data['studies']:
            p=s['protocolSection']
            t=p['identificationModule'];i=t['nctId']
            assert i in group and i not in result
            result[i]=dict(raw=[r['id'] for r in t.get('secondaryIdInfos',[]) if r.get('type')=='NIH'],
                refs=sorted({r['pmid']for r in p.get('referencesModule',{}).get('references',[]) if r.get('pmid') and r.get('type')!='BACKGROUND'}))
    assert sorted(result)==ids
    return result
trials=trialrefs()
write('trials.json',trials)
print('Trials',len(trials),'with labels',sum(bool(x['raw']) for x in trials.values()),flush=True)
pmids={p for v in trials.values() for p in v['refs']}
eutils='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
for group in batches(ids,45):
    q=' OR '.join(i+'[SI]' for i in group)
    u=eutils+'esearch.fcgi?'+urlencode(dict(db='pubmed',term=q,retmax=9999,retmode='json'))
    z=json.loads(fetch(u))['esearchresult']
    assert int(z['count'])==len(z['idlist'])
    pmids.update(z['idlist'])
print('Candidate PubMed IDs',len(pmids),flush=True)
index={};allow=set(ids)
for group in batches(sorted(pmids),60):
    u=eutils+'efetch.fcgi?db=pubmed&id='+','.join(group)+'&retmode=xml'
    for item in ET.fromstring(fetch(u)):
        pmid=item.findtext('MedlineCitation/PMID')
        if not pmid: continue
        assert pmid in group and pmid not in index
        tags={a.text for a in item.findall('MedlineCitation/Article/DataBankList/DataBank/AccessionNumberList/AccessionNumber')}
        notes=[[n.get('RefType'),n.findtext('PMID')]for n in item.findall('MedlineCitation/CommentsCorrectionsList/CommentsCorrections') if n.findtext('PMID')]
        index[pmid]=dict(trials=sorted(tags&allow),notes=notes)
write('pubmed.json',index)
write('receipts.json',receipts)
print('Missing PubMed IDs',pmids-set(index),flush=True)
pids=sorted(int(p) for p,v in index.items() if v['trials'])
print('Exact trial PMIDs',len(pids),flush=True)

def normalize(code):
    return re.fullmatch(r'[0-9]?([A-Z][A-Z0-9]{2}[A-Z]{2}[0-9]{6})(?:-.*)?',code)[1]

export=fetch('https://reporter.nih.gov/services/exporter/DownloadFromDocService?DocType=EXPCS&KeyId=1')
stream=csv.DictReader(io.StringIO(export.decode('utf-8-sig',errors='replace')))
pairs=[(row['ClinicalTrials.gov ID'],row['Core Project Number']) for row in stream]
print('All clinical links',len(pairs))
for i,t in trials.items():
    t.update(labeled=sorted(set(map(normalize,t['raw']))),
             exporter=sorted({core for nct,core in pairs if nct==i}),
             si=sorted(p for p,v in index.items() if i in v['trials']))
cores=sorted({c for t in trials.values() for c in t['exporter']+t['labeled']})
print('Core queries',len(cores), 'trials with export links',sum(bool(t['exporter'])for t in trials.values()))
write('sources.json',trials)
tables=json.loads((root/'tables.json').read_text())
assert tables.keys() <= trials.keys()
extra=sorted({int(p) for v in tables.values() for p in v}-set(pids))
pubs=[]
for group in [*batches(pids,120),*batches(extra,120)]:
    pub=reporter('publications',dict(pmids=group))
    assert all(x['pmid']in group for x in pub)
    pubs.extend(pub)
write('links.json',pubs)
print('PMID award links',len(pubs))
apps={}
def add(rows):
    for a in rows:
        key=a['appl_id']
        obj=dict(number=a['project_num'],fy=a['fiscal_year'],org=(a['organization'] or {}).get('org_name'),
                 usd=a['award_amount'],core=a['core_project_num'],agency=a['agency_code'],
                 roles=sorted({p['profile_id']for p in (a['principal_investigators'] or []) if p['profile_id']}))
        assert not a['subproject_id'] and (key not in apps or apps[key]==obj)
        apps[key]=obj
for group in batches(cores,22):
    rows=reporter('projects',dict(project_nums=group,exclude_subprojects=True))
    add(a for a in rows if a['core_project_num']in group)
    print('Core lookup',group[0],len(rows),len(apps))
write('core-apps.json',sorted(apps))
first={p['applid'] for p in pubs if p['pmid']in pids}-apps.keys()
extra_ids={p['applid'] for p in pubs}-apps.keys()-first
for group in [*batches(sorted(first),140),*batches(sorted(extra_ids),140)]:
    rows=reporter('projects',dict(appl_ids=group,exclude_subprojects=True))
    assert all(a['appl_id']in group for a in rows)
    add(rows)
    print('Publication lookup',group[0],len(rows),len(apps))
roles=sorted({p for x in apps.values() for p in x['roles']})
for a in apps.values(): a['roles']=[roles.index(p)+1 for p in a['roles']]
write('applications.json',apps)
write('receipts.json',receipts)
