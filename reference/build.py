#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Build and check the reference pages, register and data tables in docs/.

python3 reference/build.py             write the pages
python3 reference/build.py --check     fail if a page is stale or a claim no longer matches its source
python3 reference/build.py --manifest  write docs/data/manifest.json and docs/sitemap.xml for the files being published
"""
from datetime import date, datetime, timezone
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from math import sqrt
from pathlib import Path
import csv
import gzip
import io
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOCS = ROOT / 'docs'
SITE = 'https://svyable.github.io/FraudLib/'
REPO = 'https://github.com/Svyable/FraudLib'

PAGES = {
    'guides': ('Guides', 'Start from your work',
               'Short guides for researchers, regulators, students, professors, administrators, doctors, funders and founders. Each has one thing to try and one limit to remember.'),
    'methods': ('Methods', 'Methods and limitations',
                'What FraudLib proves, what it counts, how named papers are compared, and what none of it can show.'),
    'claims': ('Claims', 'Claims you can cite',
               'The main theorems and headline figures, with their assumptions, their limits and permanent IDs.'),
    'corrections': ('Corrections', 'Corrections and replies',
                    'How to report an error or reply as an author, the status of every paper examined, and a dated log of changes.'),
    'cite': ('Cite', 'Cite FraudLib and its data',
             'Citation text, permanent IDs, data sets with hashes, a data dictionary and licences.'),
}
# The same order as NAV in observatory/atlas/build.py.
NAV = [('atlas', 'Map'), ('guides', 'Guides'), ('methods', 'Methods'), ('claims', 'Claims'), ('sources', 'Sources'),
       ('corrections', 'Corrections'), ('cite', 'Cite'), ('pages', 'All pages')]
OTHER = ['', 'atlas.html', 'tables.html', 'observatory.html', 'record.html', 'network.html', 'contributors.html']


def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def release(name):
    return json.loads(gzip.decompress((DOCS / name).read_bytes()))


def record():
    text = (DOCS / 'record.html').read_text(encoding='utf-8')
    return json.JSONDecoder().raw_decode(text, text.index('const D=') + 8)[0]


def wilson(m, n, z=1.959963984540054):
    """95% Wilson interval for m of n, per 10,000. Mirrors docs/interval.js."""
    p, zz = m / n, z * z
    mid = (p + zz / (2 * n)) / (1 + zz / n)
    half = z / (1 + zz / n) * sqrt(p * (1 - p) / n + zz / (4 * n * n))
    return 1e4 * max(0, mid - half), 1e4 * min(1, mid + half)


def table(head, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(head)
    # A leading = + - @ would run as a formula in a spreadsheet.
    writer.writerows([["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v for v in r] for r in rows])
    return out.getvalue()


def rates(data):
    n, m = data['total']
    rows = [['world', 'World', '', n, m, '']]
    rows += [['country', r[0], r[4], r[2], r[3], r[4]] for r in data['world']]
    rows += [['field', r[0], '', r[2], r[3], r[4]] for r in data['field']]
    rows += [['institution', *r] for code in ('AU', 'CA', 'GB', 'US') for r in data[code]]
    for level, _, code, *_, key in rows:
        assert bool(re.fullmatch('[A-Z]{2}', code)) == (level in ('country', 'institution')) and bool(key) == (level != 'world')
    return table(['level', 'name', 'country_code', 'articles', 'flagged', 'per_10000', 'low_95', 'high_95', 'openalex_id'],
                 [[a, b, c, n, m, f'{1e4 * m / n:.4f}', *(f'{v:.4f}' for v in wilson(m, n)), i] for a, b, c, n, m, i in rows])


def journals(data):
    return table(['journal', 'retractions', 'corrections', 'concerns', 'reinstatements', 'image_duplication'], data['rw']['journals'])


def rich(text):
    return escape(text, quote=False)


def link(url, text):
    return f'<a href="{escape(url)}">{rich(text)}</a>'


def pairs(items):
    return '<dl>' + ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in items) + '</dl>'


def when(day):
    return f'{date.fromisoformat(day):%-d %B %Y}'


def issue(form, i, text):
    return link(f'{REPO}/issues/new?template={form}.yml&title={i}%3A%20', text)


def case(c, last):
    """One named paper: the observation, its innocent explanations and the way to answer."""
    pubmed = lambda i: link(f'https://pubmed.ncbi.nlm.nih.gov/{i}/', f'PMID {i}')
    paper = link('https://doi.org/' + c['doi'], c['doi']) if c.get('doi') else ', '.join(map(pubmed, c['papers'])) if c.get('papers') else ', '.join(link(f'https://pmc.ncbi.nlm.nih.gov/articles/{i}/', i) for i in c['pmcids']) if c.get('pmcids') else link(c['url'], c['url'])
    return entry(c['id'], f"{c['topic']}, {c['item']}", pairs([
        ('Paper or record', paper), ('What the check saw', rich(c['observed'])),
        ('Ordinary explanations', rich(c['explanations'])), ('What would settle it', rich(c['settles'])),
        ('Correction or notice', rich(c['notice'])),
        ('Status', f'<span class="state" data-state="{c["state"]}">{rich(load("cases.json")["states"][c["state"]][0])}</span> Last checked {when(c.get("checked", last))}.'),
        ('More', link(c['where'], 'See it on the site') + ' · ' + link(f"{REPO}/blob/main/{c['method']}", 'Method and receipt')
         + ' · ' + issue('right-of-reply', c['id'], 'Reply') + ' · ' + issue('correction', c['id'], 'Report an error')),
    ]), ' '.join(str(c[k]) for k in ('doi', 'pmc', 'pmid') if c.get(k)) + ''.join(' ' + i for i in c.get('pmcids', ())))


def entry(i, title, body, keys=''):
    keys = f' data-keys="{escape(keys)}"' if keys else ''
    return f'<article class="entry" id="{i}"{keys}><p class="id"><a href="#{i}" aria-label="Permanent link to {i}">{i}</a></p><h3>{rich(title)}</h3>{body}</article>'


def references(body):
    """Number the citations in order of appearance and return the body with its list."""
    known, used = {k: (t, u) for k, t, u in load('references.json')}, []

    def mark(match):
        key = match[1]
        if key not in used:
            used.append(key)
        n = used.index(key) + 1
        return f'<a href="#ref-{key}" aria-label="Reference {n}">[{n}]</a>'

    body = re.sub(r'\{\{cite:(\w+)\}\}', mark, body)
    listed = ''.join(f'<li id="ref-{k}">{rich(known[k][0])} {link(known[k][1], known[k][1])}</li>' for k in used)
    return body.replace('{{references}}', f'<ol class="references">{listed}</ol>' if listed else ''), used


def fragments(claims, cases, sets):
    rev = claims['revision']
    refs = {'brown2017': 'FL-T01', 'wainwright2008': 'FL-T03'}
    cite = {v: k for k, v in refs.items()}
    theorems = ''.join(entry(t['id'], t['name'], f"<p>{rich(t['says'])}</p>" + pairs([
        ('Assumes', rich(t['assumes'])), ('Meets it', rich(t['example'])), ('Breaks it', rich(t['falsifier'])),
        ('Limit', rich(t['limit'])),
        ('Credit', rich(t['credit']) + (f" {{{{cite:{cite[t['id']]}}}}}" if t['id'] in cite else '')),
        ('Lean source', link(f"{REPO}/blob/{t.get('revision', rev)}/{t['file']}", t['file'])
         + (f" at commit {t['revision'][:7]}" if 'revision' in t else '') + '<br>' + ', '.join(f'<code>{rich(d)}</code>' for d in t['declarations'])),
    ])) for t in claims['theorems'])
    figures = ''.join(entry(f['id'], f['value'], f"<p>{rich(f['says'])}</p>" + pairs([
        ('Source', rich(f['source'])), ('Limit', rich(f['limit'])), ('Shown on', link(f['where'], f['where'])),
    ])) for f in claims['figures'])
    named = {k: ''.join(case(c, cases['asOf']) for c in cases['cases'] if c['state'] == k) for k in cases['states']}
    count = {k: sum(c['state'] == k for c in cases['cases']) for k in cases['states']}
    official = ''.join(entry(r['id'], r['name'], pairs([
        ('Record', link(r['source'], r['sourceName'])), ('What it says', rich(r['says'])), ('What it does not settle', rich(r['limit'])),
        ('More', link(r['where'], 'See it on the site') + ' · ' + issue('right-of-reply', r['id'], 'Reply') + ' · ' + issue('correction', r['id'], 'Report an error')),
    ]) + f"<details><summary>Papers named, {len(r['papers'])}</summary><ul>" + ''.join(
        '<li>' + link(*(('https://doi.org/' + x['doi'], x['doi']) if x.get('doi') else (f"https://pubmed.ncbi.nlm.nih.gov/{x['pmid']}/", f"PMID {x['pmid']}")))
        + f", {rich(x['topic'])}</li>" for x in r['papers']) + '</ul></details>') for r in cases['records'])
    legend = '<dl class="legend">' + ''.join(
        f'<dt><span class="state" data-state="{k}">{rich(v[0])}</span></dt><dd>{rich(v[1])}</dd>' for k, v in cases['states'].items()) + '</dl>'
    data = ''
    for d in sets['datasets']:
        pin = d.get('sha256')
        data += entry(d['id'], d['name'], pairs([
            ('File', link(d['path'], d['path'])), ('Source', rich(d['source'])), ('Terms', link(d['terms'], d['termsName'])),
            ('Changes', rich(d['changes'])),
            *([('SHA-256 of the first citable version', f'<code>{pin}</code>')] if pin else []),
        ]) + '<details><summary>Data dictionary</summary><dl>' + ''.join(
            f'<dt><code>{rich(k)}</code></dt><dd>{rich(v)}</dd>' for k, v in d['columns']) + '</dl></details>')
    return {
        'revision': rev, 'short': rev[:7], 'site': SITE,
        'claims_toc': ''.join(f'<li><a href="#{x["id"]}">{x["id"]}</a> {rich(x.get("name") or x["value"])}</li>'
                              for x in claims['theorems'] + claims['figures']),
        'theorems': theorems, 'figures': figures, 'datasets': data,
        'open': named['open'], 'resolved': named['corrected'] + named['explained'], 'official': official, 'legend': legend,
        'n_cases': str(len(cases['cases'])), 'n_open': str(count['open']), 'n_corrected': str(count['corrected']),
        'n_explained': str(count['explained']), 'n_records': str(len(cases['records'])),
        'n_official': str(sum(len(r['papers']) for r in cases['records'])), 'last_record': cases['records'][-1]['id'],
        'checked': when(cases['asOf']),
        'last_theorem': claims['theorems'][-1]['id'], 'last_figure': claims['figures'][-1]['id'],
        'last_case': cases['cases'][-1]['id'], 'last_dataset': sets['datasets'][-1]['id'],
    }


def shell(name, body, sets):
    label, title, about = PAGES[name]
    url = f'{SITE}{name}.html'
    author = {'@type': 'Person', 'name': 'Sven Benson', 'url': 'https://github.com/Svyable'}
    data = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': title, 'description': about, 'url': url,
            'inLanguage': 'en', 'author': author, 'license': 'https://creativecommons.org/publicdomain/zero/1.0/',
            'isPartOf': {'@type': 'WebSite', 'name': 'FraudLib', 'url': SITE}}
    extra = ''
    if name == 'methods':
        data['@type'] = 'TechArticle'
        extra = ''.join(f'<meta name="{k}" content="{escape(v)}">' for k, v in [
            ('citation_title', 'FraudLib: ' + title.lower()), ('citation_author', 'Benson, Sven'),
            ('citation_publication_date', '2026/12/29'), ('citation_language', 'en'), ('citation_public_url', url)])
    if name == 'cite':
        data['hasPart'] = [{'@type': 'Dataset', '@id': f'{url}#{d["id"]}', 'identifier': d['id'], 'name': d['name'],
                            'description': f"{d['name']}. Source: {d['source']}. {d['changes']}.", 'url': f'{url}#{d["id"]}',
                            'license': d['terms'], 'creator': author, 'isAccessibleForFree': True,
                            'distribution': {'@type': 'DataDownload', 'contentUrl': SITE + d['path'],
                                             'encodingFormat': {'csv': 'text/csv', 'json': 'application/json', 'gz': 'application/gzip'}[d['path'].rsplit('.')[-1]]}}
                           for d in sets['datasets']]
    nav = ''.join(f'<a href="{k}.html"{" aria-current=page" if k == name else ""}>{v}</a>' for k, v in NAV)
    ld = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    return f'''<!doctype html>
<!-- Generated by reference/build.py. Edit reference/, then run it again. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · FraudLib</title>
<meta name="description" content="{escape(about)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="FraudLib"><meta property="og:title" content="{title}"><meta property="og:description" content="{escape(about)}"><meta property="og:url" content="{url}">{extra}
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="reference.css"><link rel="icon" href="mark.svg" type="image/svg+xml">
<script type="application/ld+json">{ld}</script></head>
<body class="ref"><a class="skip" href="#main">Skip to content</a>
<header class="nav"><a class="brand" href="./"><img src="mark.svg" alt="">Fraud<span>Lib</span></a><nav aria-label="Reference">{nav}</nav></header>
<main id="main" tabindex="-1"><h1>{title}</h1><p class="lead">{rich(about)}</p>
{body.strip()}
</main>
<footer><a class="liblib-link" href="https://svyable.github.io/LibLib/">Explore LibLib ↗</a> · <a href="corrections.html">Report an error or reply</a> · <a href="cite.html">Cite this site</a> · <a href="{REPO}">Source on GitHub</a><p>A flag is a question, not a verdict. Nothing here is a finding of misconduct, legal advice or medical advice.</p></footer>
<script src="reference.js"></script></body></html>
'''


def figure_block(cases):
    """The four figure comparisons as shown on the research record."""
    keep = ('id', 'doi', 'pmc', 'item', 'topic', 'observed', 'explanations', 'settles', 'notice')
    rows = [{k: c[k] for k in keep} for c in cases['cases'] if c['where'].startswith('record.html')]
    return '/* cases: generated from reference/cases.json */const cases=' + json.dumps(rows, ensure_ascii=False).replace('<', '\\u003c') + ';/* end cases */'


def outputs():
    claims, cases, sets, data = load('claims.json'), load('cases.json'), load('datasets.json'), record()
    out = {'data/affiliation-rates-2010-2019.csv': rates(data), 'data/journal-notices.csv': journals(data)}
    out['data/register.json'] = json.dumps({'asOf': cases['asOf'], 'site': SITE, **claims, 'states': cases['states'], 'cases': cases['cases'], 'records': cases['records'], **sets}, ensure_ascii=False, indent=1) + '\n'
    parts = fragments(claims, cases, sets)
    for name in PAGES:
        body = (HERE / 'pages' / f'{name}.html').read_text(encoding='utf-8')
        body = re.sub(r'\{\{(\w+)\}\}', lambda m: parts.get(m[1], m[0]), body)
        body, _ = references(body)
        assert '{{' not in body.replace('{{FraudLib}', ''), (name, re.search(r'\{\{.{0,30}', body)[0])
        out[f'{name}.html'] = shell(name, body, sets)
    old = (DOCS / 'record.html').read_text(encoding='utf-8')
    new, hits = re.subn(r'/\* cases: generated.*?/\* end cases \*/', lambda _: figure_block(cases), old, flags=re.S)
    assert hits == 1, 'record.html has no generated cases block'
    out['record.html'] = new
    return out


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.hrefs, self.headings = [], [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids.append(attrs['id'])
        if tag == 'a' and attrs.get('href'):
            self.hrefs.append(attrs['href'])
        if re.fullmatch('h[1-6]', tag):
            self.headings.append(int(tag[1]))


def check_claims():
    """Tie every claim to its source file and every figure to the released data."""
    claims, cases = load('claims.json'), load('cases.json')
    for t in claims['theorems']:
        text = (ROOT / t['file']).read_text(encoding='utf-8')
        for name in t['declarations']:
            assert re.search(r'\b(theorem|def|abbrev)\s+(\w+\.)*' + re.escape(name.split('.')[-1]) + r'\b', text), (t['id'], name)
    shown = {f['id']: f['value'] + ' ' + f['says'] for f in claims['figures']}

    def says(key, *values):
        for v in values:
            assert (f'{v:,}' if isinstance(v, int) else v) in shown[key], (key, v, 'no longer matches the data')

    d, obs = record(), release('observatory-data.gz')
    n, m = d['total']
    says('FL-N01', m, n, f'{1e4 * m / n:.2f}')
    w = obs['global']['world']
    works = obs['works']
    says('FL-N02', len(works), w['total'], f"{1e4 * len(works) / w['total']:.2f}")
    kinds = d['rw']['kinds']
    says('FL-N03', d['rw']['total'], *kinds.values())
    assert sum(kinds.values()) == d['rw']['total']
    count = lambda *s: sum(x[3] in s for x in works)
    says('FL-N07', count('Retraction'), len(works), count('Other notice', 'Reinstatement'), count('Unmatched DOI'), count('No DOI'))
    b = json.loads((DOCS / 'credits.json').read_text(encoding='utf-8'))['benchmark']['All']
    says('FL-N08', b['TP'], b['TP'] + b['FN'], b['FP'], b['FP'] + b['TN'])
    for c in cases['cases']:
        assert c['state'] in cases['states'] and any(c.get(k) for k in ('doi', 'papers', 'pmcids', 'url')), c['id']
        assert all(c[k].strip() for k in ('observed', 'explanations', 'settles', 'notice')), (c['id'], 'needs every part')
        assert (ROOT / c['method']).exists(), c['id']
    ids = [x['id'] for x in claims['theorems'] + claims['figures'] + cases['cases'] + cases['records'] + load('datasets.json')['datasets']]
    assert len(ids) == len(set(ids)), 'duplicate ID'


def check_links(out):
    pages = {k: Links(v) for k, v in out.items() if k.endswith('.html') and k != 'record.html'}
    for name in OTHER:
        path = DOCS / (name or 'index.html')
        pages[name or 'index.html'] = Links(path.read_text(encoding='utf-8'))
    dynamic = {'observatory.html': {'checks', 'variance', 'funding'}, 'record.html': {c['id'].lower() for c in load('cases.json')['cases']} | {'figures'}}
    for name, page in pages.items():
        if name[:-5] in PAGES:
            assert len(page.ids) == len(set(page.ids)), (name, 'duplicate id')
            assert page.headings[0] == 1 and page.headings.count(1) == 1, name
            assert all(b - a <= 1 for a, b in zip(page.headings, page.headings[1:])), (name, 'heading level skipped')
        for href in page.hrefs:
            if re.match(r'(https?|mailto|data):', href) or '${' in href or "'" in href:
                assert not href.startswith('http://'), (name, href)
                continue
            path, _, anchor = href.partition('#')
            target = 'index.html' if path in ('./', '.') else path or name
            if target.endswith('/'):
                target += 'index.html'
            if target in ('data/manifest.json', 'sitemap.xml', 'award-timing.html', 'atlas.json', 'sources.html', 'pages.html'):  # written during the site build
                continue
            assert target in out or (DOCS / target).exists(), (name, href, 'missing file')
            if anchor and target in pages:
                assert anchor in pages[target].ids or anchor in dynamic.get(target, ()), (name, href, 'missing anchor')


def manifest():
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    files = []
    for d in load('datasets.json')['datasets']:
        raw = (DOCS / d['path']).read_bytes()
        files.append({'id': d['id'], 'path': d['path'], 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})
    built = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    pages = sorted(re.sub(r'(^|/)index\.html$', r'\1', str(p.relative_to(DOCS))) for p in DOCS.rglob('*.html'))
    (DOCS / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + ''.join(f'<url><loc>{SITE}{p}</loc></url>\n' for p in pages) + '</urlset>\n', encoding='utf-8')
    (DOCS / 'data/manifest.json').write_text(json.dumps({'commit': commit, 'built': built, 'files': files}, indent=1) + '\n', encoding='utf-8')


def main():
    if '--manifest' in sys.argv:
        return manifest()
    out = outputs()
    check_claims()
    check_links(out)
    if '--check' in sys.argv:
        stale = [k for k, v in out.items() if not (DOCS / k).exists() or (DOCS / k).read_bytes() != v.encode('utf-8')]
        assert not stale, f'{stale} out of date. Run python3 reference/build.py'
        print(f'PASS: {len(out)} reference files match their sources')
        return
    for k, v in out.items():
        (DOCS / k).parent.mkdir(exist_ok=True)
        (DOCS / k).write_bytes(v.encode('utf-8'))
    print(f'Wrote {len(out)} files')


if __name__ == '__main__':
    main()
