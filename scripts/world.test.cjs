// SPDX-License-Identifier: 0BSD
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const z = require('node:zlib');
const model = require('../docs/world-model');
const read = file => JSON.parse(z.gunzipSync(fs.readFileSync('docs/' + file + '.gz')));
const id = '0000-0001-6566-5060', other = '0000-0002-1431-7581', article = '10.7554/elife.64719';

test('a check digit cannot authenticate a different author slot', () => {
  assert.equal(model.orcid('https://orcid.org/' + id), id);
  assert.equal(model.orcid(id.slice(0,-1) + '1'), '');
  const work = {DOI:article,author:[{ORCID:id},{ORCID:other,'authenticated-orcid':true}]};
  assert.equal(model.crossref(work,article,id).authenticated, false);
  assert.equal(model.crossref(work,article,other).position, 2);
  work.author[0]['authenticated-orcid'] = 'true';
  assert.equal(model.crossref(work,article,id).authenticated, false);
  assert.throws(() => model.crossref(work,'10.1111/different',id));
  assert.throws(() => model.crossref({...work,author:[...work.author,{ORCID:id}]}, article,id));
  assert.equal(model.crossref({DOI:article},article,id), undefined);
});

test('all publisher positions have a well-formed identifier and an exact DOI', () => {
  const examples = require('../docs/publisher-checks.json');
  const slots = examples.flatMap(p => p.slots);
  assert.deepEqual(examples.map(e => e.slots.length), [8,49]);
  assert.equal(new Set(slots.map(s => s[1])).size,55);
  assert.ok(slots.every(s => model.orcid(s[1]) === s[1]));
  assert.equal(slots.flatMap(s=>s[2]).length,49);
  assert.ok(slots.some(s => s[2].length === 0));
});

test('both institution identifiers must match one direct authorship', () => {
  const ror = '03vek6s52', inst = 'I136199984', url = 'https://openalex.org/';
  const direct = {id:url + inst,ror:'https://ror.org/' + ror};
  assert.equal(model.verifyOrg(direct,ror),inst);
  assert.throws(()=>model.verifyOrg(direct,'00za53h95'));
  const work = {id:url + 'W1', is_retracted:true, authorships:[{institutions:[{...direct, ror:null}, {...direct,id:url+'I2'}]}]};
  assert.equal(model.direct([work],ror,inst).length,0);
  work.authorships.push({institutions:[direct]});
  assert.equal(model.direct([work,work],ror,inst).length,1);
  assert.equal(model.direct([{...work,is_retracted:false}],ror,inst).length,0);
});

test('world projection has unique RORs, exact fixed links and no held events', () => {
  const registry = read('organizations'), sample = read('world-links');
  const ids = new Set(registry.records.map(r=>r[0]));
  assert.equal(ids.size,153858);
  assert.equal(registry.records.length,ids.size);
  assert.equal(Object.keys(registry.countries).length,232);
  assert.equal(registry.records.filter(x=>x[3] === 'active').length,149903);
  assert.equal(Object.keys(registry.schools).length,1420);
  const fixed = read('observatory-data');
  for (const s of fixed.schools) assert.deepEqual(registry.schools[model.ror(s.ror)],[s.id,s.name,s.total,s.count]);
  const excluded = new Set(require('../observatory/economics/references.json').excluded);
  assert.ok(sample.rows.length > 1000 && sample.total >= sample.rows.length);
  assert.equal(new Set(sample.rows.map(x=>x[0])).size,sample.rows.length);
  const places = new Set(), history = read('indexed-roles'), changed = new Set();
  for (const [doi,w,locations,events,pmid] of sample.rows) {
    assert.ok(doi && /^W\d+$/.test(w) && locations.length && events.length);
    for (const p of locations) { assert.ok(ids.has(p)); places.add(p) }
    for (const [rid,type,,nd,,p,np] of events) {
      assert.ok(!excluded.has(rid) && nd && nd !== doi && (!p || p !== np));
      if (p && pmid) assert.equal(p,pmid);
      for (const id of [p,np].filter(Boolean)) {
        assert.equal(history.samples[id].length, history.frames.length);
        if (new Set(history.samples[id]).size > 1) for (const location of locations) changed.add(location);
      }
      if (['Retraction','Expression of concern'].includes(type)) {
        const mask = type === 'Retraction' ? 1 : 16;
        assert.ok(p && np && (history.samples[p][1] & mask) && (history.samples[np][1] & (mask<<1)));
      }
    }
  }
  const latest = read('article-changes'), first = read('editorial-changes').intervals[0];
  assert.equal(latest.start,first.start);
  assert.equal(latest.end,first.end);
  const targets = new Map(first.changes.filter(([,b,a,,now])=>now && (a & ~b & 21) && !((a|b) & 170))
    .map(([p,b,a])=>[p,[b,a]]));
  assert.equal(latest.eligible,targets.size);
  assert.equal(latest.rows.length,new Set(latest.rows.map(r=>r[0])).size);
  const gains = new Set();
  for (const [p,doi,w,rs,b,a] of latest.rows) {
    assert.deepEqual([b,a],targets.get(p));
    assert.ok(/^W\d+$/.test(w) && (!doi || /^10\.\d+\/\S+$/.test(doi)) && rs.length);
    for (const r of rs) { assert.ok(ids.has(r)); gains.add(r) }
  }
  const linked = new Set(latest.rows.map(r=>r[0]));
  for (const [p,b,a] of first.changes) {
    const held = Boolean(latest.withheld[p]);
    assert.equal(Number(held)+Number(linked.has(p)), Number(Boolean(a & ~b & 21)));
  }
  const all = new Set([...places,...gains]);
  const countryCount = keys => new Set(registry.records.filter(r=>keys.has(r[0])).flatMap(r=>r[2].map(x=>x[0]))).size;
  console.log('New-label sample',latest.rows.length,'of',targets.size,'PMIDs, by role',
    [1,4,16].map(bit=>latest.rows.filter(row=>row[5] & ~row[4] & bit).length),
    gains.size,'RORs across',countryCount(gains),'geographies. Union',all.size,'across',countryCount(all),
    'geographies. Failed requests',latest.failed);
  const outside = [...places].filter(p=>!registry.schools[p]).length;
  const countries = new Set(registry.records.filter(x=>places.has(x[0])).flatMap(x=>x[2].map(p=>p[0])));
  console.log('Affiliations with a changed PubMed state', changed.size);
  console.log('Worldwide sample', places.size, 'ROR IDs,', countries.size, 'locations,', outside, 'beyond medical panel,',
    sample.rows.length, 'works,', sample.failed, 'unavailable batches');
});

test('eight directional ledgers reconcile, duplicate and reversed records fail', () => {
  const release = read('editorial-changes');
  for (const step of release.intervals) assert.ok(model.verifyInterval(step));
  const pinned = release.intervals[0];
  assert.equal(pinned.changes.length,412);
  assert.deepEqual(pinned.totals[2],[357914,358066,357914,152,0]);
  assert.equal(pinned.population,41613212);
  const one = pinned.changes[0];
  pinned.changes.push(one);
  assert.equal(model.verifyInterval(pinned),false);
  pinned.changes.pop();
  [one[1],one[2]] = [one[2],one[1]];
  assert.equal(model.verifyInterval(pinned),false);
});
