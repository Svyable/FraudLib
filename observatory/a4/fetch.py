"""Replay published aggregate evidence. Raw CMS responses stay in memory."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

CATALOG = 'https://openpaymentsdata.cms.gov/data.json'
ROOT = 'https://openpaymentsdata.cms.gov/api/1/datastore/query/'
DATASETS = {
    2019: '713a6016-1930-4a0c-b7c2-3e3de4f244c5',
    2020: '9c248e7e-7c7f-478b-ab84-ce0919d72c1c',
    2021: 'ce1d28dd-0094-5060-a036-580329439600',
    2022: 'fdc3c773-018a-412c-8a81-d7b8a13a037b',
    2023: 'ec9521bf-9d97-4603-814c-f4132d34bc4f',
    2024: '2f15cb85-8887-4dcc-a318-1f8ec1d815b3',
    2025: 'f0d1de67-6852-4093-a036-c9328c256a05',
}
NCT = 'NCT02008357'
PAYER = 'Eli Lilly and Company'
PAYER_ID = '100000000088'
PAYER_FIELD = 'applicable_manufacturer_or_applicable_gpo_making_payment_'
TYPES = ('Covered Recipient Teaching Hospital', 'Covered Recipient Physician',
         'Non-covered Recipient Entity')
CONTROL = {2022: ('933760271', 1198500), 2023: ('1014037305', 118200)}
TRIAL_FIELD = 'clinicaltrials_gov_identifier'
RELEASE = '06/30/2026'


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=100) as stream:
                require(stream.status == 200 and stream.geturl() == url, 'unexpected response')
                raw = stream.read()
            return json.loads(raw), dict(url=url, sha256=hashlib.sha256(raw).hexdigest(),
                                         retrieved=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def condition(year, control):
    if control:
        return dict(property='record_id', value=CONTROL[year][0])
    return dict(property=TRIAL_FIELD, value=NCT)


def url_for(year, control):
    params = {f'conditions[0][{k}]': v for k, v in condition(year, control).items()}
    if not control:
        params['limit'] = 500
    return ROOT + DATASETS[year] + '/0?' + urlencode(params)


def cents(amount):
    require(isinstance(amount, str) and re.fullmatch(r'[0-9]+[.][0-9]{2}', amount),
            'expected exact nonnegative USD')
    return int(amount.replace('.', ''))


def bucket():
    return dict(rows=0, cents=0)


def add(total, group):
    total['rows'] += group['rows']
    total['cents'] += group['cents']


def project(data, year, control):
    rows, query = data['results'], data['query']
    require(isinstance(rows, list) and type(data['count']) is int and
            len(rows) == data['count'] <= 500, 'truncated or uncounted response')
    require(query['conditions'] == [condition(year, control)] and query['offset'] == 0
            and query['limit'] == 500 and query['count'] is True and query['results'] is True
            and TRIAL_FIELD in query['properties'], 'wrong CMS query')
    if control:
        require(len(rows) == 1, 'missing institutional control')
    seen, total, types = set(), bucket(), defaultdict(bucket)
    for r in rows:
        key = r['record_id']
        require(re.fullmatch('[1-9][0-9]*', key) and key not in seen, 'invalid or duplicate key')
        seen.add(key)
        require(r['program_year'] == str(year) and r['payment_publication_date'] == RELEASE,
                'unexpected year or publication date')
        amount = cents(r['total_amount_of_payment_usdollars'])
        kind = r['covered_recipient_type']
        require(kind in TYPES, 'review new recipient type before publication')
        if control:
            require((key, amount) == CONTROL[year] and r[TRIAL_FIELD] == 'NCT04124614'
                    and kind == TYPES[0] and r['teaching_hospital_ccn'] == '390111'
                    and r[PAYER_FIELD + 'id'] == '100000010725', 'control has changed')
        else:
            require(r[TRIAL_FIELD] == NCT and r[PAYER_FIELD + 'id'] == PAYER_ID
                    and r[PAYER_FIELD + 'name'] == PAYER, 'unexpected trial or payer')
        for b in (total, types[kind]):
            add(b, dict(rows=1, cents=amount))
    return total, types


def extract(item):
    year, control = item
    data, receipt = fetch(url_for(year, control))
    total, types = project(data, year, control)
    return year, control, total, types, dict(receipt, year=year, dataset=DATASETS[year])


def build():
    catalog, receipt = fetch(CATALOG)
    for year, uid in DATASETS.items():
        matches = [d['identifier'] for d in catalog['dataset']
                   if d['title'] == f'{year} Research Payment Data']
        require(matches == [uid], 'missing or changed CMS dataset')
    plan = [(year, False) for year in DATASETS] + [(year, True) for year in CONTROL]
    annual, types, controls, queries = {}, defaultdict(bucket), [], []
    total, check = bucket(), bucket()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for year, control, subtotal, groups, source in pool.map(extract, plan):
            if control:
                add(check, subtotal)
                controls.append(source)
            else:
                annual[str(year)] = subtotal
                queries.append(source)
                add(total, subtotal)
                for key, group in groups.items():
                    add(types[key], group)
    require(total == dict(rows=962, cents=3433251383) and check == dict(rows=2, cents=1316700),
            'frozen totals changed, reconcile before updating')
    return dict(nct=NCT, pmid='37458272', payer=PAYER, payerId=PAYER_ID,
                publicationDate=RELEASE, count=total['rows'], cents=total['cents'],
                byYear=annual, byRecipientType=dict(types), catalog=receipt, receipts=queries,
                control=dict(nct='NCT04124614', ccn='390111', count=check['rows'],
                             cents=check['cents'], receipts=controls))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new aggregate JSON file')
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('choose a new path to preserve the original snapshot')
    result = build()
    with args.destination.open('x', encoding='utf-8') as f:
        print(json.dumps(result, indent=2, sort_keys=True), file=f)
