# SPDX-License-Identifier: 0BSD
"""Join public notice records to two PubMed role snapshots and directed links."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import gzip
import io
import json
import os
from pathlib import Path
import re
import subprocess

import links

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
DEST = DOCS / 'leaderboards'
BASE = 'https://svyable.github.io/FraudLib/leaderboards/'
ROLES = ['retracted', 'retraction_notice', 'corrected', 'erratum', 'concern',
         'concern_notice', 'republished', 'replacement']
BIT = {'Retraction': 8, 'Correction': 32, 'Expression of concern': 128}
ACTIONS = {
    'hold': ['Separate identifiers', 'Keep these records apart. Check the original and notice identifiers against the publisher history before joining them.'],
    'restore': ['Verify reinstatement', 'Read the publisher’s latest version and the restoration notice. Do not infer a prior retraction from this entry.'],
    'missing': ['Find identifiers', 'Find each missing PMID from the DOI or citation. If the journal is outside PubMed, record the coverage limit.'],
    'absent': ['Check index coverage', 'Look for a replacement, deleted citation or indexing delay. Confirm the identifier against the current publisher page.'],
    'partial': ['Compare PubMed roles', 'Check both publication types and the directional CommentsCorrections fields. Compare publication and indexing dates.'],
    'match': ['Verify notice scope', 'Read the article and notice. Confirm their reciprocal links and which claims the notice actually changes.'],
}
FIELDS = ['id', 'doi', 'article', 'noticeDoi', 'notice', 'kind', 'date', 'journal',
          'publisher', 'bucket', 'reason', 'before', 'after', 'directions', 'source',
          'checked', 'other', 'dois', 'identity', 'fingerprint']
VALID_PID = re.compile('[1-9][0-9]{0,7}')


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def digest(data):
    return sha256(data).hexdigest()


def load(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def read_index(path, frame=None):
    """CI uses the verified scratch blocks. Local replay verifies git checkouts."""
    if frame is None:
        raw = (path / 'coverage.json').read_bytes()
        data = json.loads(raw)
        if data['format'] != 1 or data['roles'] != ROLES or data['width'] != 100000:
            raise ValueError('Unexpected PubMed format')
        sha = subprocess.check_output(['git', '-C', path, 'rev-parse', 'HEAD'], text=True).strip()
        if subprocess.check_output(['git', '-C', path, 'status', '--porcelain']):
            raise ValueError('Expected a clean index checkout')
        frame = dict(sha=sha, manifest=digest(raw), latest=data['latest'])
        blocks = {}
        for k, expected in data['blocks'].items():
            block = gzip.decompress((path / f'{int(k)}.gz').read_bytes())
            if digest(block) != expected:
                raise ValueError('Index digest mismatch')
            blocks[int(k)] = block
    else:
        blocks = {int(p.name): p.read_bytes() for p in path.iterdir()}
    if not blocks or any(len(b) != 200000 for b in blocks.values()):
        raise ValueError('Missing or truncated PubMed blocks')
    return {**{k: frame[k] for k in ('sha', 'manifest')},
            **{k: frame['latest'][k] for k in ('date', 'through', 'articles')}}, blocks


def mask(blocks, pid):
    k, i = divmod(int(pid), 100000)
    block = blocks.get(k)
    return int.from_bytes(block[2*i:2*i+2], 'little') if block else 0


def roles(blocks, article, notice, bit):
    a, n = mask(blocks, article), mask(blocks, notice)
    # Bits 1 and 2 encode roles. Bits 4 and 8 distinguish unavailable articles.
    return (int(bool(a & bit)) + 2 * bool(n & (bit << 1))
            + 4 * (not a & 1) + 8 * (not n & 1))


def classify(row, held, conflicts, indexes):
    i, doi, a, nd, n, kind = row[:6]
    if i in held:
        return 'hold', 'Excluded by source review', None, None
    if doi and doi in conflicts:
        return 'hold', 'One original DOI has conflicting PMIDs', None, None
    if (doi and doi == nd) or (a and a == n):
        return 'hold', 'Original and notice share an identifier', None, None
    if kind == 'Reinstatement':
        return 'restore', 'No corresponding PubMed role test', None, None
    if not all(VALID_PID.fullmatch(p) for p in (a, n)):
        return 'missing', 'Incomplete PMID pair', None, None
    before, after = (roles(blocks, a, n, BIT[kind]) for blocks in indexes)
    status = 'absent' if after >= 4 else 'match' if after == 3 else 'partial'
    return status, '', before, after


def identity(original, notice, dois):
    if dois is None:
        return 'unchecked'
    pairs = [(original.strip().lower(), dois[0]), (notice.strip().lower(), dois[1])]
    if any(key and ids and ids != [key] for key, ids in pairs):
        return 'different'
    return 'same' if all(key and ids for key, ids in pairs) else 'missing'


def priority(r):
    # A role change precedes stable work. Rank the reasons, never the subjects.
    before, after = r['before'], r['after']
    changed = before != after
    band = (0 if changed and before == 3 else 1 if changed else
            2 if r['identity'] == 'different' else
            3 if r['source'] == 'efetch' and r['directions'] != 3 else
            4 if r['bucket'] in ('partial', 'absent') else
            5 if r['bucket'] in ('hold', 'restore') else
            6 if r['bucket'] == 'missing' else 7)
    return (band, -int(r['date'].replace('-', '') or 0), r['id'])


def reconcile(feed, held, indexes, prior=None, live=False, batches=links.BATCHES):
    rows = feed['rows']
    if (len(rows) != feed['allRecords'] or len({r[0] for r in rows}) != len(rows)
            or not rows or any(type(r[0]) is not int or r[0] <= 0 or
                               r[5] not in (*BIT, 'Reinstatement') for r in rows)):
        raise ValueError('Notice feed has incomplete, repeated or unsupported rows')
    by_doi = defaultdict(set)
    for _, doi, pmid, *_ in rows:
        if doi and pmid:
            by_doi[doi].add(pmid)
    conflicts = {d for d, ids in by_doi.items() if len(ids) > 1}
    work = []
    for row in rows:
        i, doi, a, nd, n, kind, date, _, _, reasons, journal, _, publisher = row[:13]
        bucket, reason, before, after = classify(row, held, conflicts, indexes)
        if any(re.search('date.*unknown', s, re.I) for s in reasons) or date > feed['asOf'][:10]:
            date = ''
        work.append(dict(id=i, doi=doi, article=a, noticeDoi=nd, notice=n, kind=kind,
                         date=date, journal=journal, publisher=publisher, bucket=bucket,
                         reason=reason, before=before, after=after, directions=None,
                         checked='', source='', other=[], dois=None, identity='unchecked'))
    triples = [(r['article'], r['notice'], r['kind']) for r in sorted(work, key=priority)
               if r['after'] is not None]
    receipts = links.check(triples, DOCS / 'pubmed.gz', prior, live, batches)
    for r in work:
        if r['after'] is not None:
            key = '/'.join((r['article'], r['notice'], r['kind']))
            check = receipts['checks'].get(key)
            if check:
                r.update(directions=check['directions'], source=check['source'], checked=check['date'],
                         other=check.get('other', []), dois=check.get('dois'))
                r['identity'] = identity(r['doi'], r['noticeDoi'], r['dois'])
        # A substantive update invalidates a local check. Re-fetching identical fields does not.
        r['fingerprint'] = digest(encode([r[k] for k in FIELDS if k not in
                                         ('before', 'fingerprint', 'checked')]))[:24]
    return sorted(work, key=priority), receipts


def tally(rows):
    counts = Counter(r['bucket'] for r in rows)
    changed = [r for r in rows if r['before'] != r['after']]
    tested = counts['absent'] + counts['partial'] + counts['match']
    return dict(records=len(rows), tested=tested, aligned=counts['match'],
                alternate=sum(bool(r['other']) for r in rows),
                doiChecks=dict(Counter(r['identity'] for r in rows)),
                changed=len(changed), gained=sum(r['after'] == 3 for r in changed),
                lost=sum(r['before'] == 3 for r in changed),
                linked=sum(r['directions'] == 3 for r in rows),
                buckets={k: counts[k] for k in ACTIONS})


def checkpoint():
    try:
        raw = subprocess.check_output(['curl', '-fsS', '--max-time', '20', '--max-filesize',
                                       '10000000', BASE + 'state.gz'], stderr=subprocess.DEVNULL)
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            saved = json.loads(f.read(64000001))
        if saved['schema'] != 1 or not isinstance(saved['links']['checks'], dict):
            raise ValueError('Unknown checkpoint')
        for row in saved['history']:
            if (not re.fullmatch(r'\d{4}-\d\d-\d\d', row['day']) or
                    not isinstance(row['catalog'], str) or any(
                        type(row[k]) is not int or row[k] < 0
                        for k in ('records', 'tested', 'aligned', 'linked', 'through'))):
                raise ValueError('Invalid history')
        return saved
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, EOFError):
        return None


def history(previous, day, source, frame, stats, warnings):
    series = previous['history'] if previous else []
    if series and (series[-1]['day'] > day or series[-1]['through'] > frame['through']
                   or series[-1]['catalog'] > source['asOf']):
        warnings.append('A source predates the last release. History paused. Check the snapshot dates.')
        return series
    entry = {k: stats[k] for k in ('records', 'tested', 'aligned', 'linked')}
    entry.update(day=day, catalog=source['asOf'], through=frame['through'])
    return [r for r in series if r['day'] != day][-89:] + [entry]


def next_step(r):
    if r['identity'] == 'different':
        return 'Resolve the DOI difference before comparing labels. Read both publisher records separately.'
    if r['other']:
        return ('Compare versions and read the notice to reconcile ' +
                ', '.join(r['other']) + ' with the catalog label ' + r['kind'] + '.')
    if r['source'] == 'efetch' and r['directions'] != 3:
        return 'Check both publisher records and look for a replacement or differently indexed notice.'
    return ACTIONS[r['bucket']][1]


def write(work, checks, source, frames, previous, now, warnings):
    stats = tally(work)
    series = history(previous, now[:10], source, frames[-1], stats, warnings)
    warnings.extend(checks['warnings'])
    DEST.mkdir(exist_ok=True)
    payload = gzip.compress(encode([[r[k] for k in FIELDS] for r in work]), compresslevel=6, mtime=0)
    (DEST / 'queue.gz').write_bytes(payload)
    (DEST / 'state.gz').write_bytes(gzip.compress(encode(dict(schema=1, history=series,
                                                              links=checks)), mtime=0))
    report = dict(schema=1, generated=now, revision=os.getenv('GITHUB_SHA', 'local'),
                  source={k: source[k] for k in ('asOf', 'checked', 'revision', 'sha256', 'url')},
                  frames=frames, warnings=warnings, stats=stats, history=series, actions=ACTIONS,
                  links={k: v for k, v in checks.items() if k not in ('checks', 'retries', 'warnings')},
                  fields=FIELDS, sha256=digest(payload), reverse=links.RELATIONS)
    (DEST / 'summary.json').write_bytes(encode(report))
    digest_rows = [dict(r, nextStep=next_step(r), url=BASE + '?id=' + str(r['id']))
                   for r in work[:25]]
    (DEST / 'today.json').write_bytes(encode(dict(snapshot=report, items=digest_rows)))
    message = ['## [Notice review](%s)' % BASE, '',
               f"{len(work):,} catalog rows · {stats['tested']:,} testable PMID pairs · "
               f"{stats['aligned']:,} with both roles · {stats['linked']:,} with both expected link directions.",
               f"{stats['doiChecks'].get('different', 0):,} records need DOI reconciliation before interpretation.",
               f"{stats['alternate']:,} records have reciprocal links of another type. Review their version history.",
               f"{stats['changed']:,} rows changed role or index availability between "
               f"{frames[0]['date']} and {frames[1]['date']}. A role match does not verify a link.",
               '', *warnings, '', '|Next check|Records|', '|---|---:|']
    message.extend(f'|{ACTIONS[k][0]}|{n:,}|' for k, n in stats['buckets'].items())
    message.extend(['', '### First five records', ''])
    message.extend(f"- [RW {r['id']}]({r['url']}) · {r['nextStep']}" for r in digest_rows[:5])
    print(json.dumps(stats), 'compressed bytes', len(payload))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write('\n'.join(message) + '\n')


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--roles', type=Path)
    group.add_argument('--indexes', type=Path, nargs=2)
    args = parser.parse_args()
    warnings = []
    if args.roles:
        meta = load(DOCS / 'editorial-changes.gz')
        if meta['roles'] != ROLES:
            raise ValueError('Unexpected role order')
        if meta['warning']:
            warnings.append(meta['warning'])
        inputs = [read_index(args.roles / label, frame) for label, frame in
                  zip(('before', 'after'), meta['frames'][-2:], strict=True)]
    else:
        inputs = [read_index(p) for p in args.indexes]
    frames, indexes = zip(*inputs)
    if frames[0]['through'] >= frames[1]['through']:
        raise ValueError('Expected forward PubMed snapshots')
    db = load(DOCS / 'network.gz')
    if (db['version'], db['edition']) != (2, 'public'):
        raise ValueError('Expected public network v2')
    source = db['feeds']['rw']
    if source.get('failure') or source.get('retained'):
        warnings.append('Notice feed refresh failed. The earlier catalog was retained.')
    prod = (os.getenv('GITHUB_REF') == 'refs/heads/main' and os.getenv('GITHUB_EVENT_NAME')
            in ('push', 'schedule', 'workflow_dispatch') and args.roles is not None)
    previous = checkpoint() if prod else None
    if previous is None:
        warnings.append('Baseline release. No previous dashboard history is available.')
    held = set(load(ROOT / 'observatory/economics/references.json')['excluded'])
    pilot = links.seed(Path(__file__).with_name('relations.json'))
    if previous:
        for key, check in previous['links']['checks'].items():
            if check.get('source') == 'efetch' and check['date'] >= pilot['checks'].get(key, {}).get('date', ''):
                pilot['checks'][key] = check
        pilot['retries'] = previous['links'].get('retries', {})
    budget = 20 if os.getenv('GITHUB_EVENT_NAME') == 'schedule' else links.BATCHES
    work, checks = reconcile(source, held, indexes, pilot, prod, budget)
    write(work, checks, source, frames, previous, datetime.now(timezone.utc).isoformat(), warnings)


if __name__ == '__main__':
    main()
