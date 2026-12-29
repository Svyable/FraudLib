"""Reproduce OpenAlex primary Medicine country and subject counts from aggregate queries only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

PER_PAGE = 200
YEARS = list(range(2015, 2021))
SCOPE = "from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27"
COUNTRY = 'institutions.country_code:include_unknown'
BASE = "https://api.openalex.org/works?filter=" + SCOPE


def check(condition, message):
    if not condition:
        raise ValueError(message)


def request(cache, axis, flagged=False, reverse=False, field=None):
    url = (BASE + (',primary_topic.subfield.id:' + field if field else '') +
           (',is_retracted:true' if flagged else '') + '&group_by=' + axis +
           '&per_page=200&include_pulled=true&sort=key:' + ('desc' if reverse else 'asc'))
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    stamp = path.with_suffix('.utc')
    if not path.is_file() or not stamp.is_file():
        data = subprocess.check_output(['curl','--max-time','60','--retry','2','-fsSL',url])
        check('group_by' in json.loads(data), 'OpenAlex did not return groups')
        path.write_bytes(data)
        stamp.write_text(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    data = path.read_bytes()
    x = json.loads(data)
    meta = x['meta']
    groups = x['group_by']
    check(meta['groups_count'] == len(groups) <= PER_PAGE, 'group count mismatch')
    check(meta['per_page'] == PER_PAGE, 'unexpected page size')
    check(type(meta['count']) is int and meta['count'] >= 0, 'invalid total')
    items = {('unknown' if e['key'].endswith('/UNKNOWN') else e['key']): e for e in groups}
    check(len(items) == len(groups), 'duplicate group')
    for x in items.values():
        if 'groups' in x:
            x['groups'].sort(key=lambda y:y['key'])
        check(type(x['count']) is int and x['count'] > 0, 'nonpositive bucket')
    ref = {'url':url, 'sha256':hashlib.sha256(data).hexdigest(), 'retrieved':stamp.read_text().strip(),
           'groups':len(items), 'works':meta['count'], 'flags':flagged, 'axis':axis, 'field':field}
    return items, ref


def cover(a, b, limit=PER_PAGE):
    """Validate ascending and descending windows and their full overlapping slice."""
    check(len(a) == len(b) == limit, 'inconsistent windows')
    check(list(a) == sorted(a) and list(b) == sorted(b, reverse=True), 'unsupported key order')
    overlap = a.keys() & b.keys()
    check(bool(overlap), 'missing middle of group list')
    check(all(a[k] == b[k] for k in overlap), 'different values for a shared key')
    keys = sorted(set(a) | set(b))
    check(keys[:limit] == list(a) and keys[-limit:] == list(reversed(b)), 'incomplete windows')
    return {k:a[k] if k in a else b[k] for k in keys}


def complete(cache, axis, flagged, field):
    groups, ref = request(cache, axis, flagged, field=field)
    refs = [ref]
    if len(groups) == PER_PAGE:
        other, extra = request(cache, axis, flagged, reverse=True, field=field)
        check(ref['works'] == extra['works'], 'denominators differ between windows')
        groups = cover(groups, other)
        refs.append(extra)
    return groups, ref['works'], refs


def pair(cache, axis, field=None):
    base, n, refs = complete(cache, axis, False, field)
    flags, k, more = complete(cache, axis, True, field)
    check(0 <= k <= n and flags.keys() <= base.keys(), 'unpaired group')
    for key, group in flags.items():
        check(group['count'] <= base[key]['count'] and
              group['key_display_name'] == base[key]['key_display_name'], 'numerator mismatch')
    if axis in ['publication_year', 'primary_topic.subfield.id']:
        check(sum(v['count'] for v in base.values()) == n, 'incomplete denominator')
        check(sum(v['count'] for v in flags.values()) == k, 'incomplete numerator')
    return base, flags, (n, k), refs + more


def measure(total_groups, flag_groups, key):
    # An absent numerator means 0 in the fully traversed grouping only.
    return [total_groups[key]['count'], flag_groups.get(key, {}).get('count', 0)]


def years(total, flags):
    keys = {str(y) for y in YEARS}
    check(flags.keys() <= total.keys() <= keys, 'incorrect year data')
    result = [measure(total, flags, str(y)) if str(y) in total else [0,0] for y in YEARS]
    check(all(0 <= k <= n for n,k in result), 'flag count too large for year')
    return result


def by_year(group):
    rows = group.get('groups', [])
    result = {y['key']: y for y in rows}
    check(len(result) == len(rows) and sum(g['count'] for g in rows) == group.get('count',0), 'year sum mismatch')
    return result


def build(cache, workers):
    a,b,(n,k),receipts = pair(cache, 'publication_year')
    world = {'country':'World','name':'Worldwide','total':n,'count':k,'years':years(a,b)}
    countries, flagged, totals, rs = pair(cache, COUNTRY + ',publication_year')
    check(totals == (n,k), 'year vs country cohort mismatch')
    receipts += rs
    buckets = {}
    for key, record in countries.items():
        code = key.split('/')[-1]
        check(key == 'unknown' or re.fullmatch('https://openalex.org/countries/[A-Z]{2}',key), 'unexpected country key')
        check(code not in buckets, 'ambiguous code')
        size, num = measure(countries,flagged,key)
        periods = years(by_year(record), by_year(flagged.get(key,{})))
        check(all(x <= X and z <= Z for (x,z),(X,Z) in zip(periods,world['years'])), 'country exceeds world')
        buckets[code] = dict(country=code, name=record['key_display_name'], total=size,count=num,years=periods,fields=[])
    print('OpenAlex works',n,'flags',k,'country groups incl unknown',len(buckets),flush=True)
    sa, sb, total, rs = pair(cache, 'primary_topic.subfield.id')
    check(total == totals, 'subfield cohort mismatch')
    receipts += rs
    world['fields'] = []
    def collect(key):
        code = key.split('/')[-1]
        check(re.fullmatch('[0-9]+',code), 'unrecognized subject')
        data = pair(cache, COUNTRY, code)
        print(code, *data[2],flush=True)
        return data
    with ThreadPoolExecutor(workers) as executor:
        for key,(base,flags,nums,refs) in zip(sa,executor.map(collect,sa),strict=True):
            check(base.keys() <= countries.keys(), 'subject missing country')
            check(list(nums)==measure(sa,sb,key), 'subject total mismatch')
            receipts.extend(refs)
            item={'id':key,'name':sa[key]['key_display_name']}
            world['fields'].append(dict(item,total=nums[0],count=nums[1]))
            for c in base:
                check(base[c]['key_display_name']==countries[c]['key_display_name'], 'country labels inconsistent')
                num, pos = measure(base, flags, c)
                buckets[c.split('/')[-1]]['fields'].append(dict(item,total=num,count=pos))
    for item in buckets.values():
        for metric in ('total','count'):
            actual=sum(row[metric] for row in item['fields'])
            check(actual == item[metric], f"{item['country']} inconsistent {metric} ({actual}, {item[metric]})")
    unknown=buckets.pop('unknown')
    ordered=sorted(buckets.values(),key=lambda row:(-row['total'],row['country']))
    return {'source':'OpenAlex','years':YEARS,'countries':ordered,'world':world,'unknown':unknown,'receipts':receipts}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=Path('responses'))
    parser.add_argument('--output',type=Path,default=Path('global.json'))
    parser.add_argument('--workers',type=int,choices=[1,2,3,4],default=3)
    opts=parser.parse_args()
    opts.cache.mkdir(parents=True,exist_ok=True)
    data=build(opts.cache, opts.workers)
    opts.output.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    print(len(data['countries']),'countries and territories,',len(data['receipts']),'query receipts.')

if __name__=='__main__':
    main()
