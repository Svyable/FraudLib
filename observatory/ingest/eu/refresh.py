"""European Commission CORDIS Horizon Europe health projects and reported publications."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
from zipfile import ZipFile

HOME = 'https://cordis.europa.eu'
SOURCES = [HOME+'/data/cordis-HORIZON'+name+'-csv.zip'
           for name in ('projects', 'projectPublications')]
SCOPE = ('Horizon Europe projects tagged medical and health sciences in EuroSciVoc with at least '
         'one retained reported journal output. Amount is the maximum EU contribution committed '
         'to the whole project consortium. Country and organization describe its coordinator. '
         'The separate coordinatorNet field is its net contribution after linked third parties. '
         'Neither figure is a disbursement or article cost.')
NAMES = dict(AT='Austria', BE='Belgium', BG='Bulgaria', HR='Croatia', CY='Cyprus', CZ='Czechia',
             DK='Denmark', EE='Estonia', FI='Finland', FR='France', DE='Germany', GR='Greece',
             HU='Hungary', IE='Ireland', IT='Italy', LV='Latvia', LT='Lithuania', LU='Luxembourg',
             MT='Malta', NL='Netherlands', PL='Poland', PT='Portugal', RO='Romania', SK='Slovakia',
             SI='Slovenia', ES='Spain', SE='Sweden', GB='United Kingdom', NO='Norway', IS='Iceland',
             CH='Switzerland', CA='Canada', IL='Israel', UA='Ukraine', TR='Türkiye', AM='Armenia',
             ZA='South Africa', MD='Moldova', TN='Tunisia', GH='Ghana', NG='Nigeria', RS='Serbia',
             AL='Albania', BA='Bosnia and Herzegovina', NZ='New Zealand', GE='Georgia', ME='Montenegro',
             MK='North Macedonia', KR='South Korea', US='United States', AU='Australia', CL='Chile',
             JP='Japan', KE='Kenya', BR='Brazil', IN='India', UG='Uganda')
# Screen common repository and preprint prefixes. Article versions remain unverified.
EXCLUDE = {'10.48550','10.1101','10.5281','10.21203','10.2139','10.6084','10.31219',
           '10.17605','10.20944','10.26434','10.31234','10.36227'}

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def clean(value):
    return ' '.join((value or '').split())

def money(value):
    require(re.fullmatch(r'[0-9]+(?:[,.][0-9]+)?', value), 'bad contribution')
    amt = Decimal(value.replace(',', '.'))
    require(amt < 10**12 and amt*100 == int(amt*100), 'invalid precision or amount')
    return format(amt, '.2f')

def get(url):
    require(url in SOURCES, 'source')
    return subprocess.check_output(['curl','-q','-fsS','--max-time','130','--retry','1',
        '--max-filesize','100000000','--proto','=https',url])

def records(z, name, fields):
    name += '.csv'
    require(z.namelist().count(name)==1 and z.getinfo(name).file_size<=300000000,'member')
    with io.TextIOWrapper(z.open(name), encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f,delimiter=';')
        require(set(fields.split()) <= set(reader.fieldnames or []),'changed CORDIS fields')
        broken=0
        for r in reader:
            if None in r or None in r.values():
                broken+=1
                require(broken<=250,"too many malformed rows")
                continue
            yield r

def paper(r, start, year, private):
    if r['isPublishedAs'] != 'Peer reviewed articles':
        return None
    doi = re.sub(r'^https?://(?:dx\.)?doi\.org/','',clean(r['doi']).lower())
    if not re.fullmatch(r'10\.\d{4,9}/[^\s"<>]+',doi) or doi.split('/')[0] in EXCLUDE:
        return None
    if doi.find(doi.split('/')[0] + '/',1) != -1:
        return None  # DOI copied twice into one field
    y = clean(r['publishedYear'])
    if not re.fullmatch(r'\d{4}',y) or not start <= int(y) <= year:
        return None
    journal = clean(r['journalTitle'])
    if not journal or len(journal)>240 or not clean(r['issn']):
        return None
    p = dict(doi=doi, pmid='', grantTag=r['projectID'], year=int(y), journal=journal,
             issn=clean(r['issn']), url='https://doi.org/'+quote(doi,safe='/'))
    if private:
        p.update(title=clean(r['title']), outputId=r['id'])
    return p

def build(projects, outputs, year, private=False):
    tags = defaultdict(set)
    for r in records(projects, 'euroSciVoc', 'projectID euroSciVocPath'):
        path=r['euroSciVocPath'].split('/')
        if len(path)>1 and path[0]=='medical and health sciences':
            tags[r['projectID']].add(path[1])
    candidates = {}
    for r in records(projects,'project','id status frameworkProgramme ecMaxContribution startDate endDate acronym title'):
        key = r['id']
        if key not in tags or r['status'] not in ('SIGNED','CLOSED'):
            continue
        require(key not in candidates and r['frameworkProgramme']=='HORIZON' and
                re.fullmatch('[0-9]{9}',key),'project identity')
        if not r['ecMaxContribution'] or money(r['ecMaxContribution'])=='0.00':
            continue
        if not r['startDate'] or not r['endDate']:
            continue
        start = date.fromisoformat(r['startDate'])
        end = date.fromisoformat(r['endDate'])
        require(start<=end,'project dates')
        title = r['title'] if private else 'Horizon Europe · ' + ' / '.join(sorted(tags[key]))
        candidates[key] = dict(id=key, title=title, amount=money(r['ecMaxContribution']),
            currency='EUR', unit='', start=start.isoformat(), end=end.isoformat(),
            url=HOME+'/project/id/'+key, people=[], acronym=r['acronym'])
    coords=defaultdict(list)
    for r in records(projects,'organization','projectID role organisationID name country projectAcronym endOfParticipation netEcContribution'):
        key=r['projectID']
        if key in candidates and r['role']=='coordinator' and r['endOfParticipation']=='false':
            coords[key].append(r)
    stats=Counter(healthProjects=len(tags),eligibleProjects=len(candidates))
    links=defaultdict(dict)
    conflicts=set()
    for r in records(outputs,'projectPublications','projectID projectAcronym doi issn publishedYear journalTitle isPublishedAs title id'):
        stats['outputRows']+=1
        key=r['projectID']
        if key not in candidates:
            continue
        g=candidates[key]
        stats['projectOutputs']+=1
        p=paper(r,int(g['start'][:4]),year,private)
        if p is None or g['acronym'] != r['projectAcronym']:
            stats['excludedOutputs']+=1
            continue
        doi=p['doi']
        existing=links[key].get(doi)
        if existing:
            stats['repeatedLinks']+=1
            if any(p[k]!=existing[k] for k in ('journal','year','issn')):
                conflicts.add((key,doi))
        else:
            links[key][doi]=p
    for key,doi in conflicts:
        del links[key][doi]
    stats['conflictingLinks']=len(conflicts)
    grants=[]
    for key,bydoi in sorted(links.items()):
        if not bydoi or len(coords[key])!=1:
            continue
        c=coords[key][0]
        g=candidates[key]
        if g.pop('acronym')!=c['projectAcronym'] or not clean(c['name']) or not c['organisationID'].isdigit():
            continue
        country={'UK':'GB','EL':'GR'}.get(c['country'],c['country'])
        require(re.fullmatch(r'[A-Z]{2}',country),'country')
        g.update(org=clean(c['name']), orgId=c['organisationID'], country=country,
                 countryName=NAMES.get(country,country), papers=[bydoi[k] for k in sorted(bydoi)])
        if c['netEcContribution']:
            net=money(c['netEcContribution'])
            if Decimal(net)<=Decimal(g['amount']):
                g['coordinatorNet']=net
            else:
                stats['netAboveMaximum']+=1
        grants.append(g)
    return grants,dict(stats)

def collect(private=False, replay=None):
    today=datetime.now(timezone.utc)
    if replay:
        raw=[(replay/f).read_bytes() for f in ('he','hepp')]
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            raw=list(pool.map(get,SOURCES))
    receipts=[]
    with ZipFile(io.BytesIO(raw[0])) as projects, ZipFile(io.BytesIO(raw[1])) as outputs:
        for z,name,url,b in zip([projects,outputs],['project.csv','projectPublications.csv'],SOURCES,raw):
            receipts.append(dict(url=url,sha256=hashlib.sha256(b).hexdigest(),size=len(b),
                date=date(*z.getinfo(name).date_time[:3]).isoformat(),
                utc=today.isoformat(timespec='seconds')))
        grants,stats=build(projects,outputs,today.year,private)
    require(stats['healthProjects']>=3000 and stats['outputRows']>=50000 and len(grants)>=1000,
            'unexpectedly short EU feed')
    return dict(grants=grants,stats=stats,scope=SCOPE,edition='private' if private else 'public',
                source='European Commission, CORDIS Horizon Europe',official=HOME+'/projects',
                licence=HOME+'/about/legal/en',receipts=receipts,
                attribution='European Union, CORDIS. Health project and output selection by FraudLib.')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--public',action='store_true')
    ap.add_argument('--replay',type=Path,help='folder with archived he and hepp ZIP inputs')
    args=ap.parse_args()
    result=collect(not args.public,args.replay)
    args.out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    print(len(result['grants']),result['stats'])
