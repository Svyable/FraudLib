"""Build docs/measures.json: six separate measures, the finding audit and the source inventory.

Run from anywhere. `--check` rebuilds in memory and compares with the committed file.
Standard library only, no network.
"""
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path
from statistics import median
import gzip
import importlib.util
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/measures.json'
MIN_RETRACTIONS = 50
MIN_CONCERNS = 20
UNSTATED = {'Notice - Limited or No Information', 'Notice - Lack of'}
UNREAD = 'Notice - Unable to Access via current resources'
UNDATED = 'Date of Article and/or Notice Unknown'
FINDING = 'Misconduct - Official Investigation(s) and/or Finding(s)'
HORIZONS = (365, 730, 1095)


def wilson(k, n, z=1.959963984540054):
    """95 percent score interval for k of n, as shares."""
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def places(rows):
    """Best and worst place each interval allows when a higher share comes first."""
    out = []
    for r in rows:
        lo, hi = r['interval']
        above = sum(x['interval'][0] > hi for x in rows)
        below = sum(x['interval'][1] < lo for x in rows)
        out.append([above + 1, len(rows) - below])
    return out


def delay(row):
    """Shortest and longest delay in days. The release gives only the year of the paper."""
    if row[11] is None or UNDATED in row[9]:
        return None
    day = date.fromisoformat(row[6])
    hi = (day - date(row[11], 1, 1)).days
    if hi < 0:
        return None
    return max(0, (day - date(row[11], 12, 31)).days), hi


def stated(row):
    """True or False when the notice was read, None when it could not be opened."""
    if UNSTATED & set(row[9]):
        return False
    return None if UNREAD in row[9] else True


def notice_group(name, rows, single=False):
    read = [stated(r) for r in rows if stated(r) is not None]
    waits = [d for d in map(delay, rows) if d]
    batches = defaultdict(list)
    for r in rows:
        batches[r[10], r[6]].append(r)
    each, wait = [], []
    for b in batches.values():
        s = [stated(r) for r in b if stated(r) is not None]
        if s:
            each.append(sum(s) / len(s))
        w = [d for d in map(delay, b) if d]
        if w:
            wait.append((median(x[0] for x in w), median(x[1] for x in w)))
    recent = [stated(r) for r in rows if r[6] >= '2021' and stated(r) is not None]
    alt = dict(batches=len(batches), batchShare=round(sum(each) / len(each), 4) if each else None,
               batchDelay=[round(median(x[i] for x in wait)) for i in (0, 1)] if wait else None,
               recent=[sum(recent), len(recent)])
    if single:
        alone = [stated(r) for r in rows if len(r[7]) == 1 and stated(r) is not None]
        alt['single'] = [sum(alone), len(alone)]
    years = [r[11] for r in rows if r[11] is not None]
    top = Counter(x for r in rows for x in r[8]).most_common(1)
    return dict(name=name, notices=len(rows), read=len(read), stated=sum(read),
                interval=wilson(sum(read), len(read)), unread=len(rows) - len(read),
                dated=len(waits), delay=[round(median(w[i] for w in waits)) for i in (0, 1)] if waits else None,
                papers=[sum(y < 2015 for y in years), sum(2015 <= y < 2021 for y in years), sum(y >= 2021 for y in years)],
                field=[top[0][0], top[0][1]] if top else None, alt=alt)


def grouped(rows, key):
    out = defaultdict(list)
    for r in rows:
        for k in set(key(r)):
            if k and k != 'Unknown':
                out[k].append(r)
    return out


KEYS = dict(journal=lambda r: [r[10]], country=lambda r: r[7], field=lambda r: r[8])


def concerns(rows, cutoff):
    """Outcome after each paper's first and only concern, using the recovery module's cohort."""
    spec = importlib.util.spec_from_file_location('recovery_build', ROOT / 'observatory/recovery/build.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = module.followup(rows, cutoff)
    by = {r[0]: r for r in rows}
    later = defaultdict(list)
    for r in rows:
        if r[1] and r[5] in ('Correction', 'Reinstatement') and UNDATED not in r[9] and r[6] <= cutoff:
            later[r[1]].append(r)
    out = []
    for x in data['cohort']:
        start = date.fromisoformat(x['concern']['stamp'])
        lags = [x['lag']] if x['lag'] is not None else []
        other = [(date.fromisoformat(r[6]) - start).days for r in later[x['doi']]
                 if not (r[2] and x['concern']['pmid'] and r[2] != x['concern']['pmid'])]
        other = [n for n in other if n >= 0]
        out.append(dict(row=by[x['concern']['id']], observed=x['observed'], retraction=x['lag'],
                        first=min(lags + other, default=None)))
    return out, Counter(x['reason'] for x in data['excluded'])


def concern_group(name, items):
    out = dict(name=name, concerns=len(items), windows={})
    for h in HORIZONS:
        full = [x for x in items if x['observed'] >= h]
        k = sum(x['first'] is not None and x['first'] <= h for x in full)
        out['windows'][str(h)] = dict(followed=len(full), resolved=k, interval=wilson(k, len(full)),
                                      retracted=sum(x['retraction'] is not None and x['retraction'] <= h for x in full))
    return out


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n'


def build():
    inputs = {}

    def read(path):
        raw = (ROOT / path).read_bytes()
        inputs[path] = sha256(raw).hexdigest()
        return json.loads(gzip.decompress(raw) if path.endswith('.gz') else raw)

    findings = read('observatory/ledger/findings.json')
    sources = read('observatory/ledger/sources.json')
    counts = read('observatory/authorities/counts.json')
    feed = read('docs/network.gz')['feeds']['rw']
    world = read('docs/observatory-data.gz')
    figures = read('docs/coverage.gz')
    registry = read('observatory/registry/summary.json')
    spread = read('observatory/registry/variance.json')
    screen = read('observatory/followup/screen.json')
    citations = read('docs/citation-audit/coverage.json')
    credits = read('docs/credits.json')
    gone = {(x['role'], x['by'], x['work']) for x in credits['withdrawals']}
    credited = [x for x in credits['items'] if (x['role'], x['by'], x['work']) not in gone]
    rows = feed['rows']
    assert len({r[0] for r in rows}) == len(rows) == feed['allRecords']
    cutoff = feed['asOf'][:10]
    F = findings['findings']

    # 1. Coverage and review depth
    g = world['global']
    labels = {x['id']: x['name'] for x in g['world']['fields']}
    located = [any(n[1] == 'Retraction' for n in w[4]) for w in world['works']]
    assert len(located) == g['world']['count']
    schools = []
    for s in world['schools']:
        top = Counter(world['works'][i][2] for i in s['works']).most_common(1)
        k = sum(located[i] for i in s['works'])
        assert len(s['works']) == s['count']
        schools.append(dict(name=s['name'], country=s['group'], id=s['id'], articles=s['total'], flagged=s['count'],
                            located=k, interval=wilson(k, s['count']),
                            field=[labels.get('https://openalex.org/subfields/%s' % top[0][0], str(top[0][0])), top[0][1]] if top else None))
    countries = []
    for c in g['countries']:
        top = max(c['fields'], key=lambda x: x['total'])
        countries.append(dict(name=c['name'], code=c['country'], articles=c['total'], flagged=c['count'],
                              years=[y[0] for y in c['years']], field=[top['name'], top['total']]))
    replayed = Counter(x['replay'] for x in F)
    coverage = dict(
        period=[2015, 2020], articles=g['world']['total'], flagged=g['world']['count'], located=sum(located),
        interval=wilson(sum(located), len(located)), unknownCountry=g['unknown']['total'],
        depth=[
            ['Medicine articles listed, 2015 to 2020', g['world']['total'], 'Index entries only. Nobody has read them here.'],
            ['Notices in the retraction data', len(rows), 'Each links a paper to an editorial notice.'],
            ['References compared with the notices', citations['measurement']['totals']['references'] + citations['synthesis']['totals']['references'], 'From 4,048 meta-analyses in open full text.'],
            ['Figures screened by software', figures['scanned'], 'From %s open papers. A screen finds candidates, not errors.' % format(len(figures['papers']), ',')],
            ['Trial age tables checked by formula', registry['eligible'], '%d means do not overlap as printed, and %d still differ once a year is allowed.' % (registry['incompatible'], registry['coarse'])],
            ['Trial age tables checked for spread', spread['sd_eligible'], 'A second formula on most of the same tables.'],
            ['Findings published on this site', len(F), 'Each has a source, an ordinary explanation and a decision.'],
            ['Findings checked again for this audit', replayed['passed'], 'Same project, saved inputs. %d were not repeated and %d need a source that could not be reached.' % (replayed['not repeated'], replayed['source not reachable'])],
            ['Findings read by a second, independent person', 0, 'None yet. This is the largest gap on the site.'],
        ], countries=countries, institutions=schools)

    # 2. Independently confirmed discrepancies
    questions = [x for x in F if x['status'] in ('open', 'explained', 'corrected', 'inconclusive') and x['decision'] != 'documented' or x['status'] == 'corrected']
    outside = Counter(x['confirmed'] for x in questions)
    confirmed = dict(total=len(questions), byClass=dict(outside),
                     strict=outside['notice'] + outside['reported'], broad=outside['notice'] + outside['reported'] + outside['authorfiles'],
                     explained=sum(x['status'] == 'explained' for x in questions),
                     shrink=[['Trial age means', registry['eligible'], registry['incompatible'], registry['coarse'], 'one year of tolerance'],
                             ['Trial age spreads', spread['sd_eligible'], screen['total']['flags'], screen['total']['stress'], 'half a year of tolerance']])

    # 3. Official findings and editorial actions
    actions = {}
    for kind, key in KEYS.items():
        actions[kind] = []
        for name, rs in sorted(grouped(rows, key).items()):
            n = Counter(r[5] for r in rs)
            if n['Retraction'] < MIN_RETRACTIONS:
                continue
            years = [r[11] for r in rs if r[11] is not None]
            actions[kind].append(dict(name=name, retraction=n['Retraction'], concern=n['Expression of concern'],
                                      correction=n['Correction'], reinstatement=n['Reinstatement'],
                                      official=sum(FINDING in r[9] for r in rs),
                                      papers=[sum(y < 2015 for y in years), sum(2015 <= y < 2021 for y in years), sum(y >= 2021 for y in years)]))
    bodies = []
    for b in counts['bodies']:
        b = json.loads(json.dumps(b))
        if b['use'] == 'outcomes':
            t = {k: sum(r[k] for r in b['rows']) for k in ('closed', 'finding', 'noFinding', 'other')}
            assert t['closed'] == t['finding'] + t['noFinding'] + t['other'], b['id']
            b['total'] = t
            b['findingInterval'] = wilson(t['finding'], t['closed'])
            b['noFindingInterval'] = wilson(t['noFinding'], t['closed'])
        bodies.append(b)
    official = dict(all=dict(Counter(r[5] for r in rows)), flagged=sum(FINDING in r[9] for r in rows),
                    groups=actions, bodies=bodies, held=counts['held'])

    # 4. Correction speed and transparency
    retractions = [r for r in rows if r[5] == 'Retraction']
    speed = dict(all=notice_group('All retraction notices', retractions), groups={})
    for kind, key in KEYS.items():
        out = [notice_group(n, rs, kind == 'country') for n, rs in sorted(grouped(retractions, key).items()) if len(rs) >= MIN_RETRACTIONS]
        out = [x for x in out if x['read'] >= MIN_RETRACTIONS]
        if kind == 'journal':
            for x, p in zip(out, places(out)):
                x['places'] = p
        speed['groups'][kind] = out

    # 5. Resolutions and exonerations
    cohort, excluded = concerns(rows, cutoff)
    resolved = dict(all=concern_group('All papers with one dated concern', cohort), excluded=dict(excluded), groups={},
                    reinstated=sum(r[5] == 'Reinstatement' for r in rows),
                    lifted=sum('EOC Lifted' in r[9] for r in rows),
                    closedNoFinding=[[b['name'], b['outcomes']['noFinding'], b['total']['noFinding'], b['total']['closed']] for b in bodies if 'total' in b],
                    cleared=[x['id'] for x in questions if x['status'] == 'explained'],
                    exonerations=sum(x['role'] == 'resolution' for x in credited))
    for kind, key in KEYS.items():
        sets = defaultdict(list)
        for x in cohort:
            for k in set(key(x['row'])):
                if k and k != 'Unknown':
                    sets[k].append(x)
        resolved['groups'][kind] = [concern_group(n, v) for n, v in sorted(sets.items())
                                    if sum(x['observed'] >= 730 for x in v) >= MIN_CONCERNS]

    # 6. Reviewer contributions and reuse
    by = defaultdict(Counter)
    for x in credited:
        by[x['by']][x['role']] += 1
    reviewers = dict(asOf=credits['asOf'], items=len(credited), roles=dict(Counter(x['role'] for x in credited)),
                     people=[dict(name=k, total=sum(v.values()), roles=dict(v)) for k, v in sorted(by.items())],
                     works=len({x['work'] for x in credited}), secondReaders=0, reuse=0)

    return dict(schema='fraudlib-measures-v1', asOf=findings['asOf'], notices=dict(asOf=cutoff, revision=feed['revision'], sha256=feed['sha256'], url=feed['url'], rows=len(rows)),
                inputs=inputs, thresholds=dict(retractions=MIN_RETRACTIONS, concerns=MIN_CONCERNS),
                measures=dict(coverage=coverage, confirmed=confirmed, official=official, speed=speed, resolved=resolved, reviewers=reviewers),
                findings=findings, sources=sources)


def main():
    text = dump(build())
    if '--check' in sys.argv[1:]:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit('docs/measures.json is out of date. Run: python3 observatory/ledger/build.py')
        print('Measures match their inputs.')
    else:
        OUT.write_text(text)
        print('Wrote', OUT.relative_to(ROOT), len(text))


if __name__ == '__main__':
    main()
