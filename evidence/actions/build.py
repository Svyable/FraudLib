# SPDX-License-Identifier: 0BSD
"""Render the reviewed action list from the public bibliographic projection."""
from pathlib import Path
import json
from html import escape
from collections import Counter
import sys

docs = Path(__file__).resolve().parents[2] / 'docs'

def check(condition):
    if not condition:
        raise ValueError('Broken action, identity or reciprocal link')

def render(d):
    records = d['records']
    seen, events, counts = set(), set(), Counter()
    groups = []
    for g in d['groups']:
        f = g['federal']
        check(g['source'].startswith('https://www.govinfo.gov/content/pkg/FR-'))
        date = g['source'].split('FR-')[1][:10]
        rows = []
        for p in g['papers']:
            i = p['pmid']
            a = records[i]
            check(i.isdigit() and i not in seen and i in records[f]['CommentOn'] and f in a['CommentIn'])
            seen.add(i)
            links, kinds = [], set()
            for forward, reverse, label in [('RetractionIn','RetractionOf','Retraction'),('ErratumIn','ErratumFor','Correction')]:
                for j in a.get(forward, []):
                    check(j.isdigit() and i in records[j][reverse] and (i,j) not in events)
                    events.add((i,j))
                    kind = 'Editor’s note' if j in d['editorNotes'] else label
                    kinds.add(kind)
                    links.append(f'<a href="https://pubmed.ncbi.nlm.nih.gov/{j}/">{kind} ↗</a>')
            state = next((k for k in ['Retraction','Correction','Editor’s note'] if k in kinds),'Open')
            counts[state] += 1
            grant = 'Shared codes · '+', '.join(p['shared']) if p['shared'] else 'Partial code only · '+p['partial']
            rows.append(f"""<div class="paper" data-state="{state}">
<div><a href="https://doi.org/{escape(a['doi'])}">{escape(p['label'])} ↗</a>
<small>{escape(p['cite'])} · <a href="https://pubmed.ncbi.nlm.nih.gov/{i}/">PMID {i}</a></small>
<small>{escape(grant)}</small></div>
<div class="events">{' '.join(links) or '<span>Outcome open</span>'}</div></div>""")
        groups.append(f"""<article class="action"><h3><a href="{escape(g['source'])}">{date} · Federal notice ↗</a></h3>
<p>Action {g['action']} · Agreement to request {escape(g["request"].lower())}</p>
{''.join(rows)}</article>""")
    check(counts == Counter(Retraction=2,Correction=3,Open=4) and len(events)==6 and len(seen)==9)
    return '\n'.join(groups)

if __name__ == '__main__':
    path = docs / 'index.html'
    page = path.read_text()
    start, end = '<!-- ACTIONS -->', '<!-- END ACTIONS -->'
    before, rest = page.split(start)
    _, after = rest.split(end)
    data = json.loads((docs/'actions.json').read_text())
    result = before + start + '\n' + render(data) + '\n' + end + after
    if '--write' in sys.argv:
        path.write_text(result)
    elif page != result:
        raise SystemExit('Board drift. Review sources and rerender with --write.')
