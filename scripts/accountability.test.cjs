// SPDX-License-Identifier: 0BSD
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {gunzipSync} = require('node:zlib');
const A = require('../docs/accountability.js');
const load = name => JSON.parse(gunzipSync(fs.readFileSync(__dirname+'/../docs/'+name+'.gz')));
const registry = load('organizations'), catalog = load('world-links');
const dates = JSON.parse(fs.readFileSync(__dirname+'/../docs/accountability.json'));
const profiles = A.profiles({registry,catalog,dates});
const records = profiles.flatMap(x=>x.records);
const notices = records.filter(r=>r.doi);
const docs = profiles.filter(x=>x.records.some(r=>r.text));
assert.equal(docs.length,3);
for (const [id,pattern] of [['00py81415',/Duke University/i],['00f54p054',/Stanford University/i],['056d84691',/Karolinska Institut/i]]) {
  const r = registry.records.find(x=>x[0]===id);
  assert.ok([r[1],...r[5]].some(name=>pattern.test(name)));
}
assert.equal(new Set(notices.map(r=>r.id)).size, catalog.rows.reduce((n,r)=>n+r[3].length,0));
assert.equal(notices.length,catalog.rows.reduce((n,r)=>n+new Set(r[2]).size*r[3].length,0));
const keys = A.monitor({registry,catalog,dates});
for (const p of keys) {
  assert.equal(new Set(p.records.map(r=>r.id)).size,p.records.length);
  assert.ok(p.records.every(r=>r.label && /^https:\/\//.test(r.url)));
}
assert.throws(()=>A.profiles({registry,catalog,dates:{revision:'other'}}));
assert.deepEqual(A.lag('2024-02-28','2024-03-01'),[2,2]);
assert.deepEqual(A.lag('2024','2024-02-01'),[0,31]);
assert.deepEqual(A.lag('2024','2025-01-01'),[1,366]);
assert.deepEqual(A.lag('2024-01-01','2024-01-01'),[0,0]);
for (const d of ['2023-02-29','2024-12-31','2025','',null]) assert.equal(A.lag(d,'2024-01-01'),null);
const rec = {kind:'Correction',doi:'10.1/a',published:'2020-01-01',when:'2020-01-04'};
const stats = A.summarize([rec,{...rec,when:'2020-01-05'},{...rec,when:''},
  {...rec,kind:'Reinstatement'},{kind:'Plan',text:'intent'},{kind:'Reported measure',text:'update'}]);
assert.deepEqual(stats,{notices:4,works:1,reinstated:1,dual:0,disclosures:2,implemented:1,
  corrections:3,timed:2,median:[3.5,3.5]});
assert.equal(A.summarize([]).median,null);
const totals = A.summarize([...new Map(notices.map(r=>[r.id,r])).values()]);
assert.ok(totals.timed>0);
console.log('Accountability profiles',profiles.length,'and unique event coverage',totals);
