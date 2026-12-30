"""UKRI Gateway to Research v3. Python 3.11+ and curl. No API key.

Use --public for role slots and identifier-only paper cards. Only project-level
associations are emitted. No asserted article authorships or money-per-paper.
"""
import argparse
import collections
import concurrent.futures
import datetime
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

BASE = 'https://gtr.ukri.org'
THEMES = ('depression', 'dementia', 'cancer', 'cardiovascular', 'diabetes', 'malaria', 'infection', 'asthma')
TYPES = ('Journal Article', 'Systematic review')
UUID = re.compile(r'^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$', re.I)
GRANT = re.compile(r'^[A-Z0-9_/-]{3,70}/1$')
DOI = re.compile(r'^10\.[0-9]{4,9}/[^\s"<>]+$')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def date(s):
    return datetime.date.fromisoformat(s[:10]).isoformat()


def check_uuid(s):
    require(UUID.fullmatch(s), 'Unexpected GTR identifier')
    return s.lower()


def fetch(endpoint):
    require(endpoint.startswith(BASE + '/api/v3/'), 'Wrong host')
    # No redirects or external URLs taken from source data.
    raw = subprocess.check_output([
        'curl', '-q', '--max-time', '22', '--max-filesize', '16777216',
        '--retry', '1', '--retry-max-time', '27', '--fail', '--silent',
        '--show-error', '--proto', '=https', endpoint])
    return raw


def payload(raw, url):
    data = json.loads(raw, parse_float=Decimal)
    snapshot = date(data['common']['lastDataRefreshDate'])
    return data, {'url': url, 'sha256': hashlib.sha256(raw).hexdigest(),
                  'sourceDate': snapshot}


def summary(a):
    return {k:a.get(k) for k in (
        'id','grantRefNumber','financeAwardId','leadOrgId','leadOrgName',
        'leadPersonId','leadPersonRole','fundingOrgName','startDate','endDate',
        'projectStatus','grantCategory','projectTitle','totalGrantValue')}


def select(data, limit):
    meta = data['paging']
    require(meta['page'] == 1 and meta['size'] == 100, 'Unexpected GTR page')
    require(len(data['awardList']) == min(100, meta['totalSize']), 'Partial page')
    selected = []
    for row in data['awardList']:
        a = row['awardListItem']
        require(a['fundingOrgName'] == 'MRC', 'Funder filter mismatch')
        if (a.get('totalGrantValue') and a['totalGrantValue'] > 0 and
            a['projectStatus'] == 'Closed' and a.get('leadPersonId') and
            date(a['endDate']) >= '2013-01-01' and
            a['grantRefNumber'].endswith('/1') and
            a.get('grantCategory') in ('Research Grant', 'Fellowship')):
            check_uuid(a['id'])
            require(GRANT.fullmatch(a['grantRefNumber']), 'Bad grant reference')
            selected.append(summary(a))
            if len(selected) == limit:
                break
    require(len(selected) == limit, 'Not enough matching MRC awards')
    require(len({a['id'] for a in selected}) == limit, 'Repeated ID in award search')
    return selected


def team(award, links):
    people, units = {}, {}
    for z in links:
        link = z['entityLink']
        if link['rel'] == 'LEAD_RO_DEPARTMENT':
            x = z['organisationListItem']
            units[check_uuid(x['id'])] = x['name']
        if 'personListItem' in z:
            x = z['personListItem']
            pid = check_uuid(x['id'])
            role = link['rel']
            require(re.fullmatch('[A-Z_]+',role), 'Unexpected role')
            name = x['personName']
            full = name.get('preferredName') or ' '.join(filter(None,(
                name.get('firstName'), name.get('surname'))))
            require(isinstance(full,str) and full.strip(), 'Missing role metadata')
            people[(pid, role)] = dict(id=pid, name=full.strip(), role=role,
                url=BASE+'/find-research-and-innovation/person/'+pid)
    lead=(check_uuid(award['leadPersonId']), award['leadPersonRole'])
    require(lead in people, 'Lead role disagrees with award detail')
    rows = [dict(people[key],lead=key==lead) for key in sorted(people, key=lambda x:(x!=lead,x))]
    return rows, [dict(id=k,name=v) for k,v in sorted(units.items())]


def publications(a, details):
    papers = {}
    excluded = collections.Counter()
    for z in details:
        require(z['awardId']==a['id'] and z['grantRefNumber']==a['grantRefNumber'],
                'Outcome parent mismatch')
        item = z['outcomeListItem']
        require(item['type']=='publication','Unexpected outcome type')
        typ = item.get('publicationListItem',{}).get('publicationType')
        if typ not in TYPES:
            excluded['otherOutput'] += 1
            continue
        b = z.get('publicationDetail') or {}
        doi = re.sub(r'^https?://(?:dx\.)?doi\.org/','',str(b.get('DOI') or '').strip().lower())
        if not DOI.fullmatch(doi):
            excluded['noValidDOI'] += 1
            continue
        p = str(b.get('PMID') or '').strip()
        pmid = p if re.fullmatch('[1-9][0-9]{0,8}',p) else ''
        oid = check_uuid(item['id'])
        if doi in papers:
            old = papers[doi]
            require(not (pmid and old['pmid'] and pmid != old['pmid']),
                    'Conflicting PMIDs for DOI on award')
            old['pmid'] = old['pmid'] or pmid
            old['outputIds'].append(oid)
            excluded['duplicateDOI'] += 1
        else:
            papers[doi] = dict(doi=doi, pmid=pmid, title=item.get('title',''),type=typ,
                url=BASE+'/find-research-and-innovation/publication/'+oid, outputIds=[oid])
    return [papers[d] for d in sorted(papers)],dict(sorted(excluded.items()))


def process(a, raw, pub, themes):
    require(summary(raw['awardListItem']) == a and summary(pub['award']) == a,
            'Inconsistent GTR award fields across endpoints')
    people, units = team(a,raw['links'])
    outputs, excluded = publications(a,pub['outcomeDetails'])
    amount = Decimal(str(a['totalGrantValue']))
    require(amount.is_finite() and amount>0 and amount<10**12, 'Bad grant value')
    org = check_uuid(a['leadOrgId'])
    require(any(x['entityLink']['rel']=='LEAD_RO' and
                check_uuid(x['organisationListItem']['id'])==org
                for x in raw['links']), 'Missing corresponding lead organization')
    ident = a['id']
    row = dict(id=a['grantRefNumber'],gtrId=ident,financeId=a['financeAwardId'],
        title=a['projectTitle'], currency='GBP', amountRaw=format(amount,'f'),
        amount=format(amount.quantize(Decimal('.01'),rounding=ROUND_HALF_UP),'f'),
        org=a['leadOrgName'],orgId=org,
        orgUrl=BASE+'/find-research-and-innovation/organisation/'+org,
        start=date(a['startDate']),end=date(a['endDate']),
        url=BASE+'/find-research-and-innovation/project/'+ident,
        teamSource=BASE+'/api/v3/awards/'+ident,
        outputSource=BASE+'/api/v3/awards/'+ident+'/outcomes?outcometype=publication',
        people=people,papers=outputs,unit=' / '.join(u['name'] for u in units),
        unitType='Lead organization department' if units else '',units=units,
        excludedOutputs=excluded,themes=themes,category=a['grantCategory'])
    require(row['start']<=row['end'],'Invalid award dates')
    return row


def project(graph):
    """Remove individual IDs, bylines and uncontrolled title text for the public graph."""
    names = sorted({r['id'] for a in graph['grants'] for r in a['people']})
    slots = {k:f'UKRI-role-{i:04}' for i,k in enumerate(names,1)}
    rows = []
    for a in graph['grants']:
        row = dict(a)
        row['title']='MRC · '+a['themes'][0].title()+' · '+a['category']
        row['people']=[dict(id=slots[p['id']],name=slots[p['id']],role=p['role'],
                             lead=p['lead']) for p in a['people']]
        row['papers']=[dict(p,title='') for p in a['papers']]
        rows.append(row)
    return dict(graph,grants=rows,edition='public')


def validate(rows):
    for field in ('id','gtrId'):
        require(len({x[field] for x in rows})==len(rows), 'Duplicate '+field)
    finance=[x['financeId']for x in rows if x['financeId']]
    require(len(set(finance))==len(finance),'Shared finance ID requires review')
    pairs = [(z['doi'],z['pmid']) for a in rows for z in a['papers'] if z['pmid']]
    require(len(set(pairs))==len(dict(pairs))==len({p for d,p in pairs}),
            'Conflicting DOI/PMID pairing across UKRI awards')
    require(any(a['papers'] for a in rows),'No DOI-linked UKRI outputs')


def collect(reader=fetch, per_topic=8, workers=2):
    require(1<=per_topic<=20 and workers in (1,2),'Outside request budget')
    receipts=[]; choices={}; topics=collections.defaultdict(list)
    def get(link):
        result,receipt=payload(reader(link),link)
        receipts.append(receipt)
        if reader is fetch:
            time.sleep(.7)
        return result
    for theme in THEMES:
        q=BASE+'/api/v3/awards?query='+theme+'&funder=MRC&size=100'
        for a in select(get(q),per_topic):
            ident=a['id']
            require(choices.setdefault(ident,a)==a, 'Search results disagree')
            topics[ident].append(theme)
    def download(a):
        url=BASE+'/api/v3/awards/'+a['id']
        return process(a,get(url),get(url+'/outcomes?outcometype=publication'),topics[a['id']])
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        rows=sorted(pool.map(download,choices.values()),key=lambda a:a['id'])
    validate(rows)
    dates={r['sourceDate']for r in receipts}
    require(len(dates)==1, 'Mixed GTR refresh dates')
    return dict(grants=rows,edition='private',source='UKRI Gateway to Research · MRC',
        sourceDate=dates.pop(),licence='https://gtr.ukri.org/terms-of-use-for-gtr',
        attribution='Contains UKRI Gateway to Research metadata under the Open Government Licence v3.0. Selected and normalized by FraudLib.',
        scope=dict(themes=list(THEMES),perTopic=per_topic,startOfEndDates='2013-01-01',
                   relation='Award-linked GTR publication',money='Total grant value in GBP, half up to pence by award. Source precision in amountRaw.'),
        receipts=sorted(receipts,key=lambda z:z['url']))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--public',action='store_true')
    p.add_argument('--per-topic',type=int,default=8)
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--project-from',type=Path,help='Rebuild public role slots from frozen private graph')
    args=p.parse_args()
    if args.project_from:
        require(args.public and args.project_from.resolve()!=args.out.resolve(),'Expected distinct public output path')
        graph=json.loads(args.project_from.read_bytes())
        require(graph['edition']=='private','Expected private graph')
        validate(graph['grants'])
    else:
        graph=collect(per_topic=args.per_topic,workers=args.workers)
    if args.public:
        graph=project(graph)
    data=json.dumps(graph,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n'
    args.out.parent.mkdir(parents=True,exist_ok=True)
    temp=args.out.with_name(args.out.name+'.partial')
    temp.write_text(data,encoding='utf-8')
    temp.replace(args.out)
    print('UKRI',graph['sourceDate'],graph['edition'],len(graph['grants']),'awards',
          sum(len(x['papers']) for x in graph['grants']),'award–DOI pairs')
if __name__=='__main__':
    main()
