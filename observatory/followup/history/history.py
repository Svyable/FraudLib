"""Reconcile two baseline snapshots and check update dates for the wide mean screen."""
import argparse
import gzip
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import archive

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'registry'))
import audit  # noqa: E402

SOURCE = 'https://clinicaltrials.gov/api/v2/studies?'
FIELDS = 'NCTId,StatusModule,DesignModule,BaselineCharacteristicsModule,ParticipantFlowModule'
ROLE = re.compile(r'\b(?:caregivers?|parents?|support persons?|clinicians?|providers?|'
                  r'staff members?|family members?)\b', re.I)
YOUTH = re.compile(r'\b(?:children|child|youth|adolescents?)\b', re.I)
ADULT = re.compile(r'\badults?\b', re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + '\n'


def cohorts(folder, review):
    """Recover the selected population without relying on any external list of flags."""
    rec = json.loads((folder / 'manifest.json').read_text())
    pages = rec['pages']
    keys, dataset, last = set(), {}, None
    for i, p in enumerate(pages, 1):
        path = f'page-{i:03d}.json.gz'
        if p['name'] != path or p['url'] != audit.query(last) or (i > 1 and not last):
            raise ValueError('Broken page chain')
        body = gzip.decompress((folder / path).read_bytes())
        if sha(body) != p['sha256']:
            raise ValueError('Source hash mismatch')
        page = json.loads(body)
        last = page.get('nextPageToken')
        for trial in page['studies']:
            key = trial['protocolSection']['identificationModule']['nctId']
            if not re.fullmatch(r'NCT[0-9]{8}', key) or key in keys:
                raise ValueError('Invalid or repeated trial')
            keys.add(key)
            b = trial.get('resultsSection', {}).get('baselineCharacteristicsModule', {})
            row = audit.check(b)
            if not isinstance(row, str) and row[0][0] > 1:
                dataset[key] = (b, row[1], p['sha256'])
    if last or len(keys) != rec['total'] or not dataset:
        raise ValueError('Incomplete or empty batch')
    if review:
        rows = [r for r in json.loads(review.read_text()) if r['wide']]
        if len(rows) != len(dataset) or {r['id'] for r in rows} != set(dataset):
            raise ValueError('Private review population mismatch')
        for row in rows:
            args = dataset[row['id']][1]
            if (row['groups'], row['n'], row['means']) != (args['group_ids'], args['counts'], args['means']):
                raise ValueError('Private review table mismatch')
        dataset = {r['id']: dataset[r['id']] for r in rows}
    return dataset, rec['version']


def current(ids, folder, download):
    params = {'filter.ids': ','.join(ids), 'fields': FIELDS, 'pageSize': 100, 'countTotal': 'true'}
    if len(ids) > 100:
        raise ValueError('Split larger cohorts into batches before refreshing')
    url = SOURCE + urlencode(params)
    path = folder / 'v2.gz'
    if download and not path.exists():
        with urlopen(Request(url, headers={'Accept-Encoding': 'gzip'}), timeout=90) as res:
            body = res.read()
            if res.headers.get('Content-Encoding') == 'gzip':
                body = gzip.decompress(body)
            path.write_bytes(gzip.compress(body, mtime=0))
    body = gzip.decompress(path.read_bytes())
    payload = json.loads(body)
    studies = {t['protocolSection']['identificationModule']['nctId']: t for t in payload['studies']}
    if (set(studies) != set(ids) or payload['totalCount'] != len(ids)
            or len(payload['studies']) != len(ids) or payload.get('nextPageToken')):
        raise ValueError('Incomplete detail query')
    return studies, dict(url=url, sha256=sha(body))


def chronology(status):
    first = status['resultsFirstPostDateStruct']['date']
    latest = status['lastUpdatePostDateStruct']['date']
    first_submit = status['resultsFirstSubmitQcDate']
    last_submit = status['lastUpdateSubmitDate']
    earlier = status.get('dispFirstPostDateStruct', {}).get('date')
    if first == latest and first_submit == last_submit:
        label = 'same_dates'
    elif latest > first and last_submit > first_submit:
        label = 'later_update'
    else:
        label = 'ambiguous'
    return dict(status=label, results_first_submitted=status['resultsFirstSubmitDate'],
                results_first_posted=first, results_first_submit_qc=first_submit,
                last_update_submitted=last_submit, last_update_posted=latest,
                disp_first_posted=earlier, earlier_disp=bool(earlier and earlier < first),
                update_after_snapshot=latest > archive.SNAPSHOT)


def signs(t):
    rs = t['resultsSection']
    b, f = rs['baselineCharacteristicsModule'], rs['participantFlowModule']
    labels = [x['title'] for x in b['groups'] if x['title'] != 'Total']
    role = any(ROLE.search(x) for x in labels)
    mixed_age = any(ADULT.search(x) for x in labels) and any(YOUTH.search(x) for x in labels)
    p = t['protocolSection']['designModule']
    enrollment = p['enrollmentInfo']
    periods = f['periods']
    starts = [m for m in periods[0]['milestones'] if m['type'] == 'STARTED']
    first_n = None
    if len(starts) == 1:
        nums = [a.get('numSubjects', '') for a in starts[0]['achievements']]
        if nums and all(re.fullmatch(r'[0-9]+', n) for n in nums):
            first_n = sum(map(int, nums))
    return dict(role_label=role, age_strata=mixed_age,
                model=p.get('designInfo', {}).get('interventionModel'),
                enrolled=enrollment['count'] if enrollment['type'] == 'ACTUAL' else None,
                first_period_started=first_n, periods=len(periods),
                flow_other_units=bool(f.get('typeUnitsAnalyzed')),
                pre_assignment_note=bool(f.get('preAssignmentDetails')),
                recruitment_note=bool(f.get('recruitmentDetails')),
                first_start_note=bool(starts and (starts[0].get('comment') or
                    any(a.get('comment') for a in starts[0].get('achievements', [])))))


def comparison(t, original, earlier):
    b, args, page = original
    if t['resultsSection']['baselineCharacteristicsModule'] != b:
        raise ValueError('Current baseline differs from primary screen. Review the newer capture.')
    groups = args['group_ids']
    m = next(x for x in b['measures'] if x['title'] == 'Age, Continuous')
    values = {x['groupId']: x for x in m['classes'][0]['categories'][0]['measurements']}
    today = dict(counts=dict(zip(groups, args['counts'])), values={
        k: [values[k]['value'], m['dispersionType'], values[k].get('spread', '')] for k in groups})
    if set(earlier['counts']) != set(groups) or set(earlier['values']) != set(groups):
        raise ValueError('Snapshot populations or keys changed. Inspect their grouping before matching.')
    fields = dict(counts_same=today['counts'] == earlier['counts'],
                  means_same=all(today['values'][k][0] == earlier['values'][k][0] for k in groups),
                  dispersion_same=all(today['values'][k][1:] == earlier['values'][k][1:] for k in groups))
    dates = chronology(t['protocolSection']['statusModule'])
    context = signs(t)
    total = args['counts'][-1]
    context.update(baseline=total,
                   enrollment_diff=context['enrolled'] is not None and context['enrolled'] != total,
                   first_period_diff=context['first_period_started'] is not None and
                   context['first_period_started'] != total)
    return dict(dates=dates, context=context, previous_snapshot=earlier,
                current=today, snapshot_match=fields, all_match=all(fields.values()),
                raw_page_sha256=page, first_table_verified=False)


def metrics(row):
    dates, context = row['dates'], row['context']
    sd = [r[2] for r in row['current']['values'].values() if r[1] == 'STANDARD_DEVIATION']
    equal = context['baseline']==context['first_period_started']==context['enrolled']
    mixed = context['role_label'] or context['age_strata']
    simple = equal and not mixed and context['periods']==1 and context['model']=='PARALLEL' and not context['flow_other_units']
    return dict(same_dates=dates['status']=='same_dates', later_update=dates['status']=='later_update',
                ambiguous=dates['status']=='ambiguous', earlier_disp=dates['earlier_disp'],
                updated_since_archive=dates['update_after_snapshot'],
                same_age_fields=row['all_match'], has_sd=bool(sd),
                all_sd_numeric=bool(sd) and all(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', s) for s in sd),
                role_or_age=mixed, parallel_subset=simple,
                multiple_periods=context['periods'] > 1,
                first_period_diff=context['first_period_diff'], enrollment_diff=context['enrollment_diff'],
                all_three_equal=equal,
                note_present=any(context[k] for k in ('pre_assignment_note','recruitment_note','first_start_note')),
                has_other_flow_units=context['flow_other_units'])


def summary(ledger):
    hist = ledger['histogram']
    if not hist or not all(type(r['count']) is int and r['count'] > 0 and
                           all(type(v) is bool for k,v in r.items() if k != 'count') for r in hist):
        raise ValueError('Invalid anonymous histogram')
    if any(sum(r[k] for k in ('later_update','same_dates','ambiguous')) != 1 or
           (r['all_sd_numeric'] and not r['has_sd']) or
           (r['parallel_subset'] and (not r['all_three_equal'] or r['role_or_age'] or
                                     r['multiple_periods'] or r['has_other_flow_units'])) or
           (r['all_three_equal'] and (r['first_period_diff'] or r['enrollment_diff'])) for r in hist):
        raise ValueError('Inconsistent markers')
    fields = {k for k in hist[0] if k != 'count'}
    return dict(version=ledger['version'], archive=ledger['archive'], studies=sum(r['count'] for r in hist),
                **{k:sum(r['count'] for r in hist if r[k]) for k in sorted(fields)})


def replay(args):
    out = args.private
    if out.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError('Keep working files outside the repository')
    os.umask(0o077)
    out.mkdir(exist_ok=True)
    batch, version = cohorts(args.capture, args.review)
    studies, receipt = current(batch, out, args.download)
    old, prior = archive.extract(out, batch, args.download)
    records = {k: comparison(studies[k], batch[k], old[k]) for k in batch}
    hist = Counter(tuple(sorted(metrics(v).items())) for v in records.values())
    ledger = dict(version=version, archive=archive.SNAPSHOT, evidence=dict(
                  source_snapshot=prior, registry_detail_sha256=receipt['sha256'],
                  registry_request_sha256=sha(receipt['url'].encode()), fields=FIELDS),
                  histogram=[dict(terms, count=n) for terms,n in sorted(hist.items())])
    provenance = dict(source='ClinicalTrials.gov', version=version, query=receipt, historical=prior)
    (out/'result.json').write_text(dump(records))
    (out/'queries.json').write_text(dump(provenance))
    (out/'histogram.json').write_text(dump(ledger))
    (out/'summary.json').write_text(dump(summary(ledger)))
    return summary(ledger)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path)
    parser.add_argument('--private', type=Path)
    parser.add_argument('--review', type=Path)
    parser.add_argument('--download', action='store_true')
    args = parser.parse_args()
    if args.capture and args.private:
        print(dump(replay(args)))
    elif args.capture or args.private or args.download or args.review:
        parser.error('Specify both --capture and --private')
    else:
        values = summary(json.loads((HERE/'histogram.json').read_text()))
        if values != json.loads((HERE/'summary.json').read_text()):
            raise ValueError('Summary mismatch')
        print(dump(values))
