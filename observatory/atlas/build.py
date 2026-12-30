#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Build the world map data, the source registry and the list of all pages.

python3 observatory/atlas/build.py              write docs/atlas.json, docs/sources.html and docs/pages.html
python3 observatory/atlas/build.py --check      recount every place, day and type a second way, and test the inputs
python3 observatory/atlas/build.py --raw FILE   recount from the original Retraction Watch CSV named in the snapshot

The three files are written while the site is published, after the daily refresh, so they
always describe the snapshot beside them. They are not kept in Git.
"""
from collections import Counter, defaultdict
from datetime import date, datetime
from hashlib import sha256
from html import escape, unescape
from pathlib import Path
import csv
import gzip
import io
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / 'docs'
SITE = 'https://svyable.github.io/FraudLib/'
REPO = 'https://github.com/Svyable/FraudLib'
KINDS = ['Retraction', 'Expression of concern', 'Correction', 'Reinstatement']
NOWHERE = {'Unknown', 'U'}  # the source's own marks for a country it could not record
ALIAS = {
    'Anguilla': 'AI', 'Brunei (Brunei Darussalam)': 'BN', 'Comoros': 'KM', 'Cook Islands': 'CK', "Cote d'Ivoire": 'CI',
    'Czech Republic': 'CZ', 'Democratic Republic of the Congo': 'CD', 'Dominican Republic': 'DO', 'East Timor': 'TL',
    'Eswatini (formerly Swaziland)': 'SZ', 'Gaza Strip': 'Gaza Strip', 'Macau': 'MO', 'Myanmar (formerly Burma)': 'MM',
    'North Macedonia (formerly Macedonia)': 'MK', 'Republic of the Congo (Congo-Brazzaville)': 'CG', 'Réunion Island': 'RE',
    'Saint Vincent & the Grenadines': 'VC',
}
STATUS = {
    'rolling-wired': ('In use, refreshed', 'Read here, with a scheduled refresh.'),
    'bounded-snapshot': ('In use, fixed copy', 'Read here once, within the limits stated.'),
    'active-pr': ('In review', 'An open pull request was adding it when the register was checked.'),
    'parallel-work': ('In progress', 'Separate work was under way when the register was checked.'),
    'permission-conditional': ('Needs permission', 'Parts of it can be read only with permission.'),
    'candidate': ('Not read yet', 'The official access terms were checked. The site does not read it as a data set.'),
}
KIND = {'publication': 'Research literature', 'editorial': 'Notices from journals', 'identity': 'Identifiers', 'trial': 'Trial registries',
        'official': 'Official findings', 'funding': 'Grants and payments', 'benchmark': 'Test sets', 'primary-evidence': 'Original documents'}


def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def release(name):
    return json.loads(gzip.decompress((DOCS / name).read_bytes()))


def codes():
    known = {r['name']: r['country'] for r in release('observatory-data.gz')['global']['countries']}
    return known | ALIAS


def places(row):
    """Each country label on a record once. A record with two countries counts in both."""
    return {'Not recorded' if c in NOWHERE else c for c in row[7]}


def series(rows):
    count, days = Counter(), Counter()
    for r in rows:
        for p in places(r) | {'World'}:
            count[p, r[5], r[6]] += 1
    return count


def peaks(rows, n=5):
    """The largest single days for each place, with the journal that supplied most of each."""
    seen = defaultdict(Counter)
    for r in rows:
        for p in places(r) | {'World'}:
            seen[p, r[6]][r[10]] += 1
    top = defaultdict(list)
    for (p, day), journals in seen.items():
        top[p].append((sum(journals.values()), day, journals))
    out = {}
    for p, items in top.items():
        items.sort(key=lambda x: (-x[0], x[1]))
        out[p] = []
        for total, day, journals in items[:n]:
            name, k = min(journals.items(), key=lambda x: (-x[1], x[0]))
            out[p].append([day, total, name, k, len(journals)])
    return out


def rates():
    with (DOCS / 'data/affiliation-rates-2010-2019.csv').open(encoding='utf-8', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['level'] in ('country', 'world')]
    return {r['country_code'] or 'World': [int(r['articles']), int(r['flagged']), *(float(r[k]) for k in ('per_10000', 'low_95', 'high_95'))]
            for r in rows}


def atlas():
    raw = (DOCS / 'network.gz').read_bytes()
    feed = json.loads(gzip.decompress(raw))['feeds']['rw']
    rows, code = feed['rows'], codes()
    count = series(rows)
    days = sorted({d for _, _, d in count})
    index = {d: i for i, d in enumerate(days)}
    packed = defaultdict(lambda: [[] for _ in KINDS])
    for (p, kind, day), n in sorted(count.items(), key=lambda x: x[0]):
        packed[p][KINDS.index(kind)].append((index[day], n))
    labels = sorted(packed, key=lambda p: (p != 'World', p == 'Not recorded', p))
    missing = [p for p in labels if p not in code and p not in ('World', 'Not recorded')]
    shapes = json.loads((DOCS / 'atlas-shapes.json').read_text(encoding='utf-8'))
    top = peaks(rows)

    def flat(pairs):
        out, last = [], 0
        for i, n in pairs:
            out += [i - last, n]
            last = i
        return out

    return {
        'format': 1,
        'snapshot': {k: feed[k] for k in ('source', 'revision', 'sha256', 'asOf', 'url', 'allRecords')}
        | {'records': len(rows), 'file': 'network.gz', 'fileSha256': sha256(raw).hexdigest(), 'countries': len([p for p in labels if p in code])},
        'kinds': KINDS,
        'days': days,
        'places': [[p, code.get(p, ''), [flat(x) for x in packed[p]], top[p]] for p in labels],
        'unmapped': missing + [p for p in labels if p in code and code[p] not in shapes['points']],
        'rates': rates(),
    }


def unpack(data):
    count = Counter()
    for name, _, kinds, _ in data['places']:
        for kind, flat in zip(data['kinds'], kinds):
            i = 0
            for gap, n in zip(flat[::2], flat[1::2]):
                i += gap
                count[name, kind, data['days'][i]] += n
    return count


def recount(records, data):
    """Count again from (type, day, labels) without the builder's own steps."""
    again, total = defaultdict(int), defaultdict(int)
    for kind, day, labels in records:
        again['World', kind, day] += 1
        total[kind] += 1
        for label in sorted(set('Not recorded' if x in ('U', 'Unknown') else x for x in labels)):
            again[label, kind, day] += 1
    assert again == dict(unpack(data)), 'the counts on the map do not match the records'
    assert sum(total.values()) == data['snapshot']['records'] == data['snapshot']['allRecords'], 'records missing'
    return dict(total)


def check(raw=None):
    data = atlas()
    if raw:
        body = Path(raw).read_bytes()
        assert sha256(body).hexdigest() == data['snapshot']['sha256'], 'this is not the snapshot on the map'
        source = csv.DictReader(io.StringIO(body.decode('utf-8-sig'), newline=''))
        records = [(r['RetractionNature'], datetime.strptime(r['RetractionDate'].split()[0], '%m/%d/%Y').date().isoformat(),
                    [c.strip() for c in r['Country'].split(';') if c.strip()]) for r in source]
    else:
        records = [(r[5], r[6], r[7]) for r in release('network.gz')['feeds']['rw']['rows']]
    total = recount(records, data)
    known = {s['id'] for s in register()['sources']}
    extra = load('sources.json')['sources']
    assert set(extra) <= known, ('no such source', set(extra) - known)
    for key, x in extra.items():
        for page in x['used']:
            page = page if isinstance(page, str) else page[0]
            path = DOCS / (page.partition('#')[0] or 'index.html')
            path = path / 'index.html' if path.is_dir() else path
            assert path.exists() or path.name in MADE, (key, page, 'missing page')
    listed = [p[0] for g in load('pages.json')['groups'] for p in g['pages']]
    assert len(listed) == len(set(listed)), 'a page is listed twice'
    cases = json.loads((ROOT / 'reference/cases.json').read_text(encoding='utf-8'))['states']
    text = unescape((DOCS / 'atlas.html').read_text(encoding='utf-8'))
    for name, meaning in cases.values():
        assert name in text and meaning in text, (name, 'the legend no longer matches reference/cases.json')
    print(f"PASS: {sum(total.values()):,} records, {data['snapshot']['countries']} countries and territories, {len(data['days']):,} days", total)
    if data['unmapped']:
        print('In the table but not on the map:', ', '.join(data['unmapped']))


def register():
    return json.loads((ROOT / 'observatory/source-coverage.json').read_text(encoding='utf-8'))


def day(iso):
    return f'{date.fromisoformat(iso):%-d %B %Y}'


def link(url, text):
    out = ' rel="noopener"' if url.startswith('https:') else ''
    return f'<a href="{escape(url)}"{out}>{escape(text, quote=False)}</a>'


NAV = [('atlas.html', 'Map'), ('guides.html', 'Guides'), ('methods.html', 'Methods'), ('claims.html', 'Claims'), ('sources.html', 'Sources'),
       ('corrections.html', 'Corrections'), ('cite.html', 'Cite'), ('pages.html', 'All pages')]
MADE = {'sources.html': 'Source registry', 'pages.html': 'All pages'}


def page(name, title, about, body):
    nav = ''.join(f'<a href="{k}"{" aria-current=page" if k == name else ""}>{v}</a>' for k, v in NAV)
    return f'''<!doctype html>
<!-- Written by observatory/atlas/build.py while the site is published. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · FraudLib</title>
<meta name="description" content="{escape(about)}"><link rel="canonical" href="{SITE}{name}">
<meta property="og:type" content="website"><meta property="og:site_name" content="FraudLib"><meta property="og:title" content="{title}"><meta property="og:description" content="{escape(about)}"><meta property="og:url" content="{SITE}{name}">
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="reference.css"><link rel="stylesheet" href="atlas.css"><link rel="icon" href="mark.svg" type="image/svg+xml"></head>
<body class="ref"><a class="skip" href="#main">Skip to content</a>
<header class="nav"><a class="brand" href="./"><img src="mark.svg" alt="">Fraud<span>Lib</span></a><nav aria-label="Reference">{nav}</nav></header>
<main id="main" tabindex="-1"><h1>{title}</h1><p class="lead">{escape(about, quote=False)}</p>
{body}
</main>
<footer><a class="liblib-link" href="https://svyable.github.io/LibLib/">Explore LibLib ↗</a> · <a href="corrections.html">Report an error or reply</a> · <a href="cite.html">Cite this site</a> · <a href="{REPO}">Source on GitHub</a><p>A flag is a question, not a verdict. Nothing here is a finding of misconduct, legal advice or medical advice.</p></footer>
<script src="reference.js"></script></body></html>
'''


FIND = '''<div class="find" id="find" hidden><label for="q">{label}</label><input id="q" type="search" autocomplete="off" spellcheck="false"><span id="found" role="status"></span></div>'''


def titles():
    return {p[0]: p[1] for g in load('pages.json')['groups'] for p in g['pages']}


def sources():
    reg, extra, name = register(), load('sources.json')['sources'], titles()
    snap = json.loads(gzip.decompress((DOCS / 'network.gz').read_bytes()))['feeds']['rw']
    groups = defaultdict(list)
    for s in reg['sources']:
        x = extra.get(s['id'], {'name': s['id'], 'says': '', 'used': []})
        new = x.get('update')
        state = STATUS.get(new['status'] if new else s['status'], (s['status'], reg['statusDefinitions'].get(s['status'], '')))
        rows = [('Status', f'<span class="state" data-state="{escape(new["status"] if new else s["status"])}">{escape(state[0])}</span> {escape(state[1])}')]
        if s['id'] == 'crossref-rw':
            rows += [('Snapshot shown here', f'{snap["allRecords"]:,} records as of {day(snap["asOf"][:10])}. {link(snap["url"], "Exact source file ↗")}')]
        if new:
            rows += [('Since the register', f'{escape(new["text"])} {link(new["url"], "How it is read ↗")} <span class="when">Checked {day(new["date"])}.</span>')]
        rows += [('What was read', escape(s['scope'])), ('What it can settle', escape(s['authority'])), ('Who it covers', escape(s['jurisdiction'])),
                 ('Matched by', escape(s['keys'])), ('How often it changes', escape(s['cadence'])), ('How it is reached', escape(s['access'])),
                 ('Terms and limits', escape(s['rights']))]
        used = [(u, name[u]) if isinstance(u, str) else tuple(u) for u in x['used']]
        if used:
            rows += [('Used on', ' · '.join(link(u or './', t) for u, t in used))]
        away = [link(u, u.split('/')[2].removeprefix('www.') + ' ↗') for u in s['official']] + [link(u, 'record of the check ↗') for u in s['evidence'][:1]]
        rows += [('Read more', ' · '.join(dict.fromkeys(away)))]
        if s['next']:
            rows += [('What would help', escape(s['next']))]
        head, rest = rows[:1], rows[1:]
        pairs = lambda items: '<dl>' + ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in items) + '</dl>'
        groups[KIND.get(s['kind'], s['kind'].capitalize())].append(
            (not state[0].startswith('In use'), x['name'], f'<article class="entry source" id="{escape(s["id"])}" data-keys="{escape(s["kind"])} {escape(state[0])}"><h4>{escape(x["name"])}</h4><p>{escape(x["says"])}</p>'
             f'{pairs(head)}<details><summary>Coverage, terms and links<span class="sr"> for {escape(x["name"])}</span></summary>{pairs(rest)}</details></article>'))
    tally = Counter(STATUS.get((extra.get(s['id'], {}).get('update') or s)['status'], ('Other',))[0] for s in reg['sources'])
    body = f'''<div class="note"><p>{len(reg["sources"])} sources were checked on {day(reg["asOf"])}: {", ".join(f"{n} {k.lower()}" for k, n in tally.most_common())}. Entries that changed later say so.</p></div>
<p>A source here can support only the kind of statement it was made for. A journal notice can say what the journal did. It cannot say who did what, or why. A registry entry is the sponsor's own report. Read “What it can settle” before you quote anything.</p>
{FIND.format(label="Find a source, country, identifier or status")}
<nav class="toc" aria-label="Kinds of source"><h2>Kinds of source</h2><ul>{"".join(f'<li><a href="#{re.sub("[^a-z]+", "-", g.lower())}">{g}</a> ({len(v)})</li>' for g, v in groups.items())}</ul></nav>
<h2 id="list">The sources</h2>'''
    for g, items in groups.items():
        body += f'\n<section class="group"><h3 id="{re.sub("[^a-z]+", "-", g.lower())}">{g}</h3>\n' + '\n'.join(h for *_, h in sorted(items)) + '</section>'
    body += f'''
<h2 id="gaps">What is missing</h2>
<p>Most countries publish no list of research integrity findings, so silence about a place is not evidence that nothing happened there. Coverage is strongest for English-language, biomedical and North American or European sources. Know a public record that should be here? {link(REPO + "/issues/new?title=New%20source%3A%20", "Suggest a source ↗")}</p>
<p>The register behind this page is {link(REPO + "/blob/main/observatory/source-coverage.json", "source-coverage.json ↗")}. Plain names and later changes are in {link(REPO + "/blob/main/observatory/atlas/sources.json", "sources.json ↗")}.</p>'''
    return page('sources.html', 'Source registry', 'Every public record this site reads or plans to read, what it can settle and where it stops.', body)


def directory():
    groups, name = load('pages.json')['groups'], titles()
    here = {}
    for path in sorted(DOCS.rglob('*.html')):
        rel = str(path.relative_to(DOCS))
        if not re.fullmatch(r'[\w./-]+\.html', rel) or 'fixtures' in rel:
            continue
        key = re.sub(r'(^|/)index\.html$', r'\1', rel)
        text = path.read_text(encoding='utf-8')
        found = re.search(r'<title>(.*?)</title>', text, re.S)
        about = re.search(r'<meta name="description" content="([^"]*)"', text)
        title = re.sub(r'\s*[·|]\s*FraudLib$|^FraudLib\s*[·|]\s*', '', unescape(found[1]).strip()) if found else key
        here[key] = [key, title, unescape(about[1]) if about else '']
    for key, title in MADE.items():
        here.setdefault(key, [key, title, ''])
    spare = [v for k, v in here.items() if k not in name]
    shown = [(g['title'], [p for p in g['pages'] if p[0] in here]) for g in groups] + ([('New pages', spare)] if spare else [])
    total = sum(len(p) for _, p in shown)
    body = FIND.format(label=f'Find one of {total} pages')
    for title, pages in shown:
        body += f'\n<section class="group"><h2 id="{re.sub("[^a-z]+", "-", title.lower())}">{escape(title)}</h2><ul class="cards-list">' + ''.join(
            f'<li class="entry"><a href="{escape(k or "./")}">{escape(t)}</a><span>{escape(a)}</span></li>' for k, t, a in pages) + '</ul></section>'
    return page('pages.html', 'All pages', 'Every page on this site, grouped by what you came to do.', body)


def main():
    if '--check' in sys.argv:
        return check()
    if '--raw' in sys.argv:
        return check(sys.argv[sys.argv.index('--raw') + 1])
    data = json.dumps(atlas(), ensure_ascii=False, separators=(',', ':'))
    for name, text in {'atlas.json': data, 'sources.html': sources(), 'pages.html': directory()}.items():
        (DOCS / name).write_text(text, encoding='utf-8')
        print(f'{name} {len(text.encode()):,} bytes, {len(gzip.compress(text.encode())):,} compressed')


if __name__ == '__main__':
    main()
