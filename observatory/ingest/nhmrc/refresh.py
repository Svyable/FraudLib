"""NHMRC application-round metadata joined to Crossref funder/award pairs. Python 3.10+."""
import argparse, collections, csv, datetime as dt, decimal, hashlib, io, json, os, re
from pathlib import Path
import subprocess, tempfile, time
from urllib.parse import quote

BASE = 'https://www.nhmrc.gov.au/funding/data-research/outcomes'
REPO = 'AustralianBioCommons/australian_lifescience_ai_grant_analysis'
PIN = '624f13c29fade7d0fd91a9a569b9dca5e914e48a'
CSV = 'https://raw.githubusercontent.com/'+REPO+'/'+PIN+'/inputs/NHMRC_Grants_2013_2025_merged.csv'
HASH = '3d497d4b798e0ab16199f69b8bcbfacef325d2b11a9f9f0265dc510679e00953'
FUNDER = '10.13039/501100000925'
ENDPOINT = 'https://api.crossref.org/funders/501100000925/works?rows=1000&select=DOI,funder,published,container-title,ISSN&sort=published&order=desc&filter='
D = decimal.Decimal

def check(ok, message):
    if not ok:
        raise ValueError(message)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def read(url, name, args, sources):
    if args.replay:
        p = args.replay / name
        b = p.read_bytes()
        stamp = dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc)
    else:
        remaining = args.until-time.monotonic()
        check(remaining>2, 'NHMRC collector time budget exhausted')
        b = subprocess.check_output(['curl','-fsSL','--proto','=https','--proto-redir','=https',
             '--max-filesize','35000000','--connect-timeout','12','--max-time','55','--retry','2',
             '--retry-delay','6','--user-agent','FraudLib/1.0 (+https://github.com/Svyable/FraudLib)',url],
             timeout=min(remaining,115))
        stamp = dt.datetime.now(dt.timezone.utc)
        if args.freeze:
            args.freeze.mkdir(parents=True,exist_ok=True)
            (args.freeze/name).write_bytes(b)
    sources.append(dict(url=url,sha256=digest(b),bytes=len(b),retrieved=stamp.strftime('%FT%TZ'),file=name))
    return b

def ref(raw):
    if not isinstance(raw,str):
        return None
    match = re.fullmatch(r'(?:GNT|APP|ID)?\s*([0-9]{6,7})',raw.strip().upper())
    return match[1] if match else None

def orcid(value):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]',value):
        return ''
    total=0
    for n in value[:-1].replace('-',''):
        total=(total+int(n))*2
    return value if '0123456789X'[(12-total%11)%11]==value[-1] else ''

def workbook(row):
    year = int(row['source_year'])
    directory = 'Outcomes/' if year<2020 else ('grant%20documents/' if year>=2023 else '')
    return 'https://www.nhmrc.gov.au/sites/default/files/documents/attachments/'+directory+quote(row['source_file'], safe='')

def qualifying(funding):
    return funding.get('DOI') == FUNDER

def project(row, key, public):
    raw = D(row['total_amount_awarded'])
    check(raw.is_finite() and 0<raw<D('1000000000'),'invalid funding')
    amount = str(raw.quantize(D('0.01'),rounding=decimal.ROUND_HALF_UP))
    ror=row['admin_institution_ror_id'].strip()
    if not re.fullmatch(r'https://ror\.org/0[a-z0-9]{6}[0-9]{2}',ror):
        ror=''
    team=[]
    name=row['lead_investigator'].strip()
    if name and not re.search('Equipment|Infrastructure Support',row['funding_scheme'],re.I) and not re.search('admin(istration)? officer|research office|^n/a$|^unknown$',name,re.I):
        oid='' if public else orcid(row['lead_investigator_orcid'].strip())
        team=[dict(id=('orcid:'+oid if oid else 'NHMRC:'+key+':lead'),name='' if public else name,
                   role='Lead investigator',orcid=oid)]
    entry=dict(id=key, title=(row['funding_scheme']+' · '+key if public else row['title'] or row['funding_scheme']),
                amount=amount,currency='AUD',org=row['administering_institution'].strip(),orgId=ror,unit='',
                amountBasis='Annual round, via Australian BioCommons',start=row['grant_start_date'][:10] or row['start_year'],end=row['grant_end_date'][:10] or row['end_year'],
                url=workbook(row),people=team,papers=[],round=int(row['source_year']),sourceRow=int(row['source_row']),
                scheme=row['funding_scheme'],sourceAmount=str(raw))
    # Separate historical observations, explicitly excluded from the round amount.
    if key in {'1127060','1196900'}:
        entry['registryUrl']='https://purl.org/au-research/grants/nhmrc/'+key
        entry['roundNote']='Research Data Australia lists a different value. Retain the round basis.' if key=='1127060' else 'Research Data Australia agrees with the round value.'
    return entry

def collect(args):
    sources=[]
    raw=read(CSV,'rounds.csv',args,sources)
    check(digest(raw)==HASH,'Award extract changed. Reconcile before updating the source pin.')
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    check(len(rows)==11933,'unexpected round count')
    candidates=collections.defaultdict(list)
    for row in rows:
        key=ref(row['application_id'])
        if row['analysis_include']=='true' and key:
            candidates[key].append(row)
    unique={k:v[0]for k,v in candidates.items() if len(v)==1 and v[0]['administering_institution'].strip()}
    years=args.years or list(range(max(2024,args.as_of.year-2),args.as_of.year+1))
    check(len(years)==len(set(years)) and years and min(years)>=2013 and max(years)<=args.as_of.year,'invalid years')
    counter=collections.Counter()
    pairs={}
    for i,y in enumerate(sorted(years)):
        end=min(dt.date(y,12,31),args.as_of)
        url=ENDPOINT+f'from-pub-date:{y}-01-01,until-pub-date:{end},type:journal-article'
        if i and not args.replay:
            time.sleep(2.0)
        data=json.loads(read(url,str(y)+'.json',args,sources))
        check(data['status']=='ok','Crossref failed')
        message=data['message']
        articles=message['items']
        check(len(articles)==min(1000,message['total-results']),'truncated Crossref response')
        sources[-1].update(available=message['total-results'],screened=len(articles))
        counter['screened']+=len(articles)
        for paper in articles:
            doi=paper['DOI'].strip().lower()
            check(re.fullmatch(r'10\.[0-9]{4,9}/[^\s<>"]+',doi),'unrecognized DOI')
            date=paper['published']['date-parts'][0]
            check(date[0]==y,'unexpected year')
            published='-'.join(str(n).zfill(2) for n in date)
            for funding in paper.get('funder',[]):
                if not qualifying(funding):
                    continue
                for raw_id in funding.get('award',[]):
                    key=ref(raw_id)
                    if key not in unique:
                        counter['ambiguous' if key in candidates else 'unresolved']+=1
                        continue
                    row=unique[key]
                    start=row['grant_start_date'][:4] or row['start_year'] or row['source_year']
                    if int(start)>y:
                        counter['pre_start_year']+=1
                        continue
                    pairs.setdefault((key,doi), dict(doi=doi,pmid='',title='',url='https://doi.org/'+quote(doi,safe='/'),
                        award=raw_id.strip(),journal=(paper.get('container-title') or [''])[0],year=y,issn=(paper.get('ISSN') or [''])[0],published=published,source='Crossref funder and award'))
    check(pairs,'No unambiguous NHMRC paper links')
    grants={}
    for (k,doi),paper in sorted(pairs.items()):
        if k not in grants:
            grants[k]=project(unique[k],k,args.public)
        grants[k]['papers'].append(paper)
    counter.update(dict(grants=len(grants),papers=len({d for _,d in pairs}),edges=len(pairs),
        fundingRows=len(rows),uniqueCandidates=len(unique),ambiguousIDs=sum(len(v)>1 for v in candidates.values()),
        rorGrants=sum(bool(g['orgId'])for g in grants.values()),leadRoles=sum(len(g['people'])for g in grants.values())))
    audit=dict(counter)
    audit['AUD']=str(sum(D(g['amount'])for g in grants.values()))
    return dict(grants=list(grants.values()),stats=audit,agency='NHMRC',currency='AUD',funder=FUNDER,
        asOf=str(args.as_of),public=args.public,sources=sources,official=BASE,
        scope='NHMRC 2013–25 outcomes via pinned Australian BioCommons extract. Up to 1,000 latest Crossref journal articles per sampled year. Whole recommended values, no payment or misconduct inference.')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--public',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--as-of',type=dt.date.fromisoformat,default=dt.datetime.now(dt.timezone.utc).date())
    p.add_argument('--years',nargs='+',type=int)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--freeze',type=Path)
    group.add_argument('--replay',type=Path)
    args=p.parse_args()
    args.until=time.monotonic()+240
    d=collect(args)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=args.out.parent,encoding='utf-8',delete=False) as f:
        json.dump(d,f,ensure_ascii=False,separators=(',',':'))
    os.replace(f.name,args.out)
    print('NHMRC',d['stats'])
if __name__=='__main__':
    main()
