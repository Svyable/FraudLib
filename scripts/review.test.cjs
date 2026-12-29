// SPDX-License-Identifier: 0BSD
const test = require('node:test')
const assert = require('node:assert/strict')
const {strata,allocate,variance} = require('../docs/review-model.js')
const d = JSON.parse(require('node:zlib').gunzipSync(require('node:fs').readFileSync(
  require('node:path').join(__dirname,'../docs/observatory-data.gz')))).global

test('both margins reconcile independently for every code and world',()=>{
  assert.equal(d.countries.length,220)
  for(const c of [...d.countries,d.world]) for(const axis of ['field','year']){
    const a=strata(c,d.world,d.years,axis)
    assert.ok(Math.abs(a.baseline+a.mix+a.residual-c.count)<1e-8)
    assert.ok(Math.abs(a.data.reduce((s,x)=>s+x.residual,0)-a.residual)<1e-8)
    const p=allocate(a.data,c.count)
    assert.equal(p.bound,0)
    assert.equal(p.used,c.count)
  }
  assert.throws(()=>strata({...d.world,total:1},d.world,d.years,'field'))
  assert.throws(()=>allocate([],0.5))
})
test('greedy matches exhaustive feasible designs including ties, zero and census',()=>{
  for(let a=0;a<=6;a++) for(let b=0;b<=6;b++) for(let c=0;c<=6;c++){
    const data=[a,b,c].map(count=>({count}))
    const opt=Array(a+b+c+1).fill(Infinity)
    for(let i=+!!a;i<=a;i++) for(let j=+!!b;j<=b;j++) for(let k=+!!c;k<=c;k++){
      opt[i+j+k]=Math.min(opt[i+j+k],variance(a,i)+variance(b,j)+variance(c,k))
    }
    opt.forEach((v,m)=>{
      const p=allocate(data,m)
      if(!isFinite(v)) assert.equal(p.plan,null)
      else {assert.equal(p.used,m);assert.ok(Math.abs(p.bound-v)<1e-10)}
    })
  }
  assert.equal(variance(3,1),2)
  assert.equal(allocate([{count:3}],20).used,3)
})
