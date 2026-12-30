# SPDX-License-Identifier: 0BSD
"""Rebuild the world directory, proof inputs and editorial change ledger."""
import array
import collections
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


def ledger():
    first = snapshot(BEFORE)
    second = snapshot(AFTER)
    frames = [first[0], second[0]]
    steps = [compare(first, second)]
    del first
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
        except Exception as exc:
            warning = 'Latest replay unavailable. Only the pinned comparison is shown.'
            print('::warning::' + warning, type(exc).__name__)
    save('editorial-changes.gz', dict(roles=ROLES, frames=frames, intervals=steps, warning=warning))


def normalize_doi(s):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/', '', (s or '').lower()).strip()


def matches(records, requested, orgs):
    candidates = collections.defaultdict(list)
    for record in records:
        doi = normalize_doi(record.get('doi'))
        if doi not in requested:
            continue
        work = record['id'].rstrip('/').split('/')[-1]
        require(re.fullmatch(r'W\d+', work), 'OpenAlex ID')
        # Only the institutions listed directly on authorships are eligible.
        places = {ror(inst.get('ror')) for author in record.get('authorships', [])
                  for inst in author.get('institutions', [])} & orgs
        candidates[doi].append([doi, work, sorted(places)])
    return [items[0] for items in candidates.values() if len(items) == 1 and items[0][2]]


def sample(orgs):
    db = json.loads(gzip.decompress((DOCS/'network.gz').read_bytes()))
    catalog = db['feeds']['rw']
    excluded = set(json.loads((ROOT/'observatory/economics/references.json').read_bytes())['excluded'])
    events = collections.defaultdict(list)
    for rid, doi, pmid, nd, np, kind, date, _, _, reasons, journal, *_ in catalog['rows']:
        if kind not in ('Correction', 'Reinstatement') or rid in excluded:
            continue
        if not doi or not nd or doi == nd or (pmid and pmid == np) or '|' in doi or ',' in doi:
            continue
        when = '' if any(re.search('date.*unknown', r, re.I) for r in reasons) else date
        events[doi].append([rid, kind, when, nd, journal, pmid, np])
    keys = sorted(events)
    signature = digest(json.dumps([catalog['revision'], keys, sorted(excluded)]).encode())
    links, receipts, failures = [], [], 0
    if os.getenv('GITHUB_ACTIONS'):
        try:
            saved = json.loads(gzip.decompress(get('https://svyable.github.io/FraudLib/repair-links.gz',
                                                   8000000, 12, 0)))
            if (saved['schema'] == 1 and saved['target'] == signature and not saved['failed']
                    and saved['rows'] and all(row[0] in events and row[3] == events[row[0]]
                    and set(row[2]) <= orgs and re.fullmatch(r'W\d+', row[1]) for row in saved['rows'])):
                print('Reusing complete pinned DOI selection', len(saved['rows']), 'linked works')
                save('repair-links.gz', saved)
                return
        except Exception:
            pass
    for start in range(0, len(keys), 40):
        subset = keys[start:start+40]
        url = 'https://api.openalex.org/works?' + urllib.parse.urlencode({
            'filter': 'doi:' + '|'.join(subset), 'per_page': 100, 'include_pulled': 'true',
            'select': 'id,doi,authorships'}, safe=':/')
        try:
            raw = get(url, 28000000, 22, 1)
            page = json.loads(raw)
            require(len(page['results']) == page['meta']['count'], 'truncated work page')
            hits = matches(page['results'], set(subset), orgs)
            links.extend([d,w,p,events[d]] for d,w,p in hits)
            receipts.append([url, digest(raw), len(hits)])
        except Exception as exc:
            failures += 1
            receipts.append([url, '', type(exc).__name__])
            print('::warning::OpenAlex batch', start, type(exc).__name__)
            if failures >= 3:
                break
        time.sleep(.35)
    print('OpenAlex public DOI selection', len(keys), 'linked', len(links),
          'RORs', len({key for row in links for key in row[2]}), 'failed batches', failures, flush=True)
    save('repair-links.gz', dict(schema=1, revision=catalog['revision'], target=signature, total=len(keys),
         checked=dt.datetime.now(dt.timezone.utc).date().isoformat(), failed=failures,
         receipts=receipts, rows=links))


if __name__ == '__main__':
    orgs = directory()
    controls(orgs)
    ledger()
    sample(orgs)
