// SPDX-License-Identifier: 0BSD
'use strict';
(() => {
const $ = id => document.getElementById(id);
const model = InstitutionReview;
const esc = x => String(x ?? '').replace(/[<>&"']/g, ch => ({'<':'&lt;', '>':'&gt;', '&':'&amp;', '"':'&quot;', "'":'&#39;'}[ch]));
const num = x => x.toLocaleString('en-US');
const link = (url, label) => /^https:\/\/[^\s]+$/.test(url)
  ? '<a target="_blank" rel="noopener noreferrer" href="' + esc(url) + '">' + esc(label) + ' ↗</a>' : esc(label);
const pub = (p, label = 'PMID ' + p) => link('https://pubmed.ncbi.nlm.nih.gov/' + encodeURIComponent(p) + '/', label);
const doi = (d, label = d) => link('https://doi.org/' + d.split('/').map(encodeURIComponent).join('/'), label);
const tokenLink = token => /^\d+$/.test(token) ? pub(token) : doi(token);
const href = key => '#' + key.split('/').map(encodeURIComponent).join('/');
const jump = (key, label) => '<a href="' + esc(href(key)) + '">' + esc(label) + '</a>';
const date = s => (s || '').slice(0, 10) || 'date unavailable';
const options = pairs => pairs.map(([value, name]) => '<option value="' + esc(value) + '">' + esc(name) + '</option>').join('');
const byRole = {
  'Institution': [
    'Verify the organization ID, campus and affiliation at the time of the work.',
    'Read the latest notice and any decision. Record its specific scope and the response.',
    'Check local corrections and refer unresolved questions through a confidential channel.',
    'https://ori.hhs.gov/content/case_summary', 'U.S. ORI case summaries'],
  'Professor or collaborator': [
    'Confirm the contributor’s role on the exact paper with the team.',
    'Check which results changed and whether your project relies on them.',
    'Agree on access to source data, independent checks, credit and correction duties.',
    'https://ori.hhs.gov/content/Chapter-8-Collaborative-Research-Roles-and-relationships', 'ORI collaboration guide'],
  'NIH or other funder': [
    'Confirm the recipient, project number, award period and article acknowledgement.',
    'Read the authority’s current action, named parties, applicable dates and amendments.',
    'Ask for a documented response and refer any unresolved eligibility question to an authorized reviewer.',
    'https://reporter.nih.gov/', 'NIH RePORTER'],
  'Journal editor': [
    'Distinguish the original article from an editorial, update or supplement.',
    'Review source data, the latest notice and any author response or reinstatement.',
    'Document which claims change and check that the publisher and indexes link all versions.',
    'https://publicationethics.org/sites/default/files/2025-09/retraction-guidelines-cope.pdf', 'COPE retraction guidelines'],
  'Student': [
    'Check whether the record relates to the specific program and dates you are considering.',
    'Ask current trainees about mentorship, supervision, authorship and access to data.',
    'Find an independent reporting route and ask how the program follows up on concerns.',
    'https://ori.hhs.gov/rcr-casebook-mentor-and-trainee-relationships', 'ORI mentoring casebook']
};
const modes = {
  institution: ['Institution name, OpenAlex ID, ROR or award organization ID', 'Search institutions and campuses',
    'Affiliations and award organizations stay separate. Check the source ID and campus. Results are alphabetical.'],
  grant: ['Award ID, project core or organization', 'Try U54HD087011 or 9934527',
    'Select a specific application or award. A project can span several years and organizations.'],
  journal: ['Journal label', 'Search catalog titles',
    'Labels come from Retraction Watch. Select the exact spelling. They can change over time or refer to more than one title.'],
  list: []
};
const kinds = ['All records', 'Editorial records', 'Correction', 'Reinstatement', 'Expression of concern',
  'Retraction', 'Federal references', 'Role conflicts', 'Notice identifier', 'No original record'];
let lib, mode, results, page, report, filtered, offset, diff, checks = {}, listReport;
const perPage = 10;
const metrics = pairs => pairs.map(([value, label]) => '<div><b>' + num(value) + '</b>' + esc(label) + '</div>').join('');
function selectMode(next) {
  $('start').hidden = false;
  $('profile').hidden = true;
  $('directory').hidden = next === 'list';
  $('batch').hidden = next !== 'list';
  for (const a of document.querySelectorAll('.modes a')) {
    if (a.hash === '#' + next) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  if (next === mode) return;
  mode = next;
  if (mode === 'list') return;
  const [title, hint, definition] = modes[mode];
  $('hint').textContent = title;
  $('definition').textContent = definition;
  $('query').placeholder = hint;
  $('query').value = '';
  $('facet').hidden = mode === 'journal';
  const choices = [['', 'All sources'], ...model.agencies.map(a => [a, a.toUpperCase() + ' awards'])];
  if (mode === 'institution') {
    const codes = new Set(lib.directory.filter(x => x.code).map(x => x.code));
    choices.push(...[...codes].map(c => [c, (lib.countries.get(c) || c) + ' · affiliations']).sort((a,b) => a[1].localeCompare(b[1])));
  }
  $('source').innerHTML = options(choices);
  search();
}
function search() {
  results = lib.search($('query').value, mode, $('source').value);
  page = 0;
  directory();
}
function paginate(node, start, total, move) {
  node.innerHTML = '';
  if (total <= perPage) return;
  for (const [label, step, disabled] of [['Previous', -1, start === 0], ['Next', 1, start + perPage >= total]]) {
    const b = document.createElement('button');
    b.textContent = label;
    b.disabled = disabled;
    b.onclick = () => move(start + step * perPage);
    node.append(b);
  }
}
const range = (start, total) => total ? num(start + 1) + '–' + num(Math.min(total, start + perPage)) + ' of ' + num(total) : '0';
function directory() {
  $('count').textContent = range(page, results.length) + ' records';
  $('results').innerHTML = results.slice(page, page + perPage).map(x =>
    '<a class="pick" href="' + esc(href(x.key)) + '"><div><strong>' + esc(x.name) + '</strong><small>' +
    esc(x.detail) + '</small></div><span class="badge">' + esc(x.label) + '</span><span class="arrow" aria-hidden="true">→</span></a>').join('') ||
    '<p class="empty">No match in these sources. Try another spelling, campus or identifier, or <a href="#list">check a publication list</a>. Coverage is incomplete.</p>';
  paginate($('browse'), page, results.length, i => {
    page = i; directory(); $('count').scrollIntoView({block:'center'});
  });
}
function sourceStamp(s) {
  const feed = lib.sources.receipts[s];
  return s.toUpperCase() + ' · ' + date(feed.checked) + (feed.retained ? ' · previous data retained' : '');
}
function awardLink(a) {
  return '<p>' + jump(a.key, a.agency.toUpperCase() + ' ' + a.id) + ' · ' + esc(a.start) +
    ' · ' + esc(a.org) + ' · ' + link(a.url, 'Source') +
    (a.basis ? '<br>' + esc(a.basis.join(' / ')) : ' · ' + num(a.identifiers) + ' identifiers') + '</p>';
}
function identity() {
  const {subject:s, summary:t, scope, limits, sources} = report;
  const fixed = s.id && s.ror ? link('https://openalex.org/' + s.id, s.id) + ' · ' + link(s.ror, s.ror) + ' · ' + esc(s.country) : '';
  let info = fixed;
  if (s.agency) {
    info = esc(s.agency.toUpperCase()) + ' · ' + esc(s.orgId || 'Source label only') +
      (s.recipient ? ' · ' + jump(s.recipient, s.org) + ' · ' + link(s.url, 'Original award') +
      '<br>' + esc([s.core, s.start, s.unit].filter(Boolean).join(' · ')) : '') +
      '<br>' + (s.agency === 'nih' ? 'Fixed register · ' + sources.fixed : sourceStamp(s.agency));
  }
  if (s.ror) info += ' · <a href="institutions.html#oa-' + encodeURIComponent(s.id) + '">Fixed profile</a>';
  if (s.agency === 'nih') info += ' · <a href="institutions.html#nih-' + encodeURIComponent(s.orgId) + '">Direct NIH pointers</a>';
  if (s.ror) info += ' · <a href="world.html#org/' + encodeURIComponent(s.ror.split('/').pop()) + '">Worldwide record</a>';
  const stats = [];
  if (s.total) stats.push([s.total, 'Articles in sample']);
  if (s.inventory) stats.push([s.inventory.length, s.agency === 'nih' ? 'Application IDs' : 'Award IDs']);
  stats.push([t.rows, s.total ? 'OpenAlex flags' : s.key.startsWith('journal/') ? 'Record groups' : 'Identifiers'],
    [t.catalogRecords, 'Editorial records'], [t.federalDocuments, 'Federal documents']);
  if (t.heldRecords) stats.push([t.heldRecords,'Role conflicts held']);
  $('identity').innerHTML = '<div class="eyebrow">' + esc(s.label) +
    '</div><h1>' + esc(s.name) + '</h1><div class="sub">' + info + '</div>' +
    '<div class="metrics">' + metrics(stats) + '</div><p>' + esc(scope) + '</p>' +
    '<p class="rule">' + esc(limits) + '</p><div class="sub">Fixed sources · ' + esc(sources.fixed) +
    ' &nbsp; / &nbsp; Retraction Watch · ' + esc(date(sources.asOf)) + (sources.receipts.rw.retained ? ' · previous catalog retained' : '') +
    ' &nbsp; / &nbsp; <a href="#methods" id="dates">Source details</a> · <a href="#role" id="steps">Review checklist</a></div>' +
    (s.inventory && !s.recipient ? '<details><summary>Inspect all award records, including those without publication links</summary>' +
    s.inventory.map(awardLink).join('') + '</details>' : '');
  $('dates').onclick = ev => {ev.preventDefault(); $('methods').open = true; $('methods').scrollIntoView()};
  $('steps').onclick = ev => {ev.preventDefault(); $('role').focus(); $('role').scrollIntoView({block:'center'})};
}
function eventCard(e) {
  if (e.type === 'Role conflict') return '<p class="caution">RW ' + esc(e.id) + ' · Article and notice roles conflict. Withheld from editorial counts. Check both documents independently.</p>';
  const original = [e.doi && doi(e.doi, 'Original DOI'), e.pmid && pub(e.pmid)].filter(Boolean);
  const next = [e.noticeDOI && e.noticeDOI !== e.doi && doi(e.noticeDOI, 'Notice DOI'),
    e.noticePMID && e.noticePMID !== e.pmid && pub(e.noticePMID, 'Notice PMID ' + e.noticePMID)].filter(Boolean);
  const shared = (e.doi && e.noticeDOI === e.doi) || (e.pmid && e.noticePMID === e.pmid);
  const style = ['Correction', 'Reinstatement'].includes(e.type) ? ' repair' : '';
  return '<div class="event"><span class="pill' + style + '">' + esc(e.type) + '</span> ' +
    esc(e.date || 'Date uncertain') + ' · ' + linkLocal(e.id) + '<div class="sub">' +
    (e.journal ? jump('journal/' + e.journal, e.journal) : 'Journal unavailable') +
    (e.year ? ' · Published ' + esc(e.year) : '') + '</div>' +
    (e.replace ? '<p>Catalog also records “Retract and Replace”. Check the replacement.</p>' : '') +
    '<div class="links">' + original.concat(next).join(' ') + '</div>' +
    (shared ? '<small>Article and notice share an identifier. </small>' : '') +
    (!next.length ? '<small>No separate notice identifier here. Verify the publisher history.</small>' : '') +
    (e.doi === '10.1017/cem.2017.354' ? '<p>The journal later withdrew its retraction. ' + doi('10.1017/cem.2018.48', 'Withdrawal') + '</p>' : '') +
    (e.doi === '10.1016/j.ejogrb.2015.07.009' ? '<p>The withdrawal concerns a corrigendum. Check the original separately.</p>' : '') +
    '</div>';
}
function linkLocal(id) {
  return '<a target="_blank" rel="noreferrer" href="network.html#notice-' + encodeURIComponent(id) + '">RW ' + esc(id) + ' ↗</a>';
}
function references(a) {
  const docs = a.sources.map(s => link(s.url, 'Federal Register · ' + s.id) +
    (s.amendment ? ' · ' + pub(s.amendment, 'Linked amendment') : ''));
  const ori = a.ori ? '<p><b>ORI · ' + esc(a.ori.context) + '</b></p>' +
    (a.ori.spelling ? '<p>Source spelling · ' + esc(a.ori.spelling) + '</p>' : '') +
    '<div class="links">' + a.ori.sources.map((url,i) => link(url, 'ORI source ' + (i+1))).join(' ') +
    (a.ori.officeKey ? '<a href="institutions.html#ori-' + encodeURIComponent(a.ori.officeKey) + '">Follow-up checklist</a>' : '') + '</div>' : '';
  return '<div class="ref"><b>Federal reference</b> · ' + pub(a.pmid) +
    '<p>This article is referenced in the index. Verify the cited passage, parties, dates and amendments. A citation can be background.</p><div class="links">' +
    docs.concat(a.corrections.map(p => pub(p, 'ErratumIn ' + p)), a.retractions.map(p => pub(p, 'RetractionIn ' + p))).join(' ') + '</div>' + ori + '</div>';
}
function card(x) {
  const changed = diff?.changes.get(x.key);
  const head = x.token ? tokenLink(x.token) : x.work ? 'No DOI in sample' : 'No original identifier · ' + esc(x.key);
  const place = x.work ? link('https://openalex.org/' + x.work, x.work) + ' · ' + esc(x.field) : '';
  const extras = x.affiliations.filter(s => s.key !== report.subject.key);
  const no = !x.token ? 'The original identifier is missing. Check the source record directly.' :
    'No original-article entry found in this catalog. Check the publisher and other indexes.';
  return '<article class="card">' + (changed ? '<span class="badge">' + changed + '</span>' : '') +
    '<h3>' + head + '</h3><div class="sub">' + place + '</div>' +
    (x.events.map(eventCard).join('') || '<p class="muted">' + no + '</p>') +
    x.references.map(references).join('') +
    (x.noticeOnly.length ? '<p class="caution">This identifier appears in a notice field for ' +
      x.noticeOnly.map(e => linkLocal(e.id)).join(', ') + '. Those links are excluded from original-article counts.</p>' : '') +
    (x.awards.length ? '<div class="related"><b>Award pointers</b>' + x.awards.map(awardLink).join('') + '</div>' : '') +
    (extras.length ? '<details><summary>Other indexed affiliations · ' + num(extras.length) + '</summary>' +
      extras.map(s => '<p>' + jump(s.key, s.name + ' · ' + s.id) + '</p>').join('') + '</details>' : '') + '</article>';
}
function matches(x, filter) {
  switch (filter) {
    case 'All records': return true;
    case 'Editorial records': return x.events.some(e => e.type !== 'Role conflict');
    case 'No original record': return !x.events.length;
    case 'Role conflicts': return x.events.some(e => e.type === 'Role conflict');
    case 'Notice identifier': return !!x.noticeOnly.length;
    case 'Federal references': return !!x.references.length;
    case 'Added or changed': return diff?.changes.has(x.key);
    default: return x.events.some(e => e.type === filter);
  }
}
function resetFilters(preferred = 'All records') {
  const types = diff ? ['Added or changed', ...kinds] : kinds;
  const choices = types.map(t => [t, t + ' (' + num(report.items.filter(x => matches(x, t)).length) + ')']);
  $('kind').innerHTML = options(choices);
  $('kind').value = preferred;
  $('within').value = '';
  filter();
}
function filter() {
  const query = $('within').value.trim().toLowerCase();
  filtered = report.items.filter(x => matches(x, $('kind').value) &&
    (!query || [x.token, x.key, x.field, ...x.events.flatMap(e => [e.id, e.journal, e.date, e.year, e.pmid, e.doi, e.noticeDOI, e.noticePMID]),
      ...x.references.flatMap(a => [a.pmid, ...a.sources.map(s => s.id)]),
      ...x.awards.flatMap(a => [a.id, a.core, a.org, a.journal, a.year])].join(' ').toLowerCase().includes(query)));
  offset = 0;
  render();
}
function render() {
  $('shown').textContent = range(offset, filtered.length) + ' rows';
  $('cards').innerHTML = filtered.slice(offset, offset + perPage).map(card).join('') ||
    '<div class="empty">' + (!report.items.length ? 'No records in this sample for the selection. Coverage is limited. <a href="#list">Check your own identifiers</a>.' :
      'No records meet these filters. Try All records or clear the search.') + '</div>';
  paginate($('paging'), offset, filtered.length, i => {
    offset = i; render(); $('shown').scrollIntoView({block:'center'});
  });
}
function checklist() {
  const role = $('role').value;
  const [a, b, c, url, label] = byRole[role];
  checks[role] ||= [false, false, false];
  $('checklist').innerHTML = [a,b,c].map((s,i) =>
    '<label><input type="checkbox" ' + (checks[role][i] ? 'checked' : '') + '>' + esc(s) + '</label>').join('') + link(url, label);
  $('checklist').querySelectorAll('input').forEach((el,i) => { el.onchange = () => {checks[role][i] = el.checked} });
}
function show(data) {
  report = data;
  diff = null;
  checks = {};
  $('delta').hidden = true;
  $('message').textContent = '';
  $('profile').hidden = false;
  $('start').hidden = true;
  const key = data.subject.key;
  const back = key === 'list' ? 'list' : key.startsWith('grant/') ? 'grant' : key.startsWith('journal/') ? 'journal' : 'institution';
  $('back').href = '#' + back;
  $('back').textContent = back === 'list' ? '← Edit list' : '← New search';
  $('role').selectedIndex = back === 'journal' ? 3 : data.subject.agency ? 2 : 0;
  identity();
  checklist();
  resetFilters();
  window.scrollTo(0, 0);
}
function runList() {
  try {
    const p = model.parse($('lines').value);
    if (p.invalid.length) throw Error('Check line numbers ' + p.invalid.slice(0,15).join(', ') +
      (p.invalid.length > 15 ? ' and ' + (p.invalid.length - 15) + ' more' : '') + '. Use one DOI or PMID per line.');
    if (!p.ids.length) throw Error('Enter at least one DOI or PMID.');
    $('validation').textContent = '';
    listReport = lib.report('list', p.ids);
    listReport.duplicateLines = p.duplicates;
    location.hash = 'results';
  } catch (error) { $('validation').textContent = error.message }
}
function navigate() {
  const key = location.hash.slice(1) || 'institution';
  try {
    if (Object.hasOwn(modes, key)) selectMode(key);
    else if (key === 'results') {
      if (!listReport) {location.replace('#list'); return}
      show(listReport);
      if (report.duplicateLines) $('message').textContent = 'Repeated identifiers removed · ' + report.duplicateLines;
    } else show(lib.report(decodeURIComponent(key)));
  } catch {
    selectMode('institution');
    $('count').textContent = 'Record unavailable in this release. Search by identifier or try a list.';
  }
  window.scrollTo(0,0);
}
function download() {
  const role = $('role').value;
  const steps = byRole[role].slice(0,3).map((step,i) => ({step, completed: checks[role][i]}));
  const payload = {...report, exported: new Date().toISOString(), role, steps};
  const a = document.createElement('a');
  a.download = 'FraudLib-review-' + date(payload.exported) + '.json';
  a.href = URL.createObjectURL(new Blob([JSON.stringify(payload)], {type:'application/json'}));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  $('message').textContent = 'Export includes all rows, source details and the selected checklist. Keep the file private.';
}
async function compare() {
  const file = $('file').files[0], selection = report;
  $('file').value = '';
  if (!file) return;
  try {
    if (file.size > 32000000) throw Error('Use a review file of at most 32 MB.');
    const prior = JSON.parse(await file.text());
    if (report !== selection) return;
    diff = model.compare(report, prior);
    $('message').textContent = '';
    $('delta').hidden = false;
    $('delta').textContent = 'Compared with ' + date(String(prior.exported || '')) + ' · ' +
      num(diff.changes.size) + (diff.changes.size === 1 ? ' row' : ' rows') + ' added or changed · ' + num(diff.removed.length) + ' no longer present.' +
      (diff.subjectChanged ? ' Selection metadata changed.' : '') +
      ' A difference may reflect coverage, order or list changes. Verify both versions.' +
      (diff.removed.length ? ' Missing keys include ' + diff.removed.slice(0,12).join(', ') + '.' : '');
    resetFilters(diff.changes.size ? 'Added or changed' : 'All records');
  } catch {
    diff = null;
    $('delta').hidden = true;
    resetFilters();
    $('message').textContent = 'Could not compare. Choose an earlier FraudLib JSON export for the same selection, up to 32 MB.';
  }
}
async function data(path) {
  const r = await fetch(path, {cache:'no-cache'});
  if (!r.ok) throw Error('Missing release file');
  const bytes = new Uint8Array(await r.arrayBuffer());
  if (bytes[0] === 31 && bytes[1] === 139) {
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
  }
  return JSON.parse(new TextDecoder().decode(bytes));
}
async function start() {
  lib = model.build(...await Promise.all(['observatory-data.gz', 'network.gz', 'portfolio-references.json'].map(data)));
  $('coverage').innerHTML = metrics([[lib.schools, 'Affiliation IDs'], [lib.grants, 'Award and application IDs'],
    [lib.journals, 'Journal labels'], [lib.records, 'Catalog records']]);
  $('receipts').innerHTML = '<p>Medical affiliations, NIH register and federal references · ' + esc(lib.sources.fixed) +
    '</p><p>Crossref / Retraction Watch · ' + esc(date(lib.sources.asOf)) + ' · ' +
    link('https://gitlab.com/crossref/retraction-watch-data/-/commit/' + lib.sources.revision, 'Catalog revision') +
    '</p><ul>' + Object.keys(lib.sources.receipts).map(k => '<li>' + esc(sourceStamp(k)) + '</li>').join('') + '</ul>';
  const retained = Object.keys(lib.sources.receipts).filter(k => lib.sources.receipts[k].retained);
  if (retained.length) $('coverage').insertAdjacentHTML('beforeend','<small>Previous data retained for ' + esc(retained.join(', ').toUpperCase()) + '</small>');
  $('role').innerHTML = options(Object.keys(byRole).map(s => [s,s]));
  $('role').onchange = checklist;
  // Update the active mode before a fast paste or an assistive input event.
  for (const a of document.querySelectorAll('.modes a')) {
    a.addEventListener('click', e => {
      if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      selectMode(a.hash.slice(1));
    });
  }
  $('query').oninput = $('source').onchange = search;
  $('kind').onchange = $('within').oninput = filter;
  $('run').onclick = runList;
  $('example').onclick = () => {
    $('lines').value = '10.1017/cem.2017.354\n30439868\n10.1158/1940-6207.capr-14-0411';
    $('validation').textContent = '';
  };
  $('clear').onclick = () => {
    $('lines').value = $('validation').textContent = '';
    listReport = null;
    if (report?.subject.key === 'list') {
      report = null;
      filtered = [];
      for (const name of ['cards','identity','delta','message','checklist']) $(name).replaceChildren();
    }
  };
  $('save').onclick = download;
  $('compare').onclick = () => $('file').click();
  $('file').onchange = compare;
  $('print').onclick = () => window.print();
  window.addEventListener('beforeprint', () => {
    if ($('profile').hidden) return;
    $('shown').textContent = num(filtered.length) + ' rows · ' + $('kind').value + ' · ' + $('role').value;
    $('cards').innerHTML = filtered.map(card).join('');
  });
  window.addEventListener('afterprint', () => { if (!$('profile').hidden) render() });
  $('loading').hidden = true;
  $('app').hidden = false;
  window.addEventListener('hashchange', navigate);
  navigate();
}
start().catch(() => {
  $('app').hidden = true;
  $('loading').hidden = false;
  $('loading').textContent = 'Could not open all source files. No check was performed. Retry in a current browser or check the release on GitHub.';
});
})();
