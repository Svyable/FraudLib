// SPDX-License-Identifier: 0BSD
'use strict';
(() => {
const M = WorldReview;
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => (
  {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = x => x.toLocaleString('en-US');
const link = (url, label) => /^https:\/\/[^\s]+$/.test(url) ?
  '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(label) + ' ↗</a>' : esc(label);
const doiLink = (key,label=key) => link('https://doi.org/' + key.split('/').map(encodeURIComponent).join('/'),label);
const authorLink = doi => '<a href="#orcid/' + encodeURIComponent(doi) + '">Check a contributor’s ORCID</a>';
const pub = n => link('https://pubmed.ncbi.nlm.nih.gov/' + encodeURIComponent(n) + '/', 'PMID ' + n);
const org = (key, label=key) => '<a href="#org/' + encodeURIComponent(key) + '">' + esc(label) + '</a>';
const option = (id,name) => '<option value="' + esc(id) + '">' + esc(name) + '</option>';
const metrics = items => items.map(([count, name]) => '<div><b>' + fmt(count) + '</b>' + esc(name) + '</div>').join('');
const coverage = (...items) => { $('coverage').innerHTML = metrics(items) };
const pending = new Map();
const views = ['directory','institution','orcid','changes'];
const roleLabels = ['Retracted article','Retraction notice','Article with erratum','Erratum notice',
  'Article with concern','Concern notice','Republished original','Replacement'];
let additions, recent, byPMID, registry, catalog, roleSeries, records, byID, links, selected, live, ledger, controls, step, generation = 0, checkID = 0;
function asset(name) {
  if (!pending.has(name)) pending.set(name, (async () => {
    const res = await fetch(name, {cache:'no-cache',credentials:'omit'});
    if (!res.ok) throw Error('Data unavailable.');
    const bytes = new Uint8Array(await res.arrayBuffer());
    if (bytes[0] === 31 && bytes[1] === 139)
      return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
    return JSON.parse(new TextDecoder().decode(bytes));
  })());
  return pending.get(name);
}
async function request(url) {
  const res = await fetch(url, {credentials:'omit', referrerPolicy:'no-referrer', signal:AbortSignal.timeout(20000)});
  if (!res.ok) throw Error('Source unavailable (HTTP ' + res.status + '). No conclusion is possible.');
  return res.json();
}
function save(payload, filename) {
  const node = document.createElement('a');
  node.download = filename;
  node.href = URL.createObjectURL(new Blob([JSON.stringify(payload)], {type:'application/json'}));
  node.click();
  setTimeout(() => URL.revokeObjectURL(node.href), 30000);
}
function page(items, start, region, controlsID, renderer, none) {
  const size = 10, slice = items.slice(start, start + size);
  $(region).innerHTML = slice.map(renderer).join('') || '<p class="empty">' + esc(none) + '</p>';
  const bar = $(controlsID);
  bar.replaceChildren();
  if (items.length > size) {
    for (const [label,dir,stop] of [['Previous',-1,!start],['Next',1,start+size>=items.length]]) {
      const b = document.createElement('button');
      b.textContent = label;
      b.disabled = stop;
      b.onclick = () => {
        page(items, start + dir*size, region, controlsID, renderer, none);
        $(region).scrollIntoView({block:'start'});
      };
      bar.append(b);
    }
    const count = document.createElement('small');
    count.textContent = fmt(start+1) + '–' + fmt(start+slice.length);
    bar.append(count);
  }
}
function setupAdditions(source, start, end) {
  if (source.start !== start || source.end !== end) throw Error('Different release pair');
  additions = source;
  recent = new Map();
  byPMID = new Map();
  for (const row of source.rows) {
    byPMID.set(row[0],row);
    for (const key of row[3]) {
      if (!recent.has(key)) recent.set(key,[]);
      recent.get(key).push(row);
    }
  }
}
function setupDirectory(data, articles, indexed, gains) {
  setupAdditions(gains,indexed.frames[0].sha,indexed.frames[1].sha);
  roleSeries = indexed;
  registry = data;
  catalog = articles;
  links = new Map();
  for (const row of catalog.rows) for (const key of row[2]) {
    if (!links.has(key)) links.set(key, []);
    links.get(key).push(row);
  }
  const updates = new Set(articles.rows.filter(changed).flatMap(row=>row[2]));
  const repairs = new Set(articles.rows.filter(row => row[3].some(e => ['Correction','Reinstatement'].includes(e[1]))).flatMap(row => row[2]));
  records = registry.records.map(([id, name, locations, status, types, aliases]) => ({
    id, name, locations, status, types, aliases, updates:updates.has(id) || recent.has(id), repair:repairs.has(id), school:registry.schools[id],
    index:M.fold([id,name,...locations.map(p=>p[1]),...aliases].join(' '))
  }));
  byID = new Map(records.map(r => [r.id, r]));
  if (byID.size !== records.length) throw Error('Duplicate institution');
  $('country').innerHTML = option('', 'All locations') + Object.entries(registry.countries)
    .sort((a,b) => a[1].localeCompare(b[1])).map(([k,v]) => option(k,v + ' · ' + k)).join('');
  $('limits').textContent = 'ROR v' + registry.version + ' · ' + registry.date +
    '. Names and aliases are search aids. Select an exact record. ' + fmt(catalog.rows.length) +
    ' selected works have direct OpenAlex affiliation links in the editorial sample.' +
    ' Separately, ' + fmt(recent.size) + ' organizations link to articles with new PubMed labels on 28–29 December 2026.' +
    (catalog.failed || additions.failed ? ' Some source requests failed. Coverage is partial.' : '');
  $('q').oninput = $('sample').onchange = $('country').onchange = search;
}
const locationText = r => r.locations.map(([code,city]) => [city,registry.countries[code] || code].filter(Boolean).join(', ')).join(' / ');
const label = r => [r.updates && 'Index change', r.school && 'Medical sample', links.has(r.id) && 'Notice links'].filter(Boolean).join(' · ') || 'Directory only';
function search() {
  const q = M.fold(M.ror($('q').value)), kind = $('sample').value, place = $('country').value;
  const words = q.split(/\s+/).filter(Boolean);
  const rows = records.filter(r => (!place || r.locations.some(([code]) => code === place)) &&
    (!kind || (kind === 'active' ? r.status === 'active' : kind === 'archived' ? r.status !== 'active' :
      kind === 'medical' ? r.school : kind === 'repair' ? r.repair : kind === 'updates' ? r.updates : links.has(r.id))) &&
    words.every(word => r.index.includes(word)));
  if (q) {
    const i = rows.findIndex(r => r.id === q || M.fold(r.name) === q);
    if (i > 0) rows.unshift(...rows.splice(i,1));
  }
  $('count').textContent = fmt(rows.length) + ' organizations';
  page(rows, 0, 'results', 'browse', r => '<a class="pick" href="#org/' + r.id + '"><div><strong>' +
    esc(r.name) + '</strong><small>' + esc([r.id,locationText(r),r.status].filter(Boolean).join(' · ')) +
    '</small></div><span class="badge">' + esc(label(r)) + '</span><span class="arrow" aria-hidden="true">→</span></a>',
    'No matching registry record. Try an alias or remove the filter. This says nothing about publication history.');
}
function roleHistory(pmid, np) {
  const ids = [pmid,np].filter(Boolean);
  if (!ids.length) return '';
  const changes = ids.some(id => new Set(roleSeries.samples[id]).size > 1);
  const describe = bits => bits === null ? 'Absent from release' :
    roleLabels.filter((_,i) => bits & (1<<i)).join(', ') || 'No selected role';
  return '<details><summary>' + (changes ? 'Indexed role changed' : 'Check PubMed history') + '</summary>' +
    ids.map(id => '<p>' + (id === pmid ? 'Article' : 'Notice') + ' · ' + pub(id) + '</p>' +
      roleSeries.frames.map(({date},i) => '<div>' + esc(date) + ' · ' + describe(roleSeries.samples[id][i]) + '</div>').join('')).join('') +
    '<p class="sub">These labels refer to the PMID in each snapshot. Read the publisher’s notice to establish the affected version.</p></details>';
}
function article([key,work,,events]) {
  return '<article class="card"><h3>' + doiLink(key) + '</h3>' + link('https://openalex.org/' + work,work) + ' · ' + authorLink(key) +
    events.map(([id,kind,when,nd,journal,pmid,np]) =>
      '<div class="event"><span class="pill' + (['Correction','Reinstatement'].includes(kind) ? ' repair' : '') + '">' + esc(kind) + '</span> ' + esc(when || 'Date uncertain') +
      ' · ' + esc(journal) + '<div class="links">' + (pmid ? pub(pmid) : '') + doiLink(nd,'Publisher notice') +
      (np ? pub(np) : '') + '<a href="network.html#notice-' + id + '">RW ' + id + '</a></div>' + roleHistory(pmid,np) + '</div>').join('') + '</article>';
}
const changed = row => row[3].some(e => e.slice(5).some(id => id && new Set(roleSeries.samples[id]).size > 1));
function articleGains(key) {
  const rows = recent.get(key) || [];
  if (!rows.length) return '';
  return '<div class="box" id="newLabels"><h2>New PubMed labels · 28–29 Dec 2026</h2>' +
    '<p>This separate check uses the original article PMID and an affiliation listed by OpenAlex. ' +
    'The dates refer to indexing. Read the linked records to check what changed and when. ' +
    '<a href="#changes">Compare releases →</a></p>' +
    rows.map(([id,doi,work,,b,a]) => '<div class="event"><strong>' +
      roleLabels.filter((_,j) => a & ~b & 21 & (1<<j)).join(' · ') + '</strong><div class="links">' +
      pub(id) + (doi ? doiLink(doi) + authorLink(doi) : '') + link('https://openalex.org/' + work,work) +
      '<a href="#changes/' + id + '">View index change</a></div></div>').join('') +
    '<p class="sub">OpenAlex check · ' + esc(additions.checked) + (additions.failed ? ' · Incomplete requests' : '') + '</p></div>';
}
function profile(r) {
  selected = r;
  live = null;
  $('live').replaceChildren();
  $('fetchOrg').disabled = false;
  const rows = links.get(r.id) || [];
  const fixed = r.school ? '<p><a href="portfolio.html#school/' + esc(r.school[0]) + '">Medical sample · ' +
    esc(r.school[1]) + ' →</a> · ' + fmt(r.school[3]) + ' OpenAlex flags among ' + fmt(r.school[2]) +
    ' articles from 2015–2020.</p>' : '<p>Outside the selected 2015–2020 medical affiliation panel.</p>';
  $('record').innerHTML = '<div class="box"><div class="eyebrow">' + esc(r.status) + ' · ' + esc(r.types.join(' / ')) +
    '</div><h2>' + esc(r.name) + '</h2>' + esc(locationText(r)) + ' · ' + link('https://ror.org/' + r.id, 'ROR ' + r.id) +
    '<div class="links"><a href="monitor.html#watch/' + esc(r.id) + '">Watch changes →</a> <a href="monitor.html#accountability/' + esc(r.id) + '">Corrections and public responses →</a></div>' +
    (r.aliases.length ? '<details><summary>Other names and aliases</summary>' + r.aliases.map(esc).join(' · ') + '</details>' : '') +
    fixed + '<p class="rule">A publication can list several institutions. Verify the specific campus, dates and contribution. No match is inconclusive.</p></div>' +
    articleGains(r.id) + '<div class="box"><h2>Editorial records</h2><p>' + fmt(rows.length) +
    ' linked works from ' + fmt(catalog.total) + ' distinct original DOIs checked against OpenAlex. ' +
    'This selection omits other notices. Check the publisher’s full history. A notice cannot establish institutional fault.</p>' +
    '<p class="sub">OpenAlex check · ' + esc(catalog.checked) + ' · ' +
    link('https://gitlab.com/crossref/retraction-watch-data/-/commit/' + catalog.revision, 'Retraction Watch via Crossref') +
    (catalog.failed ? ' · Some lookups failed' : '') + '</p>' +
    '<div class="row"><label class="expand">Filter works by notice<select id="filterNotice">' +
    option('', 'All events') + (rows.some(changed) ? option('updates', 'PubMed changes in this selection · ' + rows.filter(changed).length) : '') + ['Correction','Reinstatement','Expression of concern','Retraction'].map(t => option(t, t + ' · ' + rows.filter(x => x[3].some(e => e[1] === t)).length)).join('') +
    '</select></label><div class="row" id="articlePages"></div></div><div id="articles"></div>' + '</div>';
  $('filterNotice').onchange = () => {
    const name = $('filterNotice').value;
    page(rows.filter(x => name === 'updates' ? changed(x) : !name || x[3].some(e => e[1] === name)), 0, 'articles', 'articlePages', article, 'No work in this selection. Other coverage may differ.');
  };
  $('filterNotice').onchange();
}
async function more() {
  const requestID = generation, key = selected.id;
  $('fetchOrg').disabled = true;
  $('live').className = '';
  $('live').textContent = 'Checking the exact ROR and direct affiliations…';
  live = null;
  try {
    const endpoint = 'https://api.openalex.org/institutions/https://ror.org/' + key;
    const inst = M.verifyOrg(await request(endpoint), key);
    if (generation !== requestID) return;
    const url = 'https://api.openalex.org/works?filter=institutions.id:' + inst +
      ',type:article,is_retracted:true&include_pulled=true&sort=publication_date:desc&per_page=100&select=id,doi,publication_year,is_retracted,authorships';
    const page = await request(url);
    if (generation !== requestID) return;
    const rows = M.direct(page.results,key,inst);
    live = {endpoint,url,retrieved:new Date().toISOString(), total:page.meta.count, inspected:page.results.length, rows};
    $('live').innerHTML = '<b>' + fmt(rows.length) + ' records with both identifiers</b><p>Inspected ' +
      fmt(page.results.length) + ' of ' + fmt(page.meta.count) + ' results. Omitted records can have incomplete affiliations. ' +
      link(url,'Source query') + '</p><p>These are OpenAlex flags. Check corrections and reversals with the journal.</p>' +
      rows.map(x => '<p>' + esc(x.year) + ' · ' + link(x.work, x.work.split('/').pop()) +
        (x.doi ? ' · ' + doiLink(x.doi) : ' · DOI missing') + '</p>').join('');
  } catch {
    if (generation !== requestID) return;
    $('live').className = 'warn';
    $('live').textContent = 'No verified result. OpenAlex may be unavailable, rate limited or missing this ROR. Use the publication list check.';
  } finally {
    if (generation === requestID) $('fetchOrg').disabled = false;
  }
}
$('fetchOrg').onclick = more;
$('saveOrg').onclick = () => {
  const {index, ...organization} = selected;
  const ids = new Set((links.get(selected.id) || []).flatMap(row => row[3].flatMap(e => e.slice(5).filter(Boolean))));
  const history = {rolesInBitOrder:roleSeries.roles, frames:roleSeries.frames,
    states:Object.fromEntries([...ids].map(id => [id,roleSeries.samples[id]]))};
  const articleChanges = {start:additions.start,end:additions.end,checked:additions.checked,failed:additions.failed,
    fields:additions.fields,rows:recent.get(selected.id) || []};
  save({organization, live, history, articleChanges, registry:{source:registry.source, date:registry.date,sha256:registry.sha256},
    scope:'Exact ROR only. A link does not imply fault. The medical and notice samples overlap.',
    medicalFields:['OpenAlex ID','name','articles','flags'], catalog:catalog.revision, asOf:catalog.checked,
    partial:!!catalog.failed, publicationFields:['doi','work','affiliation RORs','events','OpenAlex PMID if present'],
    eventFields:['RW ID','type','date','notice DOI','journal','original PMID','notice PMID'],
    publications:links.get(selected.id) || []}, 'FraudLib-' + selected.id + '.json');
};

function resetAnswer() {
  checkID++;
  $('answer').replaceChildren();
  $('answer').className = '';
}
function examples() {
  $('examples').innerHTML = controls.map((p,i) => '<div class="box"><div class="eyebrow">eLife · Version 2</div><h3>' +
    doiLink(p.doi) + '</h3><p>' + p.slots.length + ' author positions with publisher-authenticated ORCID iDs.</p>' +
    '<small>' + link(p.source, 'Publisher XML') + ' · CC BY 4.0 · Authors credited on article</small>' +
    '<button data-example="' + i + '">Load example ' + (i+1) + '</button></div>').join('');
  for (const b of $('examples').querySelectorAll('button')) {
    b.onclick = () => {
      const example = controls[Number(b.dataset.example)];
      $('doi').value = example.doi;
      $('oid').value = (example.slots.find(s => s[2].length) || example.slots[0])[1];
      check(false);
      $('answer').scrollIntoView({block:'center'});
    };
  }
}
async function check(remote) {
  resetAnswer();
  const seq = checkID;
  try {
    const {key,id} = M.input($('doi').value, $('oid').value);
    let hit, url, source, sha256;
    if (remote) {
      url = 'https://api.crossref.org/works/' + encodeURIComponent(key);
      source = 'Crossref deposit';
      $('answer').textContent = 'Checking the DOI with Crossref…';
      const record = await request(url);
      if (seq !== checkID) return;
      hit = M.crossref(record.message,key,id);
    } else {
      const e = controls.find(item => item.doi === key);
      if (!e) throw Error('Outside the two publisher samples. Use the Crossref check for another public DOI.');
      url = e.source;
      source = 'eLife version 2';
      sha256 = e.sha256;
      const row = e.slots.find(s => s[1] === id);
      if (row) hit = {position:row[0], authenticated:true, places:row[2]};
    }
    const label = hit?.authenticated ? 'Authentication asserted for this author position' :
      hit ? 'Identifier listed without confirmed authentication' : 'No matching assertion in this source';
    const scope = 'This verifies only the metadata claim on this work. Check the source version and contributor role. Missing metadata is inconclusive.';
    $('answer').className = hit?.authenticated ? '' : 'warn';
    $('answer').innerHTML = '<b>' + label + '</b><p>' + link(url,source) + ' · ' + doiLink(key) +
      (hit ? ' · Author position ' + hit.position : '') + '</p>' +
      (hit?.places.length ? '<p>Affiliations listed at that position · ' + hit.places.map(k => org(k)).join(' · ') + '</p>' : '') +
      '<p>' + scope + '</p><button id="receipt">Save private receipt</button>';
    const receipt = {source,url,sha256,doi:key,orcid:id,hit:hit || null,label,scope,checked:new Date().toISOString()};
    $('receipt').onclick = () => save(receipt, 'FraudLib-identifier.json');
  } catch (e) {
    if (seq !== checkID) return;
    $('answer').className = 'warn';
    $('answer').textContent = e instanceof TypeError || e.name === 'TimeoutError' ?
      'Source did not respond with usable data. The check is inconclusive.' : e.message;
  }
}
$('doi').oninput = $('oid').oninput = resetAnswer;
$('reset').onclick = () => { resetAnswer(); $('doi').value = $('oid').value = '' };
$('local').onclick = () => check(false);
$('remote').onclick = () => check(true);

function setupLedger() {
  if (!ledger.intervals.every(M.verifyInterval)) throw Error('Inconsistent directional counts');
  $('role').innerHTML = roleLabels.map((t,j) => option(j,t)).join('');
  $('role').value = '2';
  $('interval').innerHTML = ledger.intervals.map((r,j) => option(j, ledger.frames[j].latest.date +
    ' → ' + ledger.frames[j+1].latest.date)).join('');
  $('interval').selectedIndex = ledger.intervals.length - 1;
  $('interval').onchange = $('role').onchange = () => {
    $('pmid').value = $('direction').value = '';
    balance();
  };
  $('pmid').oninput = $('direction').onchange = directions;
}
function trend(role) {
  const history = ledger.frames.at(-1).history;
  const values = history.map(s => s.roles[ledger.roles[role]]);
  const hi = Math.max(1,...values);
  $('trend').innerHTML = values.map((v,i) => {
    const h = Math.round(70*v/hi);
    const date = history[i].date;
    return '<button aria-label="' + esc(date + ' · ' + fmt(v)) + '" title="' + esc(date + ' · ' + fmt(v)) +
      '"><svg viewBox="0 0 30 75" preserveAspectRatio="none" aria-hidden="true"><rect x="3" width="24" y="' +
      (75-h) + '" height="' + h + '"/></svg>' + esc(date.slice(5)) + '</button>';
  }).join('');
  const buttons = $('trend').querySelectorAll('button');
  buttons.forEach((b,i) => {
    b.onclick = () => {
      buttons.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      $('point').textContent = history[i].date + ' · ' + fmt(values[i]) + ' of ' +
        fmt(history[i].active) + ' active PMIDs · File ' + history[i].through;
    };
  });
  buttons[buttons.length-1].click();
}
function balance() {
  const j = Number($('role').value), i = Number($('interval').value);
  step = ledger.intervals[i];
  const [b,a,k,g,l] = step.totals[j];
  const low = Math.max(0,a-b), high = Math.min(a,step.population-b);
  const frames = ledger.frames.slice(i,i+2);
  coverage([step.population, 'PMIDs in either release'],[step.changes.length, 'Changed editorial records'],
    [ledger.roles.length, 'Indexed roles'],[ledger.frames.at(-1).history.length, 'Historical totals']);
  $('balance').innerHTML = (ledger.warning ? '<p class="caution">' + esc(ledger.warning) + '</p>' : '') +
    '<div class="metrics">' + metrics([[b,'Before'],[a,'After'],[k,'Kept role'],[g,'Added'],[l,'Removed']]) +
    '</div>' + (step.start === additions.start && (21 & (1 << j)) ?
    '<p class="sub">Across the three original article roles, ' + fmt(additions.rows.length) + ' of ' +
    fmt(additions.eligible) + ' eligible PMIDs have direct OpenAlex links to ' + fmt(recent.size) +
    ' organizations. Multiple affiliations can appear on one article. ' +
    (additions.failed ? 'Some lookups failed. ' : '') + 'Expand a row to open its ROR profiles. <a href="#updates">Browse these institutions →</a></p>' : '') +
    '<p><b>Net change ' + (a-b > 0 ? '+' : '') + fmt(a-b) + '.</b> From the totals alone, ' +
    fmt(low) + ' to ' + fmt(high) + ' records could have gained this role. Matching individual PMIDs gives <b>' +
    fmt(g) + ' gains and ' + fmt(l) + ' losses</b>.</p><p class="sub">' +
    'Both sides balance · ' + fmt(b) + ' + ' + fmt(g) + ' = ' + fmt(a) + ' + ' + fmt(l) +
    '. A record can have multiple roles. The same paper can appear on both sides.</p>';
  $('provenance').innerHTML = '<details><summary>Source hashes and proof scope</summary>' +
    frames.map(f => '<p>' + link('https://github.com/Svyable/FraudLib/blob/' + f.sha + '/coverage.json', f.latest.date + ' · Source manifest') +
      '<br>SHA-256 · ' + esc(f.manifest) + '</p>').join('') +
    '<p>Lean proves the count identity, sharp bounds on gains and the eight fixed December witnesses. ' +
    'The build verifies each input block and compares role bits by PMID. These checks cannot establish why a field changed.</p></details>';
  directions();
  trend(j);
}
function affiliationLinks(id) {
  const row = byPMID.get(id);
  if (step.end !== additions.end || step.start !== additions.start) return '';
  if (!row) return additions.withheld[id] ? '<br>Link withheld · ' + esc(additions.withheld[id]) : '';
  return '<details><summary>Listed affiliations · ' + row[3].length + '</summary>' +
    link('https://openalex.org/' + row[2],row[2]) + '<br>' + row[3].map(r => org(r)).join(' · ') + '</details>';
}
function directions() {
  const bit = 1 << Number($('role').value);
  const q = $('pmid').value.trim(), dir = $('direction').value;
  const rows = step.changes.filter(([id,b,a]) => ((a^b)&bit) && (dir === '' || (dir === 'gain') === Boolean(a&bit)) &&
    (!q || String(id).includes(q)));
  $('nRows').textContent = fmt(rows.length) + ' changed PMIDs';
  page(rows,0,'changeRows','changePages', ([id,b,a,was,now]) =>
    '<div class="transition">' + pub(id) + '<span class="badge">' + (a&bit ? 'Role added' : 'Role removed') +
    '</span><div class="state">' + (!was ? 'New to the index' : !now ? 'No longer in this index' : 'Present in both releases') + affiliationLinks(id) + '</div></div>',
    'No matching change for this role and interval. Other roles and stable records are outside this list.');
}
$('saveHistory').onclick = () => save({roles:ledger.roles, fields:['before','after','kept','gained','lost'],
  changeFields:['PMID','earlier role mask','later role mask','present before','present after'],
  articleChanges:step.start === additions.start ? additions : null,
  rolesInBitOrder:true, frames:ledger.frames.filter(f => [step.start,step.end].includes(f.sha)), comparison:step,
  note:'All eight roles. Derived from NLM. Index changes are not editorial dates or findings. No agency endorsement.'},
  'FraudLib-PubMed-changes.json');

async function route() {
  const ticket = ++generation;
  ++checkID;
  const [tab,key] = location.hash.slice(1).split('/');
  const view = tab === 'org' ? 'institution' : ['orcid','changes'].includes(tab) ? tab : 'directory';
  for (const name of views) $(name + 'View').hidden = true;
  for (const a of document.querySelectorAll('.modes a')) {
    if (a.hash === '#' + (view === 'institution' ? 'directory' : view)) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  $('status').textContent = 'Opening the public source files…';
  $('coverage').replaceChildren();
  const identity = view === 'orcid', history = view === 'changes';
  $('title').innerHTML = identity ? 'Verify an <em>ORCID.</em>' : history ? 'Track <em>corrections.</em>' : 'Find an <em>institution.</em>';
  $('lede').textContent = identity ? 'Check whether the publisher reports authentication for this exact article and contributor. No name search is used.' :
    history ? 'Compare two PubMed releases by PMID. Separate changes on original articles from changes on notices.' :
    'Identify the right campus, then check which publications connect to it. A registry entry alone says nothing about research conduct.';
  window.scrollTo(0,0);
  try {
    if (identity) {
      controls = await asset('publisher-checks.json');
      if (ticket !== generation) return;
      const slots = controls.flatMap(c => c.slots);
      coverage([controls.length,'Example articles'],[slots.length,'Authenticated positions'],
        [new Set(slots.map(x=>x[1])).size,'Distinct iDs'],[slots.flatMap(x=>x[2]).length,'Affiliation links']);
      resetAnswer();
      $('oid').value = $('doi').value = '';
      if (key) {
        const doi = decodeURIComponent(key);
        if (doi.length <= 512 && /^10\.\d{4,9}\/\S+$/.test(doi)) $('doi').value = doi;
      }
      examples();
    } else if (history) {
      const [series,gains] = await Promise.all([asset('editorial-changes.gz'),asset('article-changes.gz')]);
      if (ticket !== generation) return;
      ledger = series;
      setupAdditions(gains,series.frames[0].sha,series.frames[1].sha);
      setupLedger();
      $('pmid').value = $('direction').value = '';
      const row = byPMID.get(Number(key));
      if (row && String(row[0]) === key) {
        $('interval').selectedIndex = 0;
        $('role').selectedIndex = roleLabels.findIndex((_,j) => row[5] & ~row[4] & 21 & (1<<j));
        $('pmid').value = key;
      }
      balance();
    } else {
      if (!registry) {
        const assets = await Promise.all([asset('organizations.gz'),asset('world-links.gz'),asset('indexed-roles.gz'),asset('article-changes.gz')]);
        if (ticket !== generation) return;
        setupDirectory(...assets);
      }
      coverage([records.length,'ROR records'], [Object.keys(registry.countries).length,'Countries and territories'],
        [links.size,'RORs linked to notices'], [Object.keys(registry.schools).length,'Medical profiles']);
      if (view === 'institution') {
        if (!byID.has(key)) throw Error('Unknown ROR');
        profile(byID.get(key));
      } else {
        if (tab === 'updates') {
          $('q').value = $('country').value = '';
          $('sample').value = 'updates';
        }
        search();
      }
    }
    $('status').textContent = '';
    $(view + 'View').hidden = false;
  } catch {
    if (ticket === generation) $('status').textContent = 'Record or source file unavailable. No result was verified. Try the directory or reload in a current browser.';
  }
}
window.addEventListener('hashchange', route);
route();
})();
