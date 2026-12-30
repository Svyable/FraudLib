// SPDX-License-Identifier: 0BSD
const test = require('node:test')
const assert = require('node:assert/strict')
const {gunzipSync} = require('node:zlib')
const {readFileSync} = require('node:fs')
const {rows,select,summarize} = require('../docs/exposure.js')
const keys = ['ukri','cihr','eu','nhmrc','nih','snsf','kaken']
const original = '10.1234/abc'
const event = (i,t,d=original,pmid='1')=>[i,d,pmid,'10.1234/notice'+i,'',t,'2024-12-29',[],[],[]]
function fixture(){
  const feeds = Object.fromEntries(keys.map(k=>[k,{grants:[]}]))
  feeds.rw = {rows:[event(1,'Retraction'),event(2,'Reinstatement'),event(3,'Correction','10.1234/b','')]}
  const award = {id:'7',amount:'101.03',currency:'EUR',org:'École',papers:[
    {doi:'10.1234/ABC',pmid:'1'},{doi:'10.1234/b'},{doi:'10.1234/notice1'}]}
  feeds.eu.grants.push(award)
  feeds.nih.grants.push({...award,currency:'USD',amount:'3.20'})
  return {feeds,edition:'public',version:2}
}
test('deduplicate whole budgets by scoped award, retain all events and separate currencies',()=>{
  const rs=rows(fixture())
  assert.equal(rs.length,6)
  assert.deepEqual(summarize(rs),{awards:2,papers:2,notices:3,conflicts:0,totals:{
    eu:{currency:'EUR',awards:1,amount:'101.03'},nih:{currency:'USD',awards:1,amount:'3.20'}}})
  const selected=select(rs,'eu','Retraction','concordant','ecole')
  assert.deepEqual(selected.map(r=>r.type),['Reinstatement','Retraction'])
  assert.equal(select(rs,'eu','Retraction','','10.1234/b').length,0)
  assert.equal(select(rs,'nih','','index').length,1)
})
test('exclude contradictory PMIDs, never rely on uncertain dates or notice-side DOIs',()=>{
  const db=fixture()
  db.feeds.rw.rows[0][2]='2'
  db.feeds.rw.rows[1][9]=['Date of Article and/or Notice Unknown']
  const rs=rows(db)
  assert.equal(rs.find(x=>x.eventId===2).date,null)
  assert.equal(summarize(rs).conflicts,2)
  assert.equal(summarize(rs.filter(x=>x.tier==='conflict')).awards,0)
  assert(!rs.some(x=>x.doi.includes('notice')))
})
test('source review is bound to an exact tuple, including event type',()=>{
  const db=fixture()
  const d='10.1038/s41467-022-34704-9'
  const g=db.feeds.eu.grants[0]
  g.id='101069213'
  g.papers=[{doi:d}]
  const e=event(70927,'Retraction',d)
  e[3]='10.1038/s41467-026-73429-x'
  db.feeds.rw.rows=[e]
  assert.equal(rows(db)[0].tier,'reviewed')
  e[5]='Reinstatement'
  assert.equal(rows(db)[0].tier,'index')
})
test('fail closed on duplicate notices, duplicate awards, invalid currency and private input',()=>{
  for(const change of [
    d=>d.feeds.rw.rows.push(d.feeds.rw.rows[0]),
    d=>d.feeds.eu.grants.push(d.feeds.eu.grants[0]),
    d=>d.feeds.eu.grants[0].currency='USD',
    d=>d.edition='private'
  ]){
    const db=fixture()
    change(db)
    assert.throws(()=>rows(db))
  }
})
test('audit every event link against the seven deployed feeds, including zero-match sources',()=>{
  const db=JSON.parse(gunzipSync(readFileSync(__dirname+'/../docs/network.gz')))
  const all=rows(db)
  const expected = new Map()
  for(const [id,d] of db.feeds.rw.rows){
    if(!d)continue
    if(!expected.has(d))expected.set(d,[])
    expected.get(d).push(id)
  }
  const join = []
  for(const k of keys){
    const grants=db.feeds[k].grants
    assert(grants.length>0)
    for(const g of grants)for(const p of g.papers)for(const id of expected.get(p.doi)||[])
      join.push(JSON.stringify([k,String(g.id),p.doi,id]))
  }
  assert.deepEqual(all.map(r=>JSON.stringify([r.feed,r.grant,r.doi,r.eventId])).sort(),join.sort())
  const totals=summarize(all)
  for(const k of keys){
    const ids=new Set(all.filter(r=>r.feed===k && r.tier!=='conflict').map(r=>r.grant))
    const amount=db.feeds[k].grants.filter(g=>ids.has(String(g.id)))
      .reduce((s,g)=>s+BigInt(g.amount.replace('.','')),0n)
    assert.equal(BigInt((totals.totals[k]?.amount||'0').replace('.','')),amount)
  }
  console.log('Funding histories',totals,'source reviewed',all.filter(r=>r.tier==='reviewed').length)
})
