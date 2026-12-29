// SPDX-License-Identifier: 0BSD
const {test} = require('node:test')
const assert = require('node:assert/strict')
const {inventory,allocate} = require('../docs/pooling')
const data = JSON.parse(require('node:zlib').gunzipSync(require('node:fs').readFileSync('docs/observatory-data.gz')))
test('reconcile pooled and local queues', () => {
  const rows = inventory(data)
  const p = allocate(rows,{minutes:30,setup:0,border:0,slots:10000})
  assert.deepEqual([rows.length,p.links,p.shared.length,p.saved,rows.filter(w=>w.groups>1).length],
    [2784,4268,880,1484*30,356])
  let total = 0
  for (const g of new Set(data.schools.map(s=>s.group))) {
    const local = inventory(data,g)
    assert.ok(local.every(w=>w.groups===1))
    total += local.reduce((a,w)=>a+w.extra+1,0)
  }
  assert.equal(total,p.links)
  const s = data.schools[0]
  for (const schools of [[s,s],[{...s,works:[1,1],count:2}],[{...s,works:[-1],count:1}]])
    assert.throws(()=>inventory({...data,schools}))
})
test('exhaust all subsets for 625 four-work frames at every capacity', () => {
  for (let code=0;code<625;code++) {
    const rows = Array.from({length:4},(_,i)=>{
      const [extra,groups] = [[0,1],[1,1],[1,2],[2,2],[3,1]][Math.floor(code/5**i)%5]
      return {id:'W'+i,extra,groups}
    })
    const costs = Array.from({length:16},(_,mask)=>{
      let time=0,used=0
      rows.forEach((w,i)=>{
        if (mask & (1<<i)) { used++; time+=30+15+15*(w.groups-1) }
        else time+=30*(1+w.extra)
      })
      return {time,used}
    })
    const best=k=>Math.min(...costs.filter(c=>c.used<=k).map(c=>c.time))
    for (let slots=0;slots<=4;slots++) {
      const p=allocate(rows,{minutes:30,setup:15,border:15,slots})
      assert.equal(p.links*30-p.saved,best(slots))
      assert.equal(p.next,best(slots)-best(slots+1))
      assert.equal(p.selected.reduce((a,w)=>a+w.gain,0),p.saved)
    }
  }
})
