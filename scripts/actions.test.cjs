// SPDX-License-Identifier: 0BSD
const assert=require('node:assert/strict')
const {cases,papers}=require('../docs/actions-data')
const unique=xs=>new Set(xs).size
assert.equal(unique(cases.map(x=>x.source)),28)
const tokens=cases.flatMap(c=>c.tokens.map(t=>t.toLowerCase()))
assert.deepEqual([tokens.length,unique(tokens),unique(tokens.filter(t=>t.startsWith('10.')))],[368,314,110])
assert.equal(unique(papers.map(p=>p.doi)),29)
const notices=papers.flatMap(p=>p.notices.map(n=>n[1]))
assert.equal(unique([...notices,...papers.map(p=>p.pmid)]),52)
assert.equal(papers.filter(p=>!p.notices.length).length,8)
assert.equal(papers.filter(p=>p.raw).length,5)
for(const c of cases)assert.match(c.source,/^https:\/\/ori\.hhs\.gov\//)
for(const p of papers)for(const id of p.sources){
 const c=cases[id-1]
 assert.equal(c.key,'ORI-'+String(id).padStart(2,'0'))
 assert.ok(c.tokens.includes(p.raw?.split(' ')[0]||p.doi))
 if(p.prior)assert.ok(c.tokens.includes(p.prior))
}
assert.deepEqual(papers.find(p=>p.pmid===27780825).notices,[['Editor’s note',42219997]])
console.log('Evidence inventory and article roles passed')

require('./institutions.test.cjs')
