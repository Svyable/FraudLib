"""Run locally without network. Publish aggregate counts only, never the review queue."""
import argparse
import gzip
import json
import os
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from collect import END, START, query, sha

HERE = Path(__file__).resolve().parent
TOTAL = 'Total of all reporting groups'
HEADER = 'absolute_difference_years\trounding_radius_years\ttrials\n'


def number(s):
    """Positive fixed-point mean and closed half-unit radius at its printed precision."""
    if not isinstance(s, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', s):
        return None
    value = Fraction(s)
    if value <= 0:
        return None
    return value, Fraction(1, 2 * 10**len(s.partition('.')[2]))


def residual(counts, means):
    """The last row is the total. All values are exact rationals."""
    n = counts[-1]
    if n != sum(counts[:-1]) or min(counts) <= 0 or len(counts) != len(means):
        raise ValueError('Invalid partition')
    m, radius = means[-1]
    weighted = sum(k * x for k, (x, _) in zip(counts[:-1], means[:-1])) / n
    width = sum(k * r for k, (_, r) in zip(counts[:-1], means[:-1])) / n
    return abs(weighted - m), width + radius


def group_values(rows, ids):
    if len(rows) != len(ids) or {r.get('groupId') for r in rows} != set(ids):
        return []
    by_id = {r['groupId']: r.get('value', '') for r in rows}
    return [by_id[i] for i in ids]


def check(baseline):
    """Return the first exclusion reason or a residual plus private review evidence."""
    groups = baseline.get('groups', [])
    ids = [g.get('id') for g in groups]
    totals = [g for g in groups if g.get('title') == 'Total']
    if (len(groups) < 3 or len(totals) != 1 or totals[0].get('description') != TOTAL
            or not all(ids) or len(set(ids)) != len(ids)):
        return 'group_layout'
    ids.remove(totals[0]['id'])
    ids.append(totals[0]['id'])
    age = [m for m in baseline.get('measures', []) if m.get('title') == 'Age, Continuous']
    if (len(age) != 1 or age[0].get('paramType') != 'MEAN'
            or age[0].get('unitOfMeasure', '').lower() not in ('year', 'years')):
        return 'age_measure'
    m = age[0]
    if (baseline.get('typeUnitsAnalyzed') or baseline.get('populationDescription')
            or m.get('populationDescription') or m.get('description') or m.get('denoms')
            or m.get('denomUnitsSelected', 'Participants') != 'Participants'):
        return 'alternate_population_or_description'
    denoms = baseline.get('denoms', [])
    if len(denoms) != 1 or denoms[0].get('units') != 'Participants':
        return 'participant_denominator'
    raw = group_values(denoms[0].get('counts', []), ids)
    if not raw or any(not re.fullmatch(r'[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+', s)
                      for s in raw):
        return 'participant_denominator'
    counts = [int(s.replace(',', '')) for s in raw]
    if sum(counts[:-1]) != counts[-1]:
        return 'nonadditive_counts'
    classes = m.get('classes', [])
    if len(classes) != 1 or classes[0].get('title'):
        return 'subgroups'
    cats = classes[0].get('categories', [])
    if len(cats) != 1 or cats[0].get('title'):
        return 'subgroups'
    values = group_values(cats[0].get('measurements', []), ids)
    means = [number(v) for v in values]
    if not means or None in means:
        return 'missing_or_unsupported_mean'
    return residual(counts, means), dict(group_ids=ids, counts=counts, means=values)


def summarise(hist):
    return dict(eligible=sum(hist.values()),
                incompatible=sum(k for (d, r), k in hist.items() if d > r),
                coarse=sum(k for (d, _), k in hist.items() if d > 1))


def project(folder):
    manifest = json.loads((folder / 'manifest.json').read_text())
    seen, hist, reasons, queue = set(), Counter(), Counter(), []
    countries, eligible_countries, page_log = set(), set(), []
    token, previous = None, ''
    for i, page in enumerate(manifest['pages'], 1):
        name = f'page-{i:03d}.json.gz'
        if page['name'] != name or page['url'] != query(token) or (i > 1 and not token):
            raise ValueError('Broken pagination')
        raw = gzip.decompress((folder / name).read_bytes())
        data = json.loads(raw)
        if (sha(raw) != page['sha256'] or len(data['studies']) != page['rows']
                or data.get('totalCount', manifest['total']) != manifest['total']):
            raise ValueError('Page mismatch')
        page_log.append(dict(page=i, received=page['date'], rows=page['rows'],
                             request_sha256=sha(page['url'].encode()), sha256=sha(raw)))
        token = data.get('nextPageToken')
        for trial in data['studies']:
            p = trial['protocolSection']
            key = p['identificationModule']['nctId']
            date = p['statusModule']['resultsFirstPostDateStruct']['date']
            if (key in seen or not re.fullmatch(r'NCT[0-9]{8}', key) or not trial['hasResults']
                    or p['designModule']['studyType'] != 'INTERVENTIONAL'
                    or p['statusModule']['overallStatus'] != 'COMPLETED'
                    or not START <= date <= END or date < previous):
                raise ValueError('Unexpected cohort membership or sort order')
            seen.add(key)
            previous = date
            labels = {r['country'] for r in p.get('contactsLocationsModule', {})
                      .get('locations', []) if r.get('country')}
            countries.update(labels)
            row = check(trial.get('resultsSection', {}).get('baselineCharacteristicsModule', {}))
            if isinstance(row, str):
                reasons[row] += 1
                continue
            eligible_countries.update(labels)
            (d, r), details = row
            hist[d, r] += 1
            if d > r:
                queue.append(dict(nct=key, residual=str(d), radius=str(r), **details))
    if token or len(seen) != manifest['total']:
        raise ValueError('Incomplete batch')
    receipt = dict(source=manifest['source'], version=manifest['version'], query=query(),
                   pages=page_log, countries=sorted(countries),
                   eligible_countries=sorted(eligible_countries), exclusions=dict(sorted(reasons.items())))
    margins = HEADER + ''.join(f'{d}\t{r}\t{k}\n' for (d, r), k in sorted(hist.items()))
    return receipt, margins, queue


def verify(receipt, margins):
    pages = receipt['pages']
    if (receipt['source'] != 'ClinicalTrials.gov' or receipt['query'] != query()
            or not pages or pages[0]['request_sha256'] != sha(query().encode())):
        raise ValueError('Unexpected source')
    for i, page in enumerate(pages, 1):
        if (page['page'] != i or not 0 < page['rows'] <= 500
                or not all(re.fullmatch('[0-9a-f]{64}', page[k]) for k in ('request_sha256','sha256'))):
            raise ValueError('Invalid page receipt')
    if not margins.startswith(HEADER):
        raise ValueError('Missing margin header')
    hist = {}
    for line in margins.splitlines()[1:]:
        diff, radius, count = line.split('\t')
        d, r, k = Fraction(diff), Fraction(radius), int(count)
        if d < 0 or not 0 < r <= 1 or k <= 0 or (d, r) in hist:
            raise ValueError('Invalid margin frequency')
        hist[d, r] = k
    total = sum(p['rows'] for p in pages)
    reasons = receipt['exclusions']
    countries, eligible = receipt['countries'], receipt['eligible_countries']
    if (countries != sorted(set(countries)) or eligible != sorted(set(eligible))
            or not set(eligible) <= set(countries) or any(k <= 0 for k in reasons.values())
            or sum(reasons.values()) + sum(hist.values()) != total):
        raise ValueError('Batch accounting mismatch')
    return dict(source=receipt['source'], dataTimestamp=receipt['version']['dataTimestamp'],
                trials=total, sites=len(countries), eligible_sites=len(eligible),
                **summarise(hist), exclusions=reasons)


def encode(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, help='Replay the original private capture')
    parser.add_argument('--output', type=Path, help='Write a fresh projection to a new directory')
    args = parser.parse_args()
    if args.output and not args.capture:
        parser.error('--output requires --capture')
    if args.capture:
        rec, margins, queue = project(args.capture)
        if args.output:
            if args.capture.resolve().is_relative_to(HERE.parents[1]):
                raise ValueError('Private input and queue must be outside this repository')
            os.umask(0o077)
            args.output.mkdir()
            (args.capture / 'review.json').write_text(encode(queue))
            (args.output / 'queries.json').write_text(encode(rec))
            (args.output / 'margins.tsv').write_text(margins)
            (args.output / 'summary.json').write_text(encode(verify(rec, margins)))
        elif (rec != json.loads((HERE / 'queries.json').read_text())
                or margins != (HERE / 'margins.tsv').read_text()):
            raise ValueError('Private replay differs from published release')
    root = args.output or HERE
    result = verify(json.loads((root / 'queries.json').read_text()), (root / 'margins.tsv').read_text())
    if result != json.loads((root / 'summary.json').read_text()):
        raise ValueError('Summary mismatch')
    print(encode(result), end='')


if __name__ == '__main__':
    main()
