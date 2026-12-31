# SPDX-License-Identifier: 0BSD
"""Rebuild the world directory, proof inputs and editorial change ledger."""
import array
import collections
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import time
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
REGISTRY = 'https://raw.githubusercontent.com/ror-community/ror-data/a63a96024ffd0f20fb3c8495ca88a36464b29979/v2.17-2026-12-14-ror-data.zip'
PUBLISHER = 'https://raw.githubusercontent.com/elifesciences/elife-article-xml/35b095bc4b3b9d1d9f7c66e0f27c923b6e97c804/articles/'
BEFORE = 'f80772c7c5bf615537eb76ce9d6205a4895d93bb'
AFTER = '7decdadab5ea4d417077ae131c053bd5c1d8ed96'
ROLES = ['retracted', 'retraction_notice', 'corrected', 'erratum', 'concern', 'concern_notice', 'republished', 'replacement']


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def get(url, limit=70000000, timeout=85, retries=2):
    return subprocess.check_output(['curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
        '--max-time', str(timeout), '--retry', str(retries), '--max-filesize', str(limit),
        '-A', 'FraudLib/1.0 (https://github.com/Svyable/FraudLib)', url],
        timeout=(timeout+6)*(retries+1), stderr=subprocess.DEVNULL)


def source(url, blob):
    raw = get(url)
    actual = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
    require(actual == blob, 'Git blob mismatch ' + url)
    return raw


def save(name, obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    if name.endswith('.gz'):
        data = gzip.compress(data, compresslevel=6, mtime=0)
    (DOCS / name).write_bytes(data)
    print(name, len(data), digest(data), flush=True)


def ror(value):
    token = re.sub(r'^(?:https?://)?ror\.org/', '', (value or '').lower().strip())
    return token if re.fullmatch(r'0[0-9a-z]{6}[0-9]{2}', token) else ''


def directory():
    raw = source(REGISTRY, '99b2e03542483b8a10ad1747db09af67208e17c7')
    require(digest(raw) == '7811484f69ecc2db94d1ecf2f74a7a6e82d0103722295c36094cda9c996392e8', 'ROR archive SHA-256')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = [f for f in z.namelist() if f.endswith('.json') and '__MACOSX' not in f]
        require(len(files) == 1, 'expected one ROR JSON file')
        rows = json.loads(z.read(files[0]))
    require(len(rows) == 153858, 'ROR v2.17 row count')
    countries, orgs = {}, {}
    for x in rows:
        key = ror(x['id'])
        require(key and key not in orgs, 'invalid or duplicate ROR')
        names = [n['value'] for n in x['names'] if 'ror_display' in n['types']]
        require(len(names) == 1, 'display name missing or ambiguous')
        other = sorted({n['value'] for n in x['names']} - set(names))
        locations = []
        for location in x['locations']:
            place = location['geonames_details']
            code = place.get('country_code') or '??'
            countries[code] = place.get('country_name') or code
            locations.append([code, place.get('name') or ''])
        require(x['status'] in ('active', 'inactive', 'withdrawn'), 'new status')
        orgs[key] = [key, names[0], locations, x['status'], x['types'], other]
    del rows
    fixed = json.loads(gzip.decompress((DOCS/'observatory-data.gz').read_bytes()))
    school = {}
    for s in fixed['schools']:
        key = ror(s['ror'])
        require(key and key not in school, 'duplicate medical ROR')
        if key in orgs:
            school[key] = [s['id'], s['name'], s['total'], s['count']]
    print('ROR v2.17', digest(raw), len(orgs), 'statuses', dict(collections.Counter(r[3] for r in orgs.values())),
          'geographies', len(countries), 'fixed profiles', len(school), flush=True)
    meta = dict(source=REGISTRY, sha256=digest(raw), version='2.17', date='2026-12-14',
                countries=countries, schools=school)
    save('organizations.gz', dict(**meta, records=sorted(orgs.values(), key=lambda r: r[1].casefold())))
    return set(orgs)


def orcid(value):
    code = re.sub(r'^https?://orcid\.org/', '', value.strip()).upper()
    require(re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', code), 'ORCID syntax')
    s = 0
    for n in code.replace('-', '')[:-1]:
        s = (s + int(n))*2
    require(code[-1] == '0123456789X'[(12 - s % 11) % 11], 'ORCID check digit')
    return code


def controls(orgs):
    examples = []
    for number, blob, expected in [('64719', '7732dae836b3f6639fc85dede4d85a0e2c4b754a', 8),
                                   ('89736', '9612bbb970d54039d6e92f64a500e1695cc24f6a', 49)]:
        url = PUBLISHER + 'elife-' + number + '-v2.xml'
        raw = source(url, blob)
        meta = ET.fromstring(raw).find('./front/article-meta')
        doi = meta.findtext("./article-id[@pub-id-type='doi']").lower()
        require(doi == '10.7554/elife.' + number, 'eLife DOI')
        nodes = meta.findall('.//aff[@id]')
        aff = {a.attrib['id']: a for a in nodes}
        require(len(nodes) == len(aff), 'ambiguous publisher affiliation')
        matched = []
        for i, author in enumerate(meta.findall("./contrib-group/contrib[@contrib-type='author']"), 1):
            ids = author.findall("./contrib-id[@contrib-id-type='orcid'][@authenticated='true']")
            if not ids:
                continue
            require(len(ids) == 1, 'multiple authenticated IDs at one position')
            rid = orcid(ids[0].text)
            places = set()
            for ref in author.findall("./xref[@ref-type='aff']"):
                for aid in ref.attrib['rid'].split():
                    for el in aff[aid].findall(".//institution-id[@institution-id-type='ror']"):
                        k = ror(el.text)
                        require(k in orgs, 'publisher ROR not in directory')
                        places.add(k)
            matched.append([i, rid, sorted(places)])
        require(len(matched) == expected == len({row[1] for row in matched}), 'publisher assertion count')
        examples.append(dict(doi=doi, source=url, sha256=digest(raw), slots=matched))
    print('eLife controls', len({r[1] for e in examples for r in e['slots']}), 'distinct iDs',
          sum(len(r[2]) for e in examples for r in e['slots']), 'affiliation pairs', flush=True)
    save('publisher-checks.json', examples)


def snapshot(sha):
    require(re.fullmatch('[a-f0-9]{40}', sha), 'revision')
    raw = get('https://codeload.github.com/Svyable/FraudLib/tar.gz/' + sha)
    blocks = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        for m in archive:
            name = m.name.split('/')[-1]
            if name == 'coverage.json':
                manifest = archive.extractfile(m).read()
            if re.fullmatch(r'[0-9]+\.gz', name):
                key = int(name[:-3])
                require(key not in blocks, 'duplicate block')
                blocks[key] = gzip.decompress(archive.extractfile(m).read())
    data = json.loads(manifest)
    require(data['width'] == 100000 and data['roles'] == ROLES and data['format'] == 1, 'PubMed schema')
    require({str(k): digest(b) for k, b in blocks.items()} == data['blocks'], 'block manifest mismatch')
    require(all(len(b) == 200000 for b in blocks.values()), 'invalid block width')
    return dict(sha=sha, manifest=digest(manifest), latest=data['latest'], history=data['snapshots']), blocks


def compare(old, new):
    left, x = old
    right, y = new
    require(left['latest']['through'] < right['latest']['through'], 'non-forward snapshot')
    unit = int.from_bytes(b'\x01\x00' * 100000, 'little')
    results = [[0, 0, 0] for _ in ROLES]
    rows = []
    blank = bytes(200000)
    population = 0
    for k in sorted(x.keys() | y.keys()):
        b, a = x.get(k, blank), y.get(k, blank)
        before, after = int.from_bytes(b, 'little'), int.from_bytes(a, 'little')
        live = before | after
        population += ((live | (live >> 11)) & unit).bit_count()
        for j, counts in enumerate(results, 3):
            mask = unit << j
            counts[0] += (before & after & mask).bit_count()
            counts[1] += (after & ~before & mask).bit_count()
            counts[2] += (before & ~after & mask).bit_count()
        if b == a:
            continue
        pairs = [array.array('H', payload) for payload in (b,a)]
        if sys.byteorder != 'little':
            for part in pairs:
                part.byteswap()
        for i,(p,q) in enumerate(zip(*pairs)):
            if (p ^ q) & 2040:
                rows.append([k * 100000 + i, (p >> 3) & 255, (q >> 3) & 255, bool(p), bool(q)])
    totals = []
    for j, name in enumerate(ROLES):
        b, a = [s['latest']['roles'][name] for s in (left, right)]
        kept, gained, lost = results[j]
        require(kept + lost == b and kept + gained == a and kept + gained + lost <= population,
                'role counts disagree ' + name)
        require(sum(bool(z[2] & (1 << j)) and not (z[1] & (1 << j)) for z in rows) == gained and
                sum(bool(z[1] & (1 << j)) and not (z[2] & (1 << j)) for z in rows) == lost,
                'row-level changes disagree')
        totals.append([b, a, kept, gained, lost])
    print('PubMed verified', left['latest']['date'], right['latest']['date'], 'union', population,
          'changed PMIDs', len(rows), 'all roles', json.dumps(totals), flush=True)
    return dict(start=left['sha'], end=right['sha'], population=population, totals=totals, changes=rows)


def article_changes(step, orgs):
    # Only article-side acquisitions. Skip mixed article / notice records.
    targets = {str(p): (b, a) for p,b,a,was,now in step['changes']
               if now and (a & ~b & 21) and not ((a | b) & 170)}
    withheld = {str(p): 'Mixed article and notice or replacement roles' for p,b,a,was,now in step['changes']
                if now and (a & ~b & 21) and str(p) not in targets}
    receipts, rows, failed = [], [], 0
    candidates = collections.defaultdict(list)

    def fetch_page(url):
        nonlocal failed
        try:
            time.sleep(.55)
            raw = get(url, 40000000, 20, 1)
            page = json.loads(raw)
            if 'results' in page:
                require(len(page['results']) == page['meta']['count'], 'truncated page')
            else:
                require('uids' in page['result'], 'missing PubMed IDs')
            receipts.append([url, digest(raw)])
            return page
        except Exception as exc:
            failed += 1
            receipts.append([url, '', type(exc).__name__])
            return {}

    def query(field, values):
        url = 'https://api.openalex.org/works?' + urllib.parse.urlencode({
            'filter': field + ':' + '|'.join(values), 'per_page': 100, 'include_pulled': 'true',
            'select': 'id,doi,ids,authorships'}, safe=':/')
        for record in fetch_page(url).get('results', []):
            p = str((record.get('ids') or {}).get('pmid') or '').rstrip('/').split('/')[-1]
            doi = normalize_doi(record.get('doi'))
            if p not in targets or (p if field == 'pmid' else doi) not in values:
                continue
            if field == 'doi' and resolved.get(p) != doi:
                continue
            work = record['id'].rstrip('/').split('/')[-1]
            places = {ror(inst.get('ror')) for author in record.get('authorships', [])
                      for inst in author.get('institutions', [])} & orgs
            candidates[p].append((work, doi, sorted(places)))

    def batches(values, n):
        ordered = sorted(values)
        return [ordered[i:i+n] for i in range(0, len(ordered), n)]

    resolved = {}
    for group in batches(targets, 65):
        query('pmid', group)
    # Some OpenAlex releases lag the PubMed index. A DOI lookup still requires
    # the same PMID in the returned work and an unambiguous PubMed DOI.
    for group in batches(set(targets) - candidates.keys(), 75):
        url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(group)
        result = fetch_page(url).get('result', {})
        for p in group:
            item = result.get(p, {})
            ids = {normalize_doi(i['value']) for i in item.get('articleids', []) if i.get('idtype') == 'doi'}
            if item.get('uid') == p and len(ids) == 1:
                doi = ids.pop()
                if re.fullmatch(r'10\.[0-9]+/[^|,\s]{1,125}', doi):
                    resolved[p] = doi
    for group in batches(set(resolved.values()), 20):
        query('doi', group)
    for p in sorted(targets):
        values = candidates[p]
        if not values:
            withheld[p] = 'No exact PMID returned in available responses'
            continue
        if len(values) != 1:
            withheld[p] = 'Multiple works matched the same PMID'
            continue
        work, doi, places = values[0]
        if not places:
            withheld[p] = 'No direct affiliation ROR in this directory'
            continue
        if not re.fullmatch(r'W\d+', work) or (doi and not re.fullmatch(r'10\.[0-9]+/\S+', doi)):
            withheld[p] = 'Incomplete or invalid publication metadata'
            continue
        rows.append([int(p), doi, work, places, *targets[p]])
    print('Held article links', dict(collections.Counter(withheld.values())), flush=True)
    print('Article gains', len(targets), 'direct PMID links', len(rows), 'RORs',
          len({key for row in rows for key in row[3]}), 'failed requests', failed, flush=True)
    save('article-changes.gz', dict(start=step['start'], end=step['end'], eligible=len(targets), withheld=withheld,
         checked=dt.datetime.now(dt.timezone.utc).date().isoformat(), failed=failed,
         fields=['PMID','DOI if available','OpenAlex work','affiliation RORs','before mask','after mask'],
         receipts=receipts, rows=rows))


def ledger(orgs):
    first = snapshot(BEFORE)
    second = snapshot(AFTER)
    frames = [first[0], second[0]]
    steps = [compare(first, second)]
    proof = Path(__file__).with_name('Longitudinal.lean').read_text().split('theorem december :')[1]
    encoded = [list(map(int, v.split(','))) for v in re.findall(r'Valid ⟨([\d,]+)⟩', proof)]
    require(encoded == [r + [steps[0]['population']] for r in steps[0]['totals']], 'Lean witnesses differ')
    releases = [first[1], second[1]]
    warning = ''
    # One stable reference interval plus a moving comparison. Only public, committed blocks.
    if os.getenv('GITHUB_EVENT_NAME') in ('push', 'schedule', 'workflow_dispatch'):
        try:
            url = 'https://api.github.com/repos/Svyable/FraudLib/branches/pubmed-index-26'
            latest = json.loads(get(url, 1000000, 15, 1))['commit']['sha']
            if latest != AFTER:
                current = snapshot(latest)
                steps.append(compare(second, current))
                frames.append(current[0])
                releases.append(current[1])
        except Exception as exc:
            warning = 'Latest replay unavailable. Only the pinned comparison is shown.'
            print('::warning::' + warning, type(exc).__name__)
    save('editorial-changes.gz', dict(roles=ROLES, frames=frames, intervals=steps, warning=warning))
    # Preserve the last two verified block sets for the post-refresh notice join.
    # Runner scratch only. The refreshed catalog can contain entirely new PMIDs.
    if os.getenv('FRAUDLIB_ROLE_DIR'):
        root = Path(os.environ['FRAUDLIB_ROLE_DIR'])
        for label, blocks in zip(('before', 'after'), releases[-2:], strict=True):
            folder = root / label
            folder.mkdir(parents=True, exist_ok=False)
            for key, block in blocks.items():
                (folder / str(key)).write_bytes(block)
    article_changes(steps[0], orgs)
    return frames, releases


def normalize_doi(s):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/', '', (s or '').lower()).strip()


def matches(records, requested, orgs, events):
    candidates = collections.defaultdict(list)
    for record in records:
        doi = normalize_doi(record.get('doi'))
        if doi not in requested:
            continue
        work = record['id'].rstrip('/').split('/')[-1]
        require(re.fullmatch(r'W\d+', work), 'OpenAlex ID')
        places = {ror(inst.get('ror')) for author in record.get('authorships', [])
                  for inst in author.get('institutions', [])} & orgs
        raw = str((record.get('ids') or {}).get('pmid') or '')
        pmid = raw.rstrip('/').split('/')[-1]
        candidates[doi].append([doi, work, sorted(places), pmid])
    for doi, items in candidates.items():
        if len(items) != 1:
            continue
        _, work, places, pmid = items[0]
        ids = {e[5] for e in events[doi] if e[5]}
        if len(ids) > 1 or (ids and pmid and pmid not in ids) or not places:
            continue
        yield [doi, work, places, events[doi], pmid]


def mask(blocks, pmid):
    if not pmid or not pmid.isdigit():
        return 0
    k,i = divmod(int(pmid), 100000)
    return int.from_bytes(blocks.get(k, b'')[2*i:2*i+2], 'little')


def selection(catalog, excluded, blocks):
    events = collections.defaultdict(list)
    for rid, doi, pmid, nd, np, kind, date, _, _, reasons, journal, *_ in catalog['rows']:
        if rid in excluded or not doi or not nd or doi == nd or (pmid and pmid == np):
            continue
        if '|' in doi or ',' in doi:
            continue
        if kind in ('Retraction', 'Expression of concern'):
            bit = 3 if kind == 'Retraction' else 7
            if not (mask(blocks, pmid) & (1 << bit) and mask(blocks, np) & (2 << bit)):
                continue
        elif kind not in ('Correction', 'Reinstatement'):
            continue
        when = '' if any(re.search('date.*unknown', r, re.I) for r in reasons) else date
        events[doi].append([rid, kind, when, nd, journal, pmid, np])
    return events


def sample(orgs, audit):
    frames, releases = audit
    blocks = releases[1]
    db = json.loads(gzip.decompress((DOCS/'network.gz').read_bytes()))
    catalog = db['feeds']['rw']
    excluded = set(json.loads((ROOT/'observatory/economics/references.json').read_bytes())['excluded'])
    events = selection(catalog, excluded, blocks)
    pmids = sorted({v for group in events.values() for e in group for v in e[5:] if v})
    def role_bits(table, p):
        raw = mask(table, p)
        return ((raw >> 3) & 255) if raw else None
    series = {p: [role_bits(table, p) for table in releases] for p in pmids}
    save('indexed-roles.gz', dict(roles=ROLES, samples=series, frames=[
        dict(date=f['latest']['date'], sha=f['sha'], manifest=f['manifest']) for f in frames]))
    print('Eligible article and notice PMIDs', len(pmids), 'with any changed index state',
          sum(len(set(v)) > 1 for v in series.values()), flush=True)
    keys = sorted(events)
    signature = digest(json.dumps([catalog['revision'], keys, sorted(excluded), AFTER]).encode())
    print('Eligible', len(keys), 'DOIs', dict(collections.Counter(e[1] for a in events.values() for e in a)), flush=True)
    if os.getenv('GITHUB_ACTIONS'):
        try:
            saved = json.loads(gzip.decompress(get('https://svyable.github.io/FraudLib/world-links.gz',
                                                   15000000, 20, 0)))
            if (saved['schema'] == 2 and saved['target'] == signature and not saved['failed']
                    and saved['rows'] and all(row[0] in events and row[3] == events[row[0]]
                    and set(row[2]) <= orgs and re.fullmatch(r'W\d+', row[1]) for row in saved['rows'])):
                print('Reusing completed selection', len(saved['rows']), 'linked works', flush=True)
                save('world-links.gz', saved)
                return
        except Exception:
            pass
    links, receipts, failures = [], [], 0

    def batch(subset):
        url = 'https://api.openalex.org/works?' + urllib.parse.urlencode({
            'filter': 'doi:' + '|'.join(subset), 'per_page': 100, 'include_pulled': 'true',
            'select': 'id,doi,ids,authorships'}, safe=':/')
        if len(url) > 3650 and len(subset) > 1:
            i = len(subset)//2
            return batch(subset[:i]) + batch(subset[i:])
        try:
            time.sleep(.55)
            raw = get(url, 40000000, 28, 1)
            page = json.loads(raw)
            require(len(page['results']) == page['meta']['count'], 'truncated work page')
            hits = list(matches(page['results'], set(subset), orgs, events))
            return [([url, digest(raw), len(hits)], hits)]
        except Exception as exc:
            return [([url, '', type(exc).__name__], [])]

    groups = [keys[i:i+75] for i in range(0,len(keys),75)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0, len(groups), 12):
            for bundle in pool.map(batch, groups[start:start+12]):
                for info, hits in bundle:
                    if not info[1]:
                        failures += 1
                    receipts.append(info)
                    links.extend(hits)
            require(failures < 6, 'OpenAlex unavailable or budget exhausted')
    counts = collections.Counter(e[1] for row in links for e in row[3])
    places = {key for row in links for key in row[2]}
    print('OpenAlex public DOI selection', len(keys), 'linked', len(links),
          'RORs', len(places), 'failed batches', failures, 'linked events', dict(counts), flush=True)
    require(len(links) > 1000 and len({r[0] for r in links}) == len(links), 'coverage or uniqueness failure')
    save('world-links.gz', dict(schema=2, revision=catalog['revision'], target=signature, total=len(keys),
         checked=dt.datetime.now(dt.timezone.utc).date().isoformat(), failed=failures,
         receipts=receipts, rows=links))


if __name__ == '__main__':
    orgs = directory()
    controls(orgs)
    sample(orgs, ledger(orgs))
