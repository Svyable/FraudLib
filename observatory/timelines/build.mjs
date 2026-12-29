// SPDX-License-Identifier: 0BSD
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
import {study} from '../../docs/timelines/model.mjs'
const source=readFileSync('docs/observatory-data.gz')
const register=readFileSync('observatory/economics/references.json')
const digest=b=>createHash('sha256').update(b).digest('hex')
const raw=JSON.parse(gunzipSync(source))
const {histories,applications}=study(raw,JSON.parse(register).excluded)
const events=histories.flatMap(g=>g.events)
assert.equal(events.length,24890)
assert.equal(new Set(events.map(e=>e.id)).size,events.length)
assert.equal(histories.length,23884)
assert.equal(events.filter(e=>e.hold).length,1459)
assert.equal(histories.filter(g=>g.events.length>1).length,811)
assert.equal(histories.filter(g=>g.days!==null).length,782)
assert.equal(events.filter(e=>e.type==='Reinstatement').length,118)
for(const g of histories){
  if(g.days!==null)assert.ok(Number.isInteger(g.days)&&g.days>0&&!g.reason)
  for(const e of g.events){
    assert.equal(new Date(e.date).toISOString().slice(0,10),e.date)
    if(e.hold)assert.ok(g.events.length===1&&!e.pointers.length)
  }
}
for(const [type,count,median,year] of [['Correction',219,714,156],['Expression of concern',456,413,253]]){
  const a=histories.filter(g=>g.days!==null&&g.events.length===2&&g.events[0].type===type&&g.events[1].type==='Retraction').map(g=>g.days).sort((a,b)=>a-b)
  assert.equal(a.length,count)
  assert.equal((a[Math.floor((count-1)/2)]+a[Math.floor(count/2)])/2,median)
  assert.equal(a.filter(n=>n>=365).length,year)
}
const direct=events.flatMap(e=>e.pointers.map(p=>[e.id,p.application])).sort()
const audit=JSON.parse(readFileSync('docs/award-timing.json'))
assert.deepEqual(direct,audit.awards.map(a=>[a.record,a.application]).sort())
assert.equal(applications.length,126)
assert.equal(new Set(applications.map(a=>a.id)).size,126)
assert.equal(applications.filter(a=>!a.notice).length,2)
assert.equal(applications.reduce((s,a)=>s+a.usd,0),247615096)
assert.ok(applications.every(a=>Number.isSafeInteger(a.usd)))
// Adversarial cases for key propagation, missing dates and conflicting roles.
function test(rows,held=[]){
  return study({rows:rows.map(([doi,pid,nid='',date='2020-01-01',tags=[]],i)=>
    [i,'',doi,pid,'',nid,'Correction',date,[],[],tags]),works:[],nih:{wider:[],applications:[]}},held).histories
}
assert.equal(test([['a','1'],['','1'],['a','']]).length,1)
assert.equal(test([['a','1'],['b','1'],['a','']]).filter(g=>g.events[0].hold).length,3)
assert.equal(test([['a','1'],['a','2'],['','2']]).filter(g=>g.events[0].hold).length,3)
assert.equal(test([['a','1'],['a','1','1']]).length,2)
assert.equal(test([['a','1'],['','1']],[0]).length,2)
assert.equal(test([['a','1'],['a','1']])[0].days,null)
assert.equal(test([['a','1'],['a','1','','2020-02-01',['Date of Article and/or Notice Unknown']]])[0].days,null)
console.log('Notice history checks passed',histories.length,applications.length)
writeFileSync('docs/timelines/data.json',JSON.stringify({snapshot:'2026-12-29',sources:{observatory:digest(source),register:digest(register)},histories,applications}))
