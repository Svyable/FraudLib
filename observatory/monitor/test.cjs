// SPDX-License-Identifier: 0BSD
'use strict'
const {test}=require('node:test')
const assert=require('node:assert/strict')
const {compare,atom,eligible,exact,state}=require('./build.cjs')
const key='03vek6s52',url='https://example.org/?a=1&b=3'
const a={key,id:'1',label:'<earlier>',url}, b={...a,id:'2'}, c={...a,id:'3'}
const now='2026-12-29T12:00:00.000Z'
const prev={checked:'2026-12-28T12:00:00.000Z',records:[a,b],events:[]}
test('baseline, reordering and repeat checks never notify',()=>{
  assert.deepEqual(compare(null,[a],now),[])
  assert.deepEqual(compare(prev,[b,a],now),[])
  assert.throws(()=>compare(prev,[b,b],now))
  assert.deepEqual(compare(prev,[],now,new Set([key])),[])
})
test('identity-preserving corrections, removals, additions, expiry and XML escaping',()=>{
  const rows=[{...a,label:'Reinstatement'},c]
  const events=compare(prev,rows,now)
  assert.deepEqual(events.map(e=>e.type),['Record updated','No longer indexed','Added to index'])
  assert.equal(events[0].before.label,'<earlier>')
  assert.deepEqual(compare({records:rows,events},rows,now),events)
  assert.deepEqual(compare({records:rows,events},rows,'2027-04-10T00:00:00Z'),[])
  const xml=atom(key,events,now)
  assert.match(xml,/&lt;earlier&gt;/)
  assert.match(xml,/&amp;b=3/)
  assert.equal(xml.split('<entry>').length,4)
  assert.throws(()=>atom('../bad',events,now))
  assert.notEqual(state(null),state(0))
})
test('strict affiliation and direction checks',()=>{
  const w={id:'https://openalex.org/W4',doi:'https://doi.org/10.1234/a',ids:{pmid:'https://pubmed.ncbi.nlm.nih.gov/5/'},authorships:[{institutions:[{ror:'https://ror.org/'+key}]}]}
  const get=(ws,id='5')=>exact(ws,'10.1234/a',new Set([id]),new Set([key]))
  assert.deepEqual(get([w])[2],[key])
  assert(!get([w,w])&&!get([w],'9')&&!get([{...w,authorships:[]}]))
  const r=[1,'10.1234/a','5','10.1234/b','6','Correction']
  assert(eligible(r,new Set()))
  assert(!eligible(r,new Set(['1'])))
  r[3]=r[1]
  assert(!eligible(r,new Set()))
})
