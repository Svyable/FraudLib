// SPDX-License-Identifier: 0BSD
'use strict';

// No network calls, fuzzy identity joins, or transitive article / notice joins.
const InstitutionReview = (() => {
  const agencies = ['nih', 'cihr', 'ukri', 'nhmrc', 'eu', 'snsf', 'kaken'];
  const fold = value => String(value).normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
  const terms = value => fold(value).replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const unique = items => [...new Set(items.filter(Boolean))];
  const limits = 'These are selected bibliographic and funding links. They establish neither responsibility nor eligibility. Missing matches are inconclusive. Read the current source and any amendments, confirm the specific role and seek a response before acting.';
  const add = (map, key, value) => {
    if (!key) return;
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(value);
  };
  function identifier(input) {
    const raw = input.trim().toLowerCase();
    const value = raw
      .replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/)/, '')
      .replace(/^(?:pmid:?\s*|https?:\/\/pubmed\.ncbi\.nlm\.nih\.gov\/)([1-9]\d{0,8})\/?$/, '$1');
    if (raw !== value && /^\d+$/.test(value) && !/^(?:pmid|https?:\/\/pubmed\.)/.test(raw)) return '';
    if (value.length > 512 || /[\x00-\x1f\x7f]/.test(value)) return '';
    return /^(?:10\.\d{4,9}\/\S+|[1-9]\d{0,8})$/.test(value) ? value : '';
  }
  function parse(text) {
    const ids = new Set(), invalid = [];
    let duplicates = 0;
    text.split(/\r?\n/).forEach((line, i) => {
      if (!line.trim()) return;
      const key = identifier(line);
      if (!key) invalid.push(i + 1);
      else if (ids.has(key)) duplicates++;
      else ids.add(key);
    });
    if (ids.size > 5000) throw Error('Split this list into groups of at most 5,000 distinct identifiers.');
    return {ids: [...ids], invalid, duplicates};
  }
  function build(d, db, refs) {
    if (db.version !== 2 || db.edition !== 'public' || !db.feeds.rw.rows.length ||
        !d.schools.length || !refs.excluded.length || !Object.keys(refs.articles).length) {
      throw Error('Incomplete or unsupported public release');
    }
    const held = new Set(refs.excluded);
    const original = new Map(), notice = new Map(), journals = new Map();
    const federal = new Map(), affiliation = new Map(), awards = new Map();
    const schools = new Map(), recipients = new Map(), grants = new Map();
    const countries = new Map(d.global.countries.map(c => [c.country, c.name]));
    const fields = new Map(d.fields[0].fields.map(f => [f.id.split('/').pop(), f.name]));
    const {rw} = db.feeds;
    for (const row of rw.rows) {
      const [,doi,pmid,nd,np] = row;
      add(original, doi, row);
      add(original, pmid, row);
      if (nd !== doi) add(notice, nd, row);
      if (np !== pmid) add(notice, np, row);
      add(journals, row[10] || 'Unspecified journal', row);
    }
    for (const [pmid, [doi, ids, corrections, retractions]] of Object.entries(refs.articles)) {
      const sources = ids.map(id => {
        const [url, amendment, sha256] = refs.federal[id];
        return {id, url, amendment, sha256};
      });
      const item = {pmid, doi, sources, corrections, retractions, ori: refs.ori?.[pmid]};
      add(federal, pmid, item);
      add(federal, doi, item);
    }
    for (const s of d.schools) {
      const country = countries.get(s.group) || s.group;
      const entity = {key: 'school/' + s.id, name: s.name, country, code: s.group, ror: s.ror,
        total: s.total, count: s.count, id: s.id, label: 'Publication affiliation'};
      schools.set(s.id, {...entity, works: s.works});
      for (const i of s.works) add(affiliation, d.works[i][1], entity);
    }
    function grant(agency, id, org, orgId, title, start, url, core = '', unit = '') {
      const rec = agency + ':' + (orgId || 'label:' + org);
      const key = agency + ':' + id;
      if (grants.has(key)) throw Error('Duplicate award identifier');
      if (!recipients.has(rec)) recipients.set(rec, {
        key: 'recipient/' + rec, name: org, agency, orgId, awardKeys: [],
        label: agency === 'eu' ? 'Project coordinator' : 'Award organization'
      });
      const g = {key: 'grant/' + key, name: title || id, label: agency === 'nih' ? 'NIH application' : 'Award',
        id, agency, org, orgId, recipient: 'recipient/' + rec, start, core, url, unit};
      recipients.get(rec).awardKeys.push(key);
      const data = {info: g, links: new Map()};
      grants.set(key, data);
      return data;
    }
    function pointer(data, token, basis, journal = '', year = '') {
      if (!token) return;
      if (!data.links.has(token)) {
        const link = {...data.info, basis: [], journal, year};
        add(awards, token, link);
        data.links.set(token, link);
      }
      const link = data.links.get(token);
      if (!link.basis.includes(basis)) link.basis.push(basis);
    }
    // NIH's network sample overlaps the larger fixed application register. Use the latter once.
    for (const a of d.nih.applications) grant('nih', String(a.id), a.org, a.ipf, a.number,
      a.fy, 'https://reporter.nih.gov/project-details/' + a.id, a.core, a.dept);
    for (const [pmid, id] of d.nih.links) pointer(grants.get('nih:' + id), String(pmid), 'RePORTER publication pointer');
    for (const [core, pmid, id] of d.nih.wider) {
      const data = grants.get('nih:' + id);
      if (!data || data.info.core !== core) throw Error('NIH core mismatch');
      pointer(data, String(pmid), 'Wider RePORTER index');
    }
    const basis = {cihr: 'PubMed grant reference', ukri: 'Gateway to Research output',
      eu: 'CORDIS output', nhmrc: 'Crossref award reference', snsf: 'Reported output', kaken: 'KAKEN or PubMed output'};
    for (const agency of Object.keys(basis)) {
      for (const g of db.feeds[agency].grants) {
        const data = grant(agency, String(g.id), g.org, g.orgId, g.title, g.start, g.url, g.core, g.unit);
        for (const p of g.papers) pointer(data, p.doi, p.source || basis[agency], p.journal, p.year);
      }
    }
    const directory = [];
    function index(entity, ...extra) {
      const {key, name, label, agency, country, id, org, orgId, code} = entity;
      const detail = [agency?.toUpperCase(), country, org, id || orgId].filter(Boolean).join(' · ');
      directory.push({key, name, label, detail, code, agency, search: terms([name, detail, code, ...extra].join(' '))});
    }
    for (const s of schools.values()) index(s, s.ror, 'openalex.org/' + s.id);
    for (const r of recipients.values()) index(r, ...unique(r.awardKeys.map(k => grants.get(k).info.org)));
    for (const {info} of grants.values()) index(info, info.core);
    for (const name of journals.keys()) index({key: 'journal/' + name, name, label: 'Journal label'});
    directory.sort((a, b) => a.name.localeCompare(b.name) || a.key.localeCompare(b.key));
    function search(query, mode, place = '') {
      const words = terms(query).split(' ');
      return directory.filter(x => (mode === 'institution' ? /^(school|recipient)\//.test(x.key) :
        x.key.startsWith(mode + '/')) && (!place || place === x.code || place === x.agency) &&
        words.every(t => x.search.includes(t)));
    }
    const sources = {
      fixed: '2026-12-29', cohort: 'OpenAlex medicine articles, 2015–2020. Selected education affiliations.',
      references: 'Selected reciprocal PubMed references to U.S. Federal Register publications',
      catalog: 'Crossref / Retraction Watch', revision: rw.revision, asOf: rw.asOf, built: db.built,
      receipts: Object.fromEntries(['rw', ...agencies.slice(1)].map(k => {
        const f = db.feeds[k];
        return [k, {checked: f.checked, retained: !!f.retained, source: f.source, scope: f.scope}];
      })),
      nih: 'NIH RePORTER selected application register and PMID pointers frozen 2026-12-29'
    };

    function event(r) {
      const [id, doi, pmid, noticeDOI, noticePMID, type, date,,, reasons, journal, year, publisher] = r;
      const unknown = reasons.some(s => /date.*unknown/i.test(s));
      return {id, doi, pmid, noticeDOI, noticePMID, journal, publisher,
        type: held.has(id) ? 'Role conflict' : type, date: unknown ? '' : date, year: unknown ? null : year,
        replace: !held.has(id) && reasons.includes('Retract and Replace')};
    }
    function item(token, key, rows = original.get(token) || [], links = awards.get(token) || []) {
      const events = rows.map(event).sort((a,b) => b.date.localeCompare(a.date) || a.id - b.id);
      return {key, token, events, references: federal.get(token) || [], awards: links,
        affiliations: affiliation.get(token) || [], noticeOnly: (notice.get(token) || []).map(event)};
    }
    function report(route, ids = []) {
      const path = route.slice(route.indexOf('/') + 1);
      let subject, items, scope;
      if (route === 'list') {
        if (!ids.length || ids.length > 5000 || ids.some(id => !id || identifier(id) !== id) ||
            new Set(ids).size !== ids.length) throw Error('Check the submitted identifiers.');
        subject = {name: 'Your publication list', key: route, label: 'Private check'};
        items = ids.map(id => item(id, id));
        scope = 'One row per distinct submitted identifier. A DOI and PMID can refer to the same work. No author or institution is inferred from your list.';
      } else if (route.startsWith('school/') && schools.has(path)) {
        const {works, ...s} = schools.get(path);
        subject = s;
        items = works.map(i => {
          const [work, doi, field] = d.works[i];
          return {...item(doi, work), work, field: fields.get(field) || field};
        });
        scope = 'OpenAlex medicine articles published in 2015–2020. Only works carrying a retraction flag in the fixed sample are listed. Every listed affiliation counts separately. Check the actual document and later editorial history.';
      } else if (route.startsWith('journal/') && journals.has(path)) {
        subject = {name: path, key: route, label: 'Journal label'};
        const groups = new Map();
        for (const row of journals.get(path)) add(groups, row[1] || row[2] || 'RW ' + row[0], row);
        items = [...groups].map(([key, rows]) => item(rows[0][1] || rows[0][2], key, rows));
        scope = 'Exact catalog journal label, all fields. Grouped by original DOI, then PMID if DOI is absent, otherwise record ID. A label can cover several titles or change over time. Total publication output is unknown.';
      } else {
        const r = route.startsWith('recipient/') && recipients.get(path);
        const g = route.startsWith('grant/') && grants.get(path);
        if (!r && !g) throw Error('This record is outside this release. Try another identifier or check a publication list.');
        const keys = r ? r.awardKeys : [path];
        const links = new Map(), inventory = [];
        for (const key of keys) {
          const data = grants.get(key);
          inventory.push({...data.info, identifiers: data.links.size});
          for (const [id, link] of data.links) add(links, id, link);
        }
        subject = {...(r || g.info), inventory};
        delete subject.awardKeys;
        items = [...links].map(([key, pointers]) => item(key, key, undefined, pointers));
        const hasRecord = x => Number(!!(x.events.length || x.references.length));
        items.sort((a, b) => hasRecord(b) - hasRecord(a));
        scope = (subject.agency === 'nih' ?
          'NIH RePORTER application pointers, grouped by original PMID. Coverage includes selected project histories and can extend beyond publication dates.' :
          'Selected ' + subject.agency.toUpperCase() + ' outputs grouped by original DOI.') +
          (subject.agency === 'eu' ? ' The organization is the project coordinator.' : '') +
          ' Check the award period, recipient and acknowledgement. A pointer cannot allocate spending to a paper or establish a grant violation.';
      }
      const editorial = new Set(), documents = new Set(), conflicts = new Set();
      for (const x of items) {
        for (const e of x.events) (e.type === 'Role conflict' ? conflicts : editorial).add(e.id);
        for (const a of x.references) for (const s of a.sources) documents.add(s.id);
      }
      const summary = {rows: items.length, catalogRecords: editorial.size,
        federalDocuments: documents.size, heldRecords: conflicts.size};
      return {format: 'FraudLib-institutions-1', subject, summary, scope, limits, sources, items};
    }
    return {search, report, sources, directory, countries, journals: journals.size, records: rw.rows.length,
      schools: schools.size, recipients: recipients.size, grants: grants.size};
  }
  function compare(current, prior) {
    if (current.format !== prior?.format || current.subject.key !== prior?.subject?.key ||
        !Array.isArray(prior.items)) throw Error('Choose an earlier FraudLib file for this same selection.');
    const before = new Map(prior.items.map(x => [x.key, x]));
    if (before.size !== prior.items.length) throw Error('Duplicate keys in earlier report.');
    const changes = new Map();
    for (const item of current.items) {
      if (!before.has(item.key)) changes.set(item.key, 'Added');
      else if (JSON.stringify(item) !== JSON.stringify(before.get(item.key))) changes.set(item.key, 'Changed');
      before.delete(item.key);
    }
    return {changes, removed: [...before.keys()], subjectChanged: JSON.stringify(prior.subject) !== JSON.stringify(current.subject)};
  }
  return {build, parse, compare, terms, agencies};
})();
if (typeof module !== 'undefined') module.exports = InstitutionReview;
