// Recompute marginal integer summaries from joint modal histograms.
const assert=require('node:assert/strict')
const fits=require('./fits.json')
assert.equal(fits.length,100)
const totals=[0,0,0],sq=[0,0,0],modes={}
let ties=0,unstable=0,correct=0
for(const [index,f] of fits.entries()){
  assert.equal(f.id,index+1)
  const entries=Object.entries(f.counts)
  assert(entries.every(([k,v])=>/^\d{3}$/.test(k)&&Number.isInteger(v)&&v>0))
  assert.equal(entries.reduce((a,[,v])=>a+v,0),10000)
  const best=Math.max(...Object.values(f.counts))
  const winners=entries.filter(([,v])=>v===best).map(([k])=>k).sort()
  assert.equal(f.mode,winners[0])
  assert(f.counts[f.first]&&f.counts[f.last])
  if(winners.length>1) ties++
  if(f.first!==f.last) unstable++
  if(f.mode==='022') correct++
  modes[f.mode]=(modes[f.mode]||0)+1
  for(let i=0;i<3;i++){
    const x=Number(f.mode[i])
    totals[i]+=x
    sq[i]+=x*x
  }
}
const summary=totals.map((s,i)=>({sum:s,q:sq[i],mean:s/100,sd:Math.sqrt((100*sq[i]-s*s)/9900)}))
console.log(JSON.stringify({summary,ties,unstable,correct,modes}))
assert.deepEqual(totals,[90,187,99])
assert.deepEqual(sq,[130,361,145])
assert.deepEqual([ties,unstable,correct],[0,0,20])
assert.equal(fits.filter(f=>f.mode[0]!=='0').length,70)
