// SPDX-License-Identifier: 0BSD
'use strict'
const el = id => document.getElementById(id)
const fmt = n => n.toLocaleString('en-US')
const add = (parent, type, text, cls) => {
  const item = document.createElement(type)
  if (text !== undefined) item.textContent = text
  if (cls) item.className = cls
  parent.append(item)
  return item
}
function link(node, title, href) {
  const a = add(node, 'a', title)
  a.href = href
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
}
function csv(name, fields, rows) {
  function escape(value) {
    let v = String(value ?? '')
    if (/^\s*[=+@-]|^[\t\r\n]/.test(v)) v = "'" + v
    return '"' + v.replaceAll('"','""') + '"'
  }
  const lines = [fields, ...rows].map(row => row.map(escape).join(',') + '\r\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob(['\ufeff', ...lines], {type:'text/csv;charset=utf-8'}))
  a.download = 'fraudlib-' + name + '.csv'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 30000)
}
const tests = {
  records: () => true,
  different: r => r.identity === 'different',
  alternate: r => r.other.length > 0,
  gaps: r => r.bucket === 'partial',
  held: r => ['hold','missing'].includes(r.bucket),
  changed: r => r.before !== r.after,
  both: r => r.directions === 3,
  checked: r => r.source === 'efetch'
}
function role(value) {
  if (value === null) return 'Outside test'
  const label = (present, absent) => value & absent ? 'unavailable' : value & present ? 'yes' : 'no'
  return 'Expected labels · article ' + label(1,4) + ' · notice ' + label(2,8)
}
function evidence(r) {
  if (!r.source) return r.after === null ? 'Outside link test' : 'No directed link check yet'
  const label = ['Neither expected link seen','Expected article → notice seen','Expected notice → article seen','Both expected links seen'][r.directions]
  return label + ' · ' + (r.source === 'window' ? 'update window' : 'EFetch') + ' · ' + r.checked
}
function keys(r, which) {
  return r[which] || 'Unknown'
}
const storageKey = 'fraudlib-review-v1'
let marks = {}, persistent = true
try {
  const saved = JSON.parse(localStorage.getItem(storageKey) || '{}')
  if (saved && typeof saved === 'object' && !Array.isArray(saved)) marks = saved
} catch { persistent = false }
function mark(r) {
  const pair = marks[r.id]
  return pair && pair[0] === r.fingerprint && ['done','follow'].includes(pair[1]) ? pair[1] : 'todo'
}

function start(summary, records) {
  const {stats, frames:[before, after], actions, history, source} = summary
  const label = (field, key) => field === 'bucket' ? actions[key][0] : key
  const nextStep = r => r.identity === 'different' ?
    'Resolve the DOI difference before comparing labels. Read both publisher records separately.' : r.other.length ?
    'Compare versions and read the notice to reconcile ' + r.other.join(', ') + ' with the catalog label ' + r.kind + '.' :
    r.source === 'efetch' && r.directions !== 3 ?
    'Check both publisher records and look for a replacement or differently indexed notice.' : actions[r.bucket][1]
  const recordURL = id => location.origin + location.pathname + '?id=' + id
  el('asof').textContent = 'Built ' + summary.generated.slice(0,10) + ' UTC'
  for (const [value, title] of [[stats.records,'Notice records'],[stats.tested,'Records tested'],
      [stats.aligned,'Both roles present'],[stats.alternate,'Other reciprocal links']]) {
    const cell = add(el('stats'),'div')
    add(cell,'b',fmt(value))
    cell.append(title)
  }
  for (const warning of summary.warnings) add(el('alerts'),'p',warning)
  el('comparison').textContent = before.date + ' to ' + after.date + ' · ' + fmt(stats.changed) +
    ' records changed role or availability. ' + fmt(stats.gained) + ' gained both expected labels and ' +
    fmt(stats.lost) + ' lost a full match. The comparison uses the same catalog on both dates.'
  for (const h of history.slice().reverse()) {
    const tr = add(el('days'),'tr')
    for (const k of ['day','records','tested','aligned','linked']) add(tr,'td',fmt(h[k]))
  }
  const prov = el('provenance')
  prov.append(fmt(stats.doiChecks.different || 0) + ' rows have a DOI difference and ' + fmt(stats.doiChecks.missing || 0) + ' have incomplete DOI fields among the direct checks. Catalog dated ' + source.asOf.slice(0,10) + ' · ')
  link(prov, 'PubMed index through ' + after.date, 'https://github.com/Svyable/FraudLib/blob/' + after.sha + '/coverage.json')
  prov.append(' · ' + fmt(after.articles) + ' indexed articles. EFetch has returned both records for ' +
    fmt(summary.links.eligible - summary.links.pending) + ' of ' + fmt(summary.links.eligible) +
    ' unique eligible pairs by notice type. The December 2026 window supplies additional positive links only.')
  let by = 'bucket', rankPage = 0, ranks = [], selection, page = 0, found = []
  const pageSize = 5, rankSize = 6
  function rank() {
    const groups = new Map()
    const metric = el('metric').value
    for (const r of records) {
      const key = keys(r,by)
      if (!groups.has(key)) groups.set(key, {key, records:0, gaps:0, held:0, changed:0, different:0, alternate:0, both:0, checked:0})
      const group = groups.get(key)
      for (const [name, test] of Object.entries(tests)) if (test(r)) group[name]++
    }
    ranks = Array.from(groups.values()).filter(g => g[metric])
      .sort((a,b) => b[metric] - a[metric] || label(by,a.key).localeCompare(label(by,b.key),'en'))
    rankPage = 0
    paintRanks()
  }
  function paintRanks() {
    const metric = el('metric').value
    el('bars').replaceChildren()
    const start = rankPage * rankSize
    ranks.slice(start, start + rankSize).forEach((g,i) => {
      const b = add(el('bars'),'button',undefined,'rank' + (selection === g.key ? ' selected' : ''))
      const head = add(b,'span',undefined,'row')
      add(head,'span',String(start+i+1).padStart(2,'0'),'num')
      add(head,'span',label(by,g.key))
      add(head,'b',fmt(g[metric]))
      const bar = add(b,'progress')
      bar.setAttribute('aria-label','Relative to the largest count')
      bar.max = ranks[0][metric]
      bar.value = g[metric]
      add(b,'small', metric === 'records' ? fmt(g.gaps) + ' role gaps · ' + fmt(g.different) + ' DOI differences' :
        'of ' + fmt(g.records) + ' records in this group')
      b.onclick = () => {
        selection = g.key
        el('search').value = ''
        el('filter').value = metric === 'records' ? 'all' : metric
        paintRanks()
        filter()
        if (innerWidth <= 900) el('queue').scrollIntoView()
      }
    })
    if (!ranks.length) add(el('bars'),'p','No records for this measure.')
    el('rankLabel').textContent = ranks.length ? fmt(start+1) + '–' + fmt(Math.min(start+rankSize,ranks.length)) + ' of ' + fmt(ranks.length) : '0 groups'
    el('moreRank').disabled = start + rankSize >= ranks.length
    el('backRank').disabled = !rankPage
    el('exportRanks').disabled = !ranks.length
  }
  function renderItem(r) {
    const item = add(el('items'),'article')
    const line = add(item,'div',undefined,'row')
    add(line,'span', actions[r.bucket][0], 'tag' + (r.bucket === 'match' ? '' : ' soft'))
    add(line,'span', r.kind + ' · ' + (r.date || 'Date uncertain'),'meta')
    add(item,'h3',r.journal || 'Unlabelled journal')
    add(item,'p',(r.reason ? r.reason + '. ' : '') + nextStep(r))
    if (r.dois) {
      add(item,'p', {same:'Both DOIs match',missing:'Incomplete DOI coverage',different:'DOI difference'}[r.identity],
        r.identity === 'same' ? 'meta' : 'tag soft')
      if (r.identity === 'different') {
        for (const [i,ids] of r.dois.entries()) for (const id of ids) {
          if (id !== (i ? r.noticeDoi : r.doi)) {
            const field = add(item, 'p', i ? 'PubMed notice DOI · ' : 'PubMed article DOI · ', 'meta')
            link(field, id, 'https://doi.org/' + id.split('/').map(encodeURIComponent).join('/'))
          }
        }
      }
    }
    if (r.other.length) add(item, 'p', r.other.map(t => t + ' ↔ ' + summary.reverse[t]).join(' · '), 'tag')
    add(item,'div',role(r.after) + ' · ' + evidence(r),'meta')
    const row = add(item,'div',undefined,'tags')
    link(row, 'RW ' + r.id, '../network.html#notice-' + r.id)
    const cite = (title,pid,doi) => {
      if (/^[1-9]\d{0,7}$/.test(pid)) link(row, title + ' ' + pid, 'https://pubmed.ncbi.nlm.nih.gov/' + pid + '/')
      if (/^10\.\d{4,9}\/\S+$/i.test(doi)) link(row, title + ' DOI',
        'https://doi.org/' + doi.split('/').map(encodeURIComponent).join('/'))
    }
    cite('Article', r.article, r.doi)
    cite('Notice', r.notice, r.noticeDoi)
    if (r.id === 68222 && r.kind === 'Correction' && r.article === '38244228' && r.notice === '41235429' &&
        r.doi === '10.1093/mtomcs/mfae004' && r.noticeDoi === '10.1093/mtomcs/mfaf037' &&
        r.other.includes('RetractionIn')) {
      const note = add(item,'p','The publisher describes a retraction and replacement. Compare the ', 'meta')
      link(note, 'earlier notice', 'https://doi.org/10.1093/mtomcs/mfae021')
      note.append(' and ')
      link(note, 'replacement article', 'https://doi.org/10.1093/mtomcs/mfae048')
      note.append(' before citing the work.')
    }
    const detail = add(item,'details')
    add(detail,'summary','Identifiers and earlier roles')
    add(detail,'p','Publisher · ' + r.publisher)
    add(detail,'p','Article DOI · ' + (r.doi || 'Missing') + ' · PMID ' + (r.article || 'missing'))
    add(detail,'p','Notice DOI · ' + (r.noticeDoi || 'Missing') + ' · PMID ' + (r.notice || 'missing'))
    add(detail,'p',before.date + ' · ' + role(r.before))
    add(detail,'p',after.date + ' · ' + role(r.after))
    const foot = add(item,'div',undefined,'row tags')
    const box = add(foot,'select')
    box.setAttribute('aria-label','Local review of RW ' + r.id)
    for (const [k,v] of Object.entries({todo:'Unchecked here',follow:'Follow up here',done:'Reviewed here'})) box.add(new Option(v,k))
    box.value = mark(r)
    box.onchange = () => {
      if (box.value === 'todo') delete marks[r.id]
      else marks[r.id] = [r.fingerprint,box.value]
      try { localStorage.setItem(storageKey, JSON.stringify(marks)) } catch { persistent = false }
      if (['done','follow','todo'].includes(el('filter').value)) filter(false)
      else local()
    }
    link(foot,'Record link ↗',recordURL(r.id))
  }
  function local() {
    let reviewed = 0, follow = 0
    for (const r of records) {
      if (mark(r) === 'done') reviewed++
      if (mark(r) === 'follow') follow++
    }
    el('local').textContent = fmt(reviewed) + ' reviewed · ' + fmt(follow) + ' for follow-up. ' +
      (persistent ? 'Saved in this browser only.' : 'Storage unavailable. Marks last for this visit.') +
      ' Evidence changes reset these marks.'
  }
  function paint() {
    page = Math.max(0,Math.min(page,Math.ceil(found.length/pageSize)-1))
    const start = page * pageSize
    el('items').replaceChildren()
    for (const r of found.slice(start, start+pageSize)) renderItem(r)
    if (!found.length) add(el('items'),'p','No matching records. Clear filters to see all checks.')
    el('page').textContent = found.length ? fmt(page+1) + ' / ' + fmt(Math.ceil(found.length / pageSize)) : '0'
    el('prev').disabled = !page
    el('next').disabled = start+pageSize >= found.length
    el('export').disabled = !found.length
  }
  function filter(reset = true) {
    const query = el('search').value.toLowerCase().trim()
    const key = el('filter').value
    const test = tests[key] || (r => key === 'all' || mark(r) === key)
    found = records.filter(r => (!selection || keys(r,by) === selection) && test(r) &&
      (!query || (query.startsWith('rw ') ? 'rw '+r.id === query :
        [r.doi,r.article,r.noticeDoi,r.notice,r.journal,r.publisher,r.kind,r.id].join(' ').toLowerCase().includes(query))))
    if (reset) page = 0
    el('count').textContent = fmt(found.length) + ' records' + (selection ? ' · ' + label(by,selection) : '')
    local()
    paint()
  }
  function reset() {
    selection = null
    el('filter').value = 'all'
    el('search').value = ''
    paintRanks()
    filter()
  }
  const modes = document.querySelectorAll('[data-by]')
  for (const b of modes) b.onclick = () => {
    by = b.dataset.by
    modes.forEach(other => other.setAttribute('aria-pressed',String(b === other)))
    rank()
    reset()
  }
  el('metric').onchange = () => { rank(); reset() }
  el('moreRank').onclick = () => { rankPage++; paintRanks() }
  el('backRank').onclick = () => { rankPage--; paintRanks() }
  el('moreRank').setAttribute('aria-label','Next ranks')
  el('backRank').setAttribute('aria-label','Previous ranks')
  el('prev').onclick = () => { page--; paint(); el('queue').scrollIntoView() }
  el('next').onclick = () => { page++; paint(); el('queue').scrollIntoView() }
  el('reset').onclick = () => {
    reset()
    window.history.replaceState(null,'',location.pathname)
  }
  el('filter').onchange = () => filter()
  let timer
  el('search').oninput = () => { clearTimeout(timer); timer = setTimeout(filter,180) }
  el('exportRanks').onclick = () => {
    const cols = ['records','gaps','held','changed','different','both','alternate','checked']
    csv('ranks-' + by,['rank',by,'ranked_by',...cols,'catalog','pubmed'],
      ranks.map((g,i) => [i+1,label(by,g.key),el('metric').value,...cols.map(k=>g[k]),source.revision,after.sha]))
  }
  el('export').onclick = () => csv('queue',
    ['rw','journal','publisher','notice_type','notice_date','article_doi','article_pmid','notice_doi','notice_pmid',
     'task','reason','next_step','earlier_roles','current_roles','direction_check','doi_check','pubmed_article_doi','pubmed_notice_doi','other_relations','local_status','url','catalog','pubmed'],
    found.map(r => [r.id,r.journal,r.publisher,r.kind,r.date,r.doi,r.article,r.noticeDoi,r.notice,
      actions[r.bucket][0],r.reason,nextStep(r),role(r.before),role(r.after),evidence(r),r.identity,r.dois?.[0].join(' / '),r.dois?.[1].join(' / '),r.other.join(' / '),mark(r),recordURL(r.id),
      source.revision,after.sha]))
  const id = new URLSearchParams(location.search).get('id')
  if (/^[1-9]\d*$/.test(id)) el('search').value = 'RW ' + id
  rank()
  filter()
  el('loading').hidden = true
  el('board').hidden = false
  if (id) el('queue').scrollIntoView()
}

async function load() {
  const [meta, data] = await Promise.all(['summary.json','queue.gz'].map(url => fetch(url,{cache:'no-store'})))
  if (!meta.ok || !data.ok) throw Error('Files unavailable')
  const summary = await meta.json()
  const bytes = new Uint8Array(await data.arrayBuffer())
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))
  if (summary.schema !== 1 || Array.from(hash,b=>b.toString(16).padStart(2,'0')).join('') !== summary.sha256)
    throw Error('Mixed releases')
  const decoded = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
  const rows = await new Response(decoded).json()
  if (rows.length !== summary.stats.records) throw Error('Incomplete release')
  const records = rows.map(row => {
    const record = {}
    summary.fields.forEach((key,i) => { record[key] = row[i] })
    return record
  })
  start(summary, records)
}
load().catch(() => {
  el('loading').textContent = 'The queue could not be verified. Reload to retry or inspect the summary below.'
})
