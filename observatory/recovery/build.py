"""Build a frozen Pages exhibit before the daily feed restoration."""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from itertools import product
import gzip
import json
import re
import sqlite3

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[1] / 'docs'
out = {'files': {}}


def read(file):
    data = (DOC / file).read_bytes()
    out['files'][file] = sha256(data).hexdigest()
    return json.loads(gzip.decompress(data) if file.endswith('.gz') else data)


def coordinates(text):
    def component(sign, digits):
        n = len(digits)
        cut = 2 if n % 2 == 0 else 3
        v = int(digits[:cut]) + int(digits[cut:cut+2])/60 + int(digits[cut+2:] or 0)/3600
        return round(v if sign == '+' else -v, 3)
    lat, lon = [component(*pair) for pair in re.findall(r'([+-])(\d+)', text)]
    return [lon, lat]


def recovery(rows):
    by_doi = defaultdict(list)
    for r in rows:
        if r[1] and r[5] == 'Retraction':
            by_doi[r[1]].append(r)
    result = []
    for r in rows:
        if r[5] != 'Reinstatement':
            continue
        matches = by_doi[r[1]]
        status, prior, days = 'No unique DOI pair', None, None
        if len(matches) == 1:
            a, = matches
            prior = a[0]
            if a[2] and r[2] and a[2] != r[2]:
                status = 'PMID conflict'
            elif any('Date of Article and/or Notice Unknown' in t[9] for t in [a,r]):
                status = 'Date uncertain'
            elif a[6] > r[6]:
                status = 'Date order'
            else:
                days = (date.fromisoformat(r[6]) - date.fromisoformat(a[6])).days
                status = 'DOI + PMID' if a[2] and r[2] else 'DOI only'
        result.append([r[0],r[1],r[3],r[6],r[10],prior,status,days])
    return result


def build():
    feeds = read('network.gz')['feeds']
    rw = feeds['rw']
    rows = rw['rows']
    assert len({r[0] for r in rows}) == len(rows) == rw['allRecords']
    out['feeds'] = {k:{x:y for x,y in v.items() if x not in ('grants','rows','receipts')}
                    for k,v in feeds.items()}
    for k,v in feeds.items():
        out['feeds'][k]['records'] = len(v.get('grants',v.get('rows',[])))
    # Distinct notice rows by day, never summed across overlapping feeds.
    valid = [r for r in rows if 'Date of Article and/or Notice Unknown' not in r[9]
             and r[6] <= rw['asOf'][:10]]
    daily = defaultdict(Counter)
    for r in valid:
        daily[r[5]][r[6]] += 1
    out['daily'] = daily
    print('dated', {k:sum(v.values()) for k,v in daily.items()})
    out['actions'] = Counter(r[5] for r in rows)
    out['lags'] = []
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r[1]:
            groups[r[1]][r[5]].append(r)
    for doi,m in sorted(groups.items()):
        if len(m['Expression of concern']) == len(m['Retraction']) == 1:
            a,b = m['Expression of concern'][0],m['Retraction'][0]
            if any('Date of Article and/or Notice Unknown' in r[9] or r[6]>rw['asOf'][:10] for r in (a,b)):
                continue
            if a[2] and b[2] and a[2]!=b[2] or a[6]>b[6]:
                continue
            days = (date.fromisoformat(b[6])-date.fromisoformat(a[6])).days
            out['lags'].append([days,doi,a[0],b[0],a[6],b[6],a[3],b[3],bool(a[2] and b[2])])
    from statistics import median
    for strict in (False, True):
        lags = [r[0] for r in out['lags'] if not strict or r[-1]]
        print('timing',len(lags),median(lags) if lags else None)
    pub = read('pubmed.gz')
    links = defaultdict(set)
    types = [('retracted','retraction_notice','Retraction'),('corrected','erratum','Correction'),
             ('concern','concern_notice','Expression of concern')]
    tags = {key:(label,i) for *keys,label in types for i,key in enumerate(keys)}
    missing = Counter()
    raw = []
    for pmid,year,journal,flags,rels in pub['notices']:
        for key,other in rels:
            label,i = tags[key]
            if not other:
                missing[label] += 1
                continue
            assert pmid.isdecimal() and other.isdecimal() and pmid != other
            pair = (other,pmid) if i else (pmid,other)
            links[(*pair,label)].add(i)
            raw.append((*pair,label))
    journals = defaultdict(Counter)
    for _,year,journal,flags,rels in pub['notices']:
        journals[journal][year] += 1
    out['journals'] = journals
    lookup = defaultdict(list)
    for r in rows:
        if r[2] and r[4]:
            lookup[r[2],r[4],r[5]].append(r[0])
    pairs = [[*k,len(v),lookup.get(k,[])] for k,v in sorted(links.items())]
    concerns = Counter(p[1] for p in pairs if p[2]=='Expression of concern')
    assert (len(concerns),sum(concerns.values())) == (114,293)
    assert concerns.most_common(2) == [('39791244',115),('42033379',58)]
    # Independent relational calculation over the directed observations.
    db = sqlite3.connect(':memory:')
    for table,values in [('pub',raw),('rw',[(r[2],r[4],r[5]) for r in rows])]:
        db.execute(f'create table {table}(paper text, notice text, action text)')
        db.executemany(f'insert into {table} values(?,?,?)',values)
    checks = db.execute('select * from pub intersect select * from rw').fetchall()
    assert set(checks) == {tuple(p[:3]) for p in pairs if p[4]}
    assert any(r[2:7]==['23432189','10.1056/nejmc1806491','29897867','Retraction','2018-06-13']
               and r[0]==18405 for r in rows)
    out.update(pairs=pairs, missing=missing, reinstated=recovery(rows), sources=pub['sources'])
    print(len(raw),len(pairs),len(checks),missing,Counter((p[2],bool(p[4])) for p in pairs))
    print(Counter(r[6] for r in out['reinstated']))
    d = read('observatory-data.gz')
    zones = {}
    for line in (HERE/'zones.tsv').read_text().splitlines():
        if line and not line.startswith('#'):
            code,coord,city,*_ = line.split('\t')
            zones.setdefault(code,[*coordinates(coord),city])
    g = d['global']
    out['geo'] = [[c['name'],c['country'],c['years'],zones.get(c['country']),
                   [[f['name'],f['total'],f['count']] for f in c['fields']]]
                  for c in g['countries']+[g['unknown'],g['world']]]
    out['schools'] = [[s['name'],s['group'],s['total'],s['count'],s['id'],s['ror'],
                       list(set(d['works'][i][0] for i in s['works']))] for s in d['schools']]
    for s in out['schools']:
        s[-1].sort()
    out['credits'] = read('credits.json')['items']
    print('unmapped', [c[1] for c in out['geo'] if not c[3]])
    print('links',sum(len(s[-1]) for s in out['schools']),len({w for s in out['schools'] for w in s[-1]}))
    assert all(sum(y[0] for y in c['years'])==c['total'] for c in g['countries'])
    assert len(set(r[0] for r in out['reinstated'])) == 167
    assert (len(pairs),len(checks),sum(missing.values())) == (3430,101,159)
    assert [len(out['lags']),sum(r[-1] for r in out['lags'])] == [1663,839]
    assert Counter(r[6] for r in out['reinstated']) == {'No unique DOI pair':166,'Date uncertain':1}
    assert (sum(len(s[-1]) for s in out['schools']),len({w for s in out['schools'] for w in s[-1]})) == (4268,2784)
    # Second implementation of the event-time comparison, using SQL calendar arithmetic.
    db.execute('create table event (doi,pmid,kind,stamp,uncertain)')
    db.executemany('insert into event values(?,?,?,?,?)',
        [(r[1],r[2],r[5],r[6],int('Date of Article and/or Notice Unknown' in r[9])) for r in rows])
    sql = """with singles as (
      select doi,kind,min(pmid) pmid,min(stamp) dt,max(uncertain) bad
      from event where doi<>'' group by doi,kind having count(*)=1)
      select a.doi,julianday(b.dt)-julianday(a.dt),a.pmid<>'' and b.pmid<>''
      from singles a join singles b using(doi)
      where a.kind='Expression of concern' and b.kind='Retraction'
      and a.bad+b.bad=0 and a.dt<=b.dt and b.dt<=?
      and (a.pmid='' or b.pmid='' or a.pmid=b.pmid)"""
    assert set(db.execute(sql,(rw['asOf'][:10],))) == {(r[1],r[0],r[-1]) for r in out['lags']}
    db.close()
    for s,a,b,k in product(range(5),range(5),range(5),range(14)):
        assert max(2*x+y+z for x,y,z in product(range(s+1),range(a+1),range(b+1))
                   if x+y+z<=k)==min(s,k)+min(s+a+b,k)
    (DOC/'recovery.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')))


if __name__ == '__main__':
    build()
