// SPDX-License-Identifier: 0BSD
// Exercise the production model against the public seed, before any rolling refresh.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const zlib = require('node:zlib');
const model = require('../docs/portfolio-model.js');
const read = path => JSON.parse(zlib.gunzipSync(fs.readFileSync(path)));
const fixed = read('docs/observatory-data.gz');
const network = read('docs/network.gz');
const refs = require('../observatory/economics/references.json');
const lib = model.build(fixed, network, refs);
const list = (...ids) => lib.report('list', ids);

test('all selected institutions reconcile by work ID, including zero flags', () => {
  const works = new Set(), events = new Set(), held = new Set(), linked = new Set();
  let links = 0, zero = 0;
  for (const s of fixed.schools) {
    const report = lib.report('school/' + s.id);
    assert.equal(report.subject.total, s.total);
    assert.equal(report.items.length, s.count);
    assert.equal(new Set(report.items.map(x => x.work)).size, s.count);
    if (!s.count) zero++;
    for (const [i, item] of report.items.entries()) {
      assert.equal(item.work, fixed.works[s.works[i]][0]);
      assert.equal(item.token, fixed.works[s.works[i]][1]);
      if (item.references.length) linked.add(item.work);
      for (const e of item.events) {
        assert.ok(item.token && item.token === e.doi);
        (e.type === 'Role conflict' ? held : events).add(e.id);
      }
      links++;
      works.add(item.work);
    }
  }
  assert.deepEqual([lib.schools, zero, links, works.size, events.size, held.size, linked.size],
    [1420, 546, 4268, 2784, 2208, 2, 14]);
  assert.equal(lib.search('03vek6s52', 'institution')[0].key, 'school/I136199984');
  assert.equal(lib.search('I136199984', 'institution', 'US').length, 1);
  assert.equal(lib.search('I136199984', 'institution', 'nih').length, 0);
  assert.deepEqual(lib.report('school/I136199984').items.find(x => x.work === 'W3027680906')
    .events.map(e => e.id).sort(), [23527,23528,23529]);
  assert.throws(() => lib.report('school/unknown'));
});

test('exact input keys, invalid lines, duplicate lines and notice roles', () => {
  assert.deepEqual(model.parse('https://doi.org/10.1000/ABC'+'\nDOI: 10.1000/abc\nPMID: 30439868\n' +
    'https://pubmed.ncbi.nlm.nih.gov/30439868/\n\nName only\n0\n10.123/xy\n'),
    {ids:['10.1000/abc','30439868'], invalid:[6,7,8], duplicates:2});
  assert.throws(() => model.parse(Array.from({length:5001}, (_,i) => i+1).join('\n')));
  assert.deepEqual(model.parse('doi: 30439868\nhttps://doi.org/30439868').invalid, [1,2]);
  assert.throws(() => list(''));
  assert.throws(() => list('123','123'));
  const {summary, items} = list('10.1017/cem.2017.354','28693650','10.1017/cem.2017.398','10.1000/no-hit-xyz');
  assert.equal(items[0].events[0].type, 'Reinstatement');
  assert.equal(summary.catalogRecords, 1);
  assert.equal(items[2].events.length, 0);
  assert.equal(items[2].noticeOnly[0].id, 12294);
  assert.equal(items[3].events.length, 0);
  const shared = list('10.1016/j.drugalcdep.2024.112428').items[0];
  assert.equal(shared.events[0].noticeDOI, shared.token);
  assert.equal(shared.events[0].date, '');
  assert.equal(shared.noticeOnly.length, 0);
});

test('held roles and scoped federal references are separate from editorial counts', () => {
  const r = list('10.1210/jc.2018-00389','10.1080/09273948.2016.1235713');
  assert.equal(r.summary.catalogRecords, 0);
  assert.equal(r.summary.heldRecords, 2);
  assert.equal(refs.excluded.length, 34);
  const x = list('10.1158/1940-6207.capr-14-0411','25623217');
  assert.equal(x.summary.federalDocuments, 2);
  assert.equal(x.items[0].references[0].pmid, '25623217');
  assert.ok(x.items[0].references[0].sources.every(s => s.url.startsWith('https://www.govinfo.gov/')));
  assert.equal(list('35652224').summary.federalDocuments, 0);
  assert.throws(() => model.build(fixed, {...network, edition:'private'}, refs));
});

test('one source per award key, exact NIH application pointers, no funding propagation', () => {
  assert.deepEqual([lib.grants,lib.recipients,lib.journals,lib.records],[6489,968,9023,75022]);
  assert.equal(lib.search('U54HD087011','grant').length, 7);
  const r = lib.report('grant/nih:9934527');
  assert.deepEqual(r.items.filter(x => x.events.length).map(x => x.token).sort(), ['30439868','30583852']);
  assert.ok(r.items.find(x => x.token === '30439868').events[0].replace);
  assert.deepEqual(list('30439868').items[0].awards.map(a => a.id), ['9934527']);
  assert.equal(lib.report('grant/ukri:MR/L012618/1').items.find(x => x.token === '10.1073/pnas.1518634113').events[0].type, 'Correction');
  assert.equal(lib.report('grant/eu:101069213').subject.recipient, 'recipient/eu:' +
    network.feeds.eu.grants.find(g => g.id === '101069213').orgId);
  const all = lib.search('','grant','nih').map(x => lib.report(x.key));
  const pairs = all.flatMap(r => r.items.map(x => r.subject.id + '/' + x.token));
  assert.equal(pairs.length, 12644);
  assert.equal(new Set(pairs).size, pairs.length);
  assert.equal(new Set(all.flatMap(r => r.items.map(x => x.token))).size, 12136);
});

test('diff by stable key, with no silent comparison between institutions', () => {
  const x = list('30439868','30583852','25623217');
  const prior = JSON.parse(JSON.stringify(x));
  prior.items[0].events[0].date = '';
  prior.items.pop();
  prior.items.push({key:'123'});
  const diff = model.compare(x,prior);
  assert.deepEqual([...diff.changes], [['30439868','Changed'],['25623217','Added']]);
  assert.deepEqual(diff.removed, ['123']);
  assert.equal(model.compare(x,x).changes.size, 0);
  assert.throws(() => model.compare(lib.report('school/I136199984'),x));
  assert.throws(() => model.compare(x,{}));
});

test('quick profiles withhold ambiguous article roles and handle unavailable metadata', () => {
  const {annotate, directory} = require('../docs/institutions.js');
  const [schools] = directory(fixed);
  const projection = require('../docs/portfolio-references.json');
  assert.deepEqual(projection.articles, refs.articles);
  assert.equal(Object.keys(projection.ori).length, 29);
  const enriched = model.build(fixed, network, projection);
  const hit = enriched.report('list',['30928388']).items[0].references[0];
  assert.equal(hit.ori.officeKey, 'R01NS090998');
  assert.equal(hit.ori.spelling, '10.1016/j.expneurol.2019.03.01');
  assert.ok(hit.ori.sources.every(url => url.startsWith('https://ori.hhs.gov/')));
  assert.deepEqual(projection.federal, refs.federal);
  assert.deepEqual(projection.excluded, refs.excluded);
  annotate(schools, projection);
  const events = schools.flatMap(s => s.records.flatMap(r => r.events));
  assert.deepEqual([...new Set(events.filter(e => e.held).map(e => e.id))].sort(), [19021,5234]);
  assert.ok(events.some(e => e.shared));
  assert.ok(events.some(e => !e.held && !e.date));
  annotate(schools, null);
  assert.ok(events.every(e => e.held && !e.notice && !e.pmid));
});
