'use strict'
// Six separate measures, the finding audit and the source inventory. Data: measures.json
const pct = x => {
  const t = (100 * x).toFixed(x > 0 && x < 0.1 || x > 0.99 && x < 1 ? 1 : 0)
  return (x < 1 && Number(t) === 100 ? 'over 99.9' : x > 0 && Number(t) === 0 ? 'under 0.1' : t) + '%'
}
const num = n => Number(n).toLocaleString('en-US')
const years = d => (d / 365.25).toFixed(1)
const plural = (n, a, b) => num(n) + ' ' + (n === 1 ? a : b || a + 's')
const VIEWS = {
  coverage: 'Coverage and depth', confirmed: 'Confirmed discrepancies', official: 'Official findings and actions',
  speed: 'Correction speed and openness', resolved: 'Resolutions', reviewers: 'Reviewers and reuse',
  findings: 'Every finding, audited', sources: 'Sources'
}
const GROUPS = { journal: 'Journals', country: 'Countries', field: 'Fields', institution: 'Institutions' }
const BY = { coverage: ['institution', 'country'], official: ['journal', 'field', 'country'], speed: ['journal', 'field', 'country'], resolved: ['field', 'journal', 'country'] }

function wilson(k, n) {
  if (!n) return null
  const z = 1.959963984540054, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d
  const w = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
  return [Math.max(0, c - w), Math.min(1, c + w)]
}
const share = (k, n, extra) => n ? Object.assign({ k, n, value: k / n, interval: wilson(k, n) }, extra) : null
const mix = p => { const t = p[0] + p[1] + p[2]; return t ? pct(p[0] / t) + ' before 2015, ' + pct(p[1] / t) + ' from 2015 to 2020, ' + pct(p[2] / t) + ' since 2021' : 'not dated' }
const strip = s => s.replace(/^\([^)]*\) /, '')

// One row per group: name, count, measured share and the facts behind it.
function rowsFor(m, view, by, assume) {
  if (view === 'coverage' && by === 'institution') return m.coverage.institutions.map(x => ({
    name: x.name, count: x.articles, share: share(x.located, x.flagged),
    facts: [['Articles', num(x.articles) + ', medicine, 2015 to 2020'], ['Marked retracted', num(x.flagged)], ['With a retraction notice found', x.located + ' of ' + x.flagged],
      ['Main field of the marked articles', x.field ? x.field[0] + ' (' + x.field[1] + ' of ' + x.flagged + ')' : 'none marked'], ['Country code', x.country]] }))
  if (view === 'coverage') return m.coverage.countries.map(x => ({
    name: x.name, count: x.articles, share: null,
    facts: [['Articles', num(x.articles) + ', medicine, 2015 to 2020'], ['By year', x.years.map(num).join(', ')], ['Marked retracted', num(x.flagged)], ['Largest field', x.field[0] + ' (' + num(x.field[1]) + ')']] }))
  if (view === 'official') return m.official.groups[by].map(x => ({
    name: strip(x.name), count: x.retraction + x.concern + x.correction + x.reinstatement, share: null, cells: [x.retraction, x.concern, x.correction, x.reinstatement, x.official],
    facts: [['Retractions', num(x.retraction)], ['Expressions of concern', num(x.concern)], ['Corrections', num(x.correction)], ['Reinstatements', num(x.reinstatement)],
      ['Notices that cite an official investigation or finding', num(x.official)], ['Papers published', mix(x.papers)]] }))
  if (view === 'speed') return m.speed.groups[by].map(x => {
    const s = assume === 'recent' ? share(x.alt.recent[0], x.alt.recent[1]) : assume === 'single' && x.alt.single ? share(x.alt.single[0], x.alt.single[1])
      : assume === 'batch' ? (x.alt.batchShare === null ? null : { value: x.alt.batchShare, n: x.alt.batches, interval: null }) : share(x.stated, x.read)
    const d = assume === 'batch' ? x.alt.batchDelay : x.delay
    const facts = [['Give a reason', num(x.stated) + ' of ' + num(x.read) + ' notices read'], ['Could not be opened', num(x.unread)],
      ['Half were retracted within', x.delay ? years(x.delay[0]) + ' to ' + years(x.delay[1]) + ' years, from ' + num(x.dated) + ' dated papers' : 'not dated'],
      ['Counting each same-day batch once', x.alt.batchShare === null ? 'not available' : pct(x.alt.batchShare) + ' across ' + plural(x.alt.batches, 'batch', 'batches')],
      ['Notices since 2021', x.alt.recent[1] ? num(x.alt.recent[0]) + ' of ' + num(x.alt.recent[1]) + ' give a reason' : 'none'], ['Papers published', mix(x.papers)]]
    if (x.alt.single) facts.push(['Papers from this country alone', x.alt.single[1] ? num(x.alt.single[0]) + ' of ' + num(x.alt.single[1]) + ' give a reason' : 'none'])
    if (x.places) facts.push(['Place among ' + m.speed.groups.journal.length + ' journals', 'anywhere from ' + x.places[0] + ' to ' + x.places[1]])
    if (x.field && by !== 'field') facts.push(['Most common field', strip(x.field[0]) + ' (' + num(x.field[1]) + ')'])
    return { name: strip(x.name), count: x.notices, share: s, delay: d, facts }
  })
  if (view === 'resolved') return m.resolved.groups[by].map(x => {
    const w = x.windows[assume] || x.windows['730']
    return { name: strip(x.name), count: x.concerns, share: share(w.resolved, w.followed),
      facts: Object.entries(x.windows).map(([h, y]) => ['Within ' + { 365: 'one year', 730: 'two years', 1095: 'three years' }[h], y.resolved + ' of ' + y.followed + ' papers followed that long, ' + y.retracted + ' of them retracted']) }
  })
  return []
}
function order(rows, sort) {
  const name = (a, b) => a.name.localeCompare(b.name, 'en')
  const v = x => x.share ? x.share.value : null
  return rows.slice().sort((a, b) => sort === 'name' ? name(a, b) : sort === 'count' ? b.count - a.count || name(a, b)
    : (v(a) === null) - (v(b) === null) || (sort === 'high' ? v(b) - v(a) : v(a) - v(b)) || name(a, b))
}
function csv(rows) {
  const q = s => { s = String(s ?? ''); if (/^[=+\-@]/.test(s)) s = "'" + s; return /[",\n]/.test(s) ? '"' + s.replaceAll('"', '""') + '"' : s }
  const keys = [...new Set(rows.flatMap(r => r.facts.map(f => f[0])))]
  return [['Name', 'Records', 'Share', 'Lower 95%', 'Upper 95%', ...keys].map(q).join(',')].concat(rows.map(r => {
    const f = Object.fromEntries(r.facts), s = r.share, i = s && s.interval
    return [r.name, r.count, s ? s.value.toFixed(4) : '', i ? i[0].toFixed(4) : '', i ? i[1].toFixed(4) : '', ...keys.map(k => f[k])].map(q).join(',')
  })).join('\n') + '\n'
}
if (typeof module !== 'undefined') module.exports = { VIEWS, BY, wilson, rowsFor, order, csv, pct }

if (typeof document !== 'undefined') {
  const $ = id => document.getElementById(id)
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag)
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k.startsWith('on')) e[k] = v
      else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? '' : v)
    }
    for (const c of kids.flat(3)) if (c !== null && c !== undefined && c !== false) e.append(c)
    return e
  }
  const link = (url, text) => /^https:\/\//.test(url) ? h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, text + ' ↗') : /^[\w./-]+$/.test(url) ? h('a', { href: url }, text) : text
  const p = (...x) => h('p', {}, ...x)
  const facts = list => h('dl', { class: 'mfacts' }, list.map(([k, v]) => h('div', {}, h('dt', {}, k), h('dd', {}, v))))
  const missing = (what, needs) => h('div', { class: 'mgap' }, h('b', {}, 'Not yet measurable: '), what + ' ', h('span', {}, needs))
  const tiles = list => h('div', { class: 'grid' }, list.map(([n, t]) => h('div', { class: 'tile' }, h('strong', { class: 'num mnum' }, n), t)))
  const state = { view: 'coverage', by: '', sort: 'count', assume: 'main', q: '', limit: 15, filter: '' }
  let D

  function plot(s) {
    if (!s) return h('span', { class: 'muted' }, 'none')
    const box = h('span', { class: 'mplot', 'aria-hidden': 'true' })
    if (s.interval) { const b = h('i', { class: 'mband' }); b.style.left = 100 * s.interval[0] + '%'; b.style.width = Math.max(0.5, 100 * (s.interval[1] - s.interval[0])) + '%'; box.append(b) }
    const d = h('i', { class: 'mdot' }); d.style.left = 100 * s.value + '%'; box.append(d)
    return box
  }
  function choose(label, value, options, set) {
    const s = h('select', { onchange: e => { set(e.target.value); state.limit = 15; draw(true) } }, options.map(([v, t]) => h('option', { value: v, selected: v === value }, t)))
    return h('label', { class: 'mpick' }, label, s)
  }
  function table(view, heads) {
    const by = state.by
    const all = order(rowsFor(D.measures, view, by, state.assume), state.sort)
    const holder = h('div', { id: 'm-rows' })
    const paint = () => {
      const q = state.q.trim().toLowerCase(), rows = all.filter(r => r.name.toLowerCase().includes(q))
      const body = h('tbody')
      for (const r of rows.slice(0, state.limit)) {
        const more = h('tr', { hidden: true, class: 'mmore' }, h('td', { colspan: heads.length }, facts(r.facts)))
        const open = h('button', { class: 'mname', 'aria-expanded': 'false', onclick: () => { more.hidden = !more.hidden; open.setAttribute('aria-expanded', String(!more.hidden)) } }, r.name)
        const cells = view === 'official' ? r.cells.map(n => h('td', { class: 'r' }, num(n)))
          : [h('td', { class: 'r' }, num(r.count)), view === 'coverage' && by === 'country' ? h('td', { class: 'r' }, r.facts[2][1])
            : h('td', { class: 'mcell' }, plot(r.share), r.share ? h('span', { class: 'mval' }, h('b', {}, pct(r.share.value)), r.share.interval ? ' (' + pct(r.share.interval[0]) + ' to ' + pct(r.share.interval[1]) + ')' : '') : null),
          view === 'speed' ? h('td', { class: 'r mwait' }, r.delay ? years(r.delay[0]) + ' to ' + years(r.delay[1]) : 'not dated') : null]
        body.append(h('tr', {}, h('th', { scope: 'row' }, open), cells), more)
      }
      holder.replaceChildren(
        p(h('span', { class: 'muted', role: 'status' }, 'Showing ' + num(Math.min(state.limit, rows.length)) + ' of ' + num(rows.length) + '. Open a name for its fields, years and missing data.')),
        h('div', { class: 'mscroll', tabindex: '0', role: 'region', 'aria-label': 'Results table' }, h('table', { class: 'mtable' }, h('thead', {}, h('tr', {}, heads.map((t, i) => h('th', { scope: 'col', class: i && !(i === 2 && view !== 'official') ? 'r' : null }, t)))), body)),
        h('div', { class: 'flex' }, rows.length > state.limit ? h('button', { onclick: () => { state.limit += 50; paint() } }, 'Show 50 more') : null,
          h('button', { onclick: () => {
            const a = h('a', { href: URL.createObjectURL(new Blob([csv(rows)], { type: 'text/csv' })), download: 'fraudlib-' + view + '-' + by + '.csv' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000)
          } }, 'Download these rows (CSV)')))
    }
    paint()
    const find = h('input', { type: 'search', 'aria-label': 'Find a name', placeholder: 'Find a name', value: state.q, oninput: e => { state.q = e.target.value; state.limit = 15; paint() } })
    const sorts = [['count', 'Most records'], ['name', 'Name']].concat(view === 'speed' || view === 'resolved' || view === 'coverage' && by === 'institution' ? [['high', 'Highest share'], ['low', 'Lowest share']] : [])
    const assume = view === 'speed' ? [['main', 'All notices'], ['batch', 'Same-day batches once'], ['recent', 'Notices since 2021']].concat(by === 'country' ? [['single', 'One-country papers only']] : [])
      : view === 'resolved' ? [['730', 'Two years'], ['365', 'One year'], ['1095', 'Three years']] : null
    return [h('div', { class: 'mfilters' }, choose('Show', by, BY[view].map(k => [k, GROUPS[k]]), v => { state.by = v; state.q = ''; state.sort = 'count'; if (state.assume === 'single') state.assume = 'main' }), find,
      choose('Order', state.sort, sorts, v => { state.sort = v }), assume ? choose(view === 'speed' ? 'Count' : 'Within', state.assume === 'main' && view === 'resolved' ? '730' : state.assume, assume, v => { state.assume = v }) : null), holder]
  }

  const draws = {
    coverage(m) {
      const c = m.coverage
      return [h('h2', {}, 'How much has been read?'), p('A listed paper has not been checked. The rows run from bare listings to a second, independent reading.'),
        h('div', { class: 'mscroll' }, h('table', { class: 'mtable' }, h('thead', {}, h('tr', {}, h('th', { scope: 'col' }, 'Step'), h('th', { scope: 'col', class: 'r' }, 'Records'), h('th', { scope: 'col' }, 'What it means'))),
          h('tbody', {}, c.depth.map(([a, n, t]) => h('tr', {}, h('th', { scope: 'row' }, a), h('td', { class: 'r' }, num(n)), h('td', {}, t)))))),
        h('h3', {}, 'Can the retraction be traced to a notice?'),
        p(pct(c.located / c.flagged) + ' of the ' + num(c.flagged) + ' medicine articles marked retracted lead to a retraction notice (95% interval ' + pct(c.interval[0]) + ' to ' + pct(c.interval[1]) + '). The rest may be index errors or missing notices.'),
        table('coverage', state.by === 'country' ? ['Country', 'Articles', 'Marked retracted'] : ['Institution', 'Articles', 'Marked articles with a notice found']),
        h('p', { class: 'note' }, num(c.unknownCountry) + ' articles have no country in the index. Papers with several authors count for each country and institution. These totals say nothing about conduct. ', h('a', { href: 'sensitivity.html' }, 'See how country gaps change with field and year')),
        missing('how deeply each institution’s papers were read.', 'It needs a random sample of papers and two independent readers.')]
    },
    confirmed(m) {
      const c = m.confirmed, b = c.byClass
      return [h('h2', {}, 'Who else has confirmed a discrepancy?'), p('Of ' + c.total + ' published questions about numbers or images, ' + c.strict + ' were confirmed by a journal or reported earlier by someone else.'),
        tiles([[b.notice || 0, 'Corrected by the journal'], [b.reported || 0, 'Reported earlier by someone else'], [b.authorfiles || 0, 'Shown by the authors’ own files'], [b.none || 0, 'Checked only by this project']]),
        p(c.explained + ' of the ' + c.total + ' turned out to have an ordinary explanation and stay published as explained. A confirmed discrepancy is still not evidence of misconduct.'),
        h('h3', {}, 'Most software flags fade when checked'),
        h('div', { class: 'mscroll' }, h('table', { class: 'mtable' }, h('thead', {}, h('tr', {}, ['Check', 'Tables', 'Flagged as printed', 'Still flagged with tolerance'].map((t, i) => h('th', { scope: 'col', class: i ? 'r' : null }, t)))),
          h('tbody', {}, c.shrink.map(([a, n, k, j, t]) => h('tr', {}, h('th', { scope: 'row' }, a, h('small', { class: 'mblock' }, t)), h('td', { class: 'r' }, num(n)), h('td', { class: 'r' }, k + ' (' + pct(k / n) + ')'), h('td', { class: 'r' }, j + ' (' + pct(j / n) + ')')))))),
        h('button', { onclick: () => go('findings') }, 'Read all ' + D.findings.findings.length + ' findings'),
        missing('a rate by journal, country or institution.', 'The papers here were chosen because they looked unusual. A rate needs a random sample and two independent readers.')]
    },
    official(m) {
      const o = m.official, names = { finding: 'Finding', noFinding: 'No finding', other: 'Another outcome, named in each row' }, low = s => s[0].toLowerCase() + s.slice(1)
      const legend = h('div', { class: 'mlegend' }, Object.entries(names).map(([k, t]) => h('span', {}, h('i', { class: 'k-' + k }), t)))
      const body = b => {
        const t = b.total, w = b.outcomes, bar = t ? h('div', { class: 'mstack', role: 'img', 'aria-label': Object.keys(names).map(k => w[k] + ' ' + t[k]).join(', ') }, Object.keys(names).map(k => { const s = h('span', { class: 'k-' + k, title: w[k] + ': ' + t[k] + ' of ' + t.closed }); s.style.flexGrow = t[k]; return s })) : null
        const cell = v => v === null || v === undefined ? 'not given' : num(v)
        return h('details', { class: 'mbody' }, h('summary', {}, h('b', {}, b.name), h('small', { class: 'mblock' }, b.rows[0].period + ' to ' + b.rows.at(-1).period + ' · ' + (t ? t.closed + ' closed: ' + Object.keys(names).map(k => t[k] + ' ' + low(w[k])).join(', ') : 'counts only, no share can be calculated')), bar),
          p(b.scope), p(h('b', {}, 'Read with care. '), b.caution),
          h('div', { class: 'mscroll' }, h('table', { class: 'mtable' }, h('thead', {}, h('tr', {}, ['Year', 'Opened', 'Closed', w.finding || 'Finding', w.noFinding || 'No finding', w.other || 'Another outcome', 'Source'].map((x, i) => h('th', { scope: 'col', class: i && i < 6 ? 'r' : null }, x)))),
            h('tbody', {}, b.rows.map(r => h('tr', {}, h('th', { scope: 'row' }, r.period, r.note ? h('small', { class: 'mblock' }, r.note) : null), [r.opened, r.closed, r.finding, r.noFinding, r.other].map(v => h('td', { class: 'r' }, cell(v))), h('td', {}, link(r.url, 'Report, ' + r.page))))))),
          h('small', {}, 'Terms: ' + b.terms.replace(/\.?$/, '.')))
      }
      return [h('h2', {}, 'What have authorities and journals decided?'), p('Seven public bodies publish yearly case counts. Their remits differ, so the rows should not be compared with each other.'), legend, o.bodies.map(body),
        h('details', { class: 'mbody' }, h('summary', {}, h('b', {}, plural(o.held.length, 'source') + ' left out, with the reason')), h('ul', {}, o.held.map(x => h('li', {}, h('b', {}, x.name + '. '), x.why, ' Needs: ' + x.needs)))),
        h('h3', {}, 'What journals did'), p(num(o.all.Retraction) + ' retractions, ' + num(o.all['Expression of concern']) + ' expressions of concern, ' + num(o.all.Correction) + ' corrections and ' + num(o.all.Reinstatement) + ' reinstatements are listed. ' + num(o.flagged) + ' notices cite an official investigation or finding.'),
        table('official', [GROUPS[state.by].replace(/ies$/, 'y').replace(/s$/, ''), 'Retractions', 'Concerns', 'Corrections', 'Reinstated', 'Cite an official case']),
        h('p', { class: 'note' }, 'A retraction can follow an honest error. Many notices give no reason, and corrections are listed far less completely than retractions. Large counts often come from one clean-up by one publisher.'),
        missing('the share of an institution’s or country’s cases that ended in a finding.', 'It needs every authority to publish cases received, cleared and upheld on the same definitions.')]
    },
    speed(m) {
      const a = m.speed.all
      return [h('h2', {}, 'How soon, and how openly, is a paper retracted?'), p(pct(a.stated / a.read) + ' of ' + num(a.read) + ' retraction notices give a reason. Half of the dated papers were retracted within ' + years(a.delay[0]) + ' to ' + years(a.delay[1]) + ' years.'),
        p('The data gives only the year each paper appeared, so every wait is a range. Groups need at least ' + D.thresholds.retractions + ' retractions.'),
        table('speed', [GROUPS[state.by].replace(/ies$/, 'y').replace(/s$/, ''), 'Retractions', 'Notices that give a reason', 'Middle wait, years']),
        h('p', { class: 'note' }, state.by === 'country' ? 'Journals write the notices, so these rows describe the journals that authors chose, not the authors or their countries.' : 'A short wait is not always better, because investigations take time. A reason can be stated and still be thin. Conference proceedings are listed as journals.'),
        missing('how long a journal took after it was told about a problem.', 'It needs the date of the first report, which notices rarely give.')]
    },
    resolved(m) {
      const r = m.resolved, w = r.all.windows['730']
      return [h('h2', {}, 'How often is a concern settled?'), p(pct(w.resolved / w.followed) + ' of papers with an expression of concern had a retraction, correction or reinstatement listed within two years (' + num(w.resolved) + ' of ' + num(w.followed) + ').'),
        tiles([[num(r.reinstated), 'Papers reinstated'], [num(r.lifted), 'Notices that lift a concern'], [r.cleared.length, 'FraudLib questions kept as explained'], [r.exonerations, 'Published clearance credited to a named review']]),
        table('resolved', [GROUPS[state.by].replace(/ies$/, 'y').replace(/s$/, ''), 'Papers with a concern', 'Settled in the time chosen']),
        h('h3', {}, 'Cases closed without a finding'), h('ul', {}, r.closedNoFinding.map(([n, w, k, t]) => h('li', {}, n + ': ' + k + ' of ' + t + ', recorded as “' + w + '”'))),
        h('p', { class: 'note' }, 'Most settled concerns ended in retraction. A concern that is still open is not a mark against anyone. A case closed without a finding does not name or clear a particular person.'),
        missing('how many people were cleared.', 'Authorities rarely publish cleared cases, and lifted concerns are listed for only ' + r.lifted + ' papers.')]
    },
    reviewers(m) {
      const r = m.reviewers, L = { reported: 'reported', reviewed: 'reviewed', community: 'community', reproduction: 'reproduced', preservation: 'preserved', discovery: 'discovered', correction: 'corrected', resolution: 'cleared' }
      return [h('h2', {}, 'Who did the checking?'), p(plural(r.items, 'credit') + ' across ' + r.works + ' works, each with a public source. Nobody outside the project has yet reviewed or reused a FraudLib finding.'),
        h('div', { class: 'mscroll' }, h('table', { class: 'mtable' }, h('thead', {}, h('tr', {}, h('th', { scope: 'col' }, 'Contributor'), h('th', { scope: 'col', class: 'r' }, 'Credits'), h('th', { scope: 'col' }, 'Roles'))),
          h('tbody', {}, r.people.map(x => h('tr', {}, h('th', { scope: 'row' }, x.name), h('td', { class: 'r' }, x.total), h('td', {}, Object.entries(x.roles).map(([k, n]) => n + ' ' + (L[k] || k)).join(', '))))))),
        h('h3', {}, 'What will count as an independent review'),
        h('ul', {}, ['The reviewer did not work on the finding.', 'The review is public, dated and tied to one version.', 'It says what was repeated and what was not.', 'Agreeing and disagreeing earn the same credit. So does showing that a question has an ordinary answer.'].map(t => h('li', {}, t))),
        h('p', { class: 'note' }, 'Listed by name, not by rank. The list was collected by hand, so a missing name says nothing about a person’s work. The rules follow those used in ', link('https://github.com/Svyable/LibLib', 'LibLib'), '.'),
        missing('reviewer hours and reuse.', 'Reviewers would need to record their time, and reuse needs a public citation or a merged change elsewhere.')]
    },
    findings() {
      const F = D.findings, list = F.findings.filter(x => !state.filter || x.decision === state.filter)
      const one = x => h('details', { class: 'mbody', id: x.id }, h('summary', {}, h('span', { class: 'pill' }, F.decisions[x.decision]), h('span', { class: 'mclaim' }, x.claim), h('small', { class: 'mblock' }, x.item + ' · ' + F.statuses[x.status])),
        facts([['Ordinary explanation', x.explanation], ['Read from', x.basis], ['Check', F.replays[x.replay]], ['Confirmed by', F.confirmations[x.confirmed] + (x.confirmedNote ? '. ' + x.confirmedNote : '')], ['Decision', x.why],
          x.overlap && ['Overlap', x.overlap], x.note && ['Later notices', x.note], ['Links', h('span', {}, link(x.page, 'FraudLib page'), x.doi ? [' · ', link('https://doi.org/' + x.doi, 'Paper')] : null, x.pmc ? [' · ', link('https://pmc.ncbi.nlm.nih.gov/articles/' + x.pmc + '/', 'Open text')] : null, x.url ? [' · ', link(x.url, 'Source')] : null, ' · ' + x.id + (x.case ? ' · ' + x.case : ''))]].filter(Boolean)))
      const holder = h('div'), paint = () => { const q = state.q.trim().toLowerCase(), hit = list.filter(x => JSON.stringify(x).toLowerCase().includes(q)); holder.replaceChildren(h('p', { class: 'muted', role: 'status' }, plural(hit.length, 'finding')), ...hit.map(one)) }
      paint()
      return [h('h2', {}, 'Every published finding, audited'), p('Each entry says where the fact comes from, how it might be innocent, whether the check still runs and what should happen to it. A discrepancy is not evidence of misconduct.'),
        h('div', { class: 'mfilters' }, choose('Decision', state.filter, [['', 'All ' + F.findings.length]].concat(Object.entries(F.decisions).map(([k, t]) => [k, t + ' (' + F.findings.filter(x => x.decision === k).length + ')'])), v => { state.filter = v }),
          h('input', { type: 'search', 'aria-label': 'Find a finding', placeholder: 'DOI, page or word', value: state.q, oninput: e => { state.q = e.target.value; paint() } })), holder]
    },
    sources() {
      const S = D.sources, list = S.sources.filter(x => !state.filter || x.status === state.filter)
      const holder = h('div'), paint = () => {
        const q = state.q.trim().toLowerCase(), hit = list.filter(x => JSON.stringify(x).toLowerCase().includes(q))
        holder.replaceChildren(h('p', { class: 'muted', role: 'status' }, plural(hit.length, 'source')), ...hit.map(x => h('details', { class: 'mbody' }, h('summary', {}, h('span', { class: 'pill' }, S.statuses[x.status]), h('b', { class: 'mclaim' }, x.name), h('small', { class: 'mblock' }, x.holds)),
          facts([['Kind', S.kinds[x.kind]], x.keys && ['Identifiers', x.keys], x.asOf && ['Read', x.asOf], x.terms && ['Terms', x.terms], x.gap && [x.status === 'next' ? 'Why add it' : 'Limits', x.gap], x.url && ['Link', link(x.url, 'Official source')]].filter(Boolean)))))
      }
      paint()
      return [h('h2', {}, 'Where the facts come from'), p('What FraudLib reads, what each source leaves out, and the sources that could not be used.'),
        h('div', { class: 'mfilters' }, choose('Use', state.filter, [['', 'All ' + S.sources.length]].concat(Object.entries(S.statuses).map(([k, t]) => [k, t + ' (' + S.sources.filter(x => x.status === k).length + ')'])), v => { state.filter = v }),
          h('input', { type: 'search', 'aria-label': 'Find a source', placeholder: 'Find a source', value: state.q, oninput: e => { state.q = e.target.value; paint() } })), holder]
    }
  }
  function draw(keep) {
    const focused = keep && document.activeElement && document.activeElement.closest('.mpick')
    const label = focused && focused.firstChild.data
    for (const b of document.querySelectorAll('[data-measure]')) b.setAttribute('aria-pressed', String(b.dataset.measure === state.view))
    $('m-view').replaceChildren(...draws[state.view](D.measures).flat(3).filter(Boolean))
    if (label) for (const l of document.querySelectorAll('.mpick')) if (l.firstChild.data === label) l.querySelector('select').focus()
    const u = new URL(location.href)
    u.searchParams.set('measure', state.view)
    for (const [k, v] of [['by', BY[state.view] && state.by !== BY[state.view][0] ? state.by : ''], ['show', state.filter]]) v ? u.searchParams.set(k, v) : u.searchParams.delete(k)
    history.replaceState(null, '', u)
  }
  function go(view, by, filter) {
    Object.assign(state, { view, by: (BY[view] || []).includes(by) ? by : (BY[view] || [''])[0], sort: 'count', assume: 'main', q: '', limit: 15, filter: filter || '' })
    draw()
  }
  fetch('measures.json').then(r => { if (!r.ok) throw Error(r.status); return r.json() }).then(d => {
    D = d
    $('m-tabs').append(...Object.entries(VIEWS).map(([k, t]) => h('button', { 'data-measure': k, onclick: () => go(k) }, t)))
    $('m-source').append('Notices as of ' + d.notices.asOf + ', ', link(d.notices.url, 'exact release'), '. Audit as of ' + d.asOf + '. ', h('a', { href: 'measures.json' }, 'Data'), ' · ', link('https://github.com/Svyable/FraudLib/tree/main/observatory/ledger', 'How to rebuild it'), ' · ', link('https://github.com/Svyable/FraudLib/issues/new', 'Report an error'))
    const q = new URLSearchParams(location.search), v = q.get('measure'), f = q.get('show')
    const allowed = v === 'findings' ? d.findings.decisions : v === 'sources' ? d.sources.statuses : {}
    go(Object.hasOwn(VIEWS, v || '') ? v : 'coverage', q.get('by'), Object.hasOwn(allowed, f || '') ? f : '')
  }).catch(() => { $('m-view').textContent = 'The measures could not be loaded. Reload the page, or open measures.json directly.' })
}
