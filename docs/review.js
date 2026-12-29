// SPDX-License-Identifier: 0BSD
'use strict'
const el = id => document.getElementById(id)
const fmt = (x,d=0) => x.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})
const signed = x => (x>0?'+':'')+fmt(x,2)
let report
function show(d) {
  const c = [d.world,...d.countries].find(x=>x.country===el('place').value)
  const axis = el('axis').value
  const a = Review.strata(c,d.world,d.years,axis)
  const budget = el('slots').valueAsNumber
  const valid = el('slots').checkValidity() && Number.isSafeInteger(budget)
  const p = Review.allocate(a.data,valid ? budget : 0)
  el('save').disabled = !valid
  const scale = Math.max(c.count,a.expected,a.baseline)
  el('title').textContent = c.name+' · '+fmt(c.total)+' articles'
  el('bars').innerHTML = [['Worldwide rate × articles',a.baseline,'#789198'],
    ['At worldwide group rates',a.expected,'#38566c'],['Observed flags',c.count,'#137968']]
    .map(([label,x,color],i)=>`<div class="line"><span>${label}</span><b>${fmt(x,i===2?0:2)}</b></div>
    <div class="track"><i style="width:${100*x/scale}%;background:${color}"></i></div>`).join('')
  el('gap').innerHTML = `<strong>${signed(c.count-a.baseline)}</strong> flags vs overall rate
    <p>Group mix accounts for <b>${signed(a.mix)}</b> flags. The remaining difference within groups is <b>${signed(a.residual)}</b>.</p>
    <p>Observed rate <b>${fmt(10000*c.count/c.total,2)}</b> per 10,000 articles.</p>`
  el('plan').textContent = !valid ? 'Enter a whole number from 0 to 1,000,000' :
    !c.count ? 'No indexed flags to check' : !p.plan ? 'At least '+p.minimum+' slots needed' :
    fmt(p.used)+' checks across '+p.minimum+' groups'
  el('precision').textContent = !valid ? '' : !p.plan ?
    'One check is needed in every group containing flags for this design. Increase the budget or try the other grouping.' :
    !c.count ? 'No estimate is needed for this empty frame.' :
    `Worst-case standard error for the estimated total with matching notices is ${fmt(Math.sqrt(p.bound),2)} records. ${fmt(budget-p.used)} slots unused. This covers sampling variation only.`
  const rows = a.data.map((x,i)=>({...x,checks:valid && p.plan ? p.plan[i].k : null}))
    .sort((x,y)=>Math.abs(y.residual)-Math.abs(x.residual))
  const max = Math.max(1e-12,...rows.map(x=>Math.abs(x.residual)))
  el('group').textContent = axis==='year'?'Year':'Subfield'
  el('rows').replaceChildren()
  for(const x of rows){
    const tr=el('rows').insertRow()
    for(const v of [x.name,fmt(x.total),fmt(x.count),fmt(x.expected,2),signed(x.residual),x.checks??'—'])
      tr.insertCell().textContent=v
    const bar=document.createElement('span')
    bar.className='spark'
    const width=50*Math.abs(x.residual)/max
    bar.innerHTML=`<i style="width:${width}%;margin-left:${x.residual<0?50-width:50}%;background:${x.residual<0?'#137968':'#b96b22'}"></i>`
    tr.cells[4].prepend(bar)
  }
  report={source:'OpenAlex Medicine 2015–2020',measure:'Indexed retraction flags, overlapping affiliations. No inference of misconduct.',
    country:c.country,axis,budget,total:c.total,count:c.count,worldTotal:d.world.total,worldFlags:d.world.count,
    baseline:a.baseline,expected:a.expected,mix:a.mix,residual:a.residual,minimum:p.minimum,
    used:p.used??null,worstVariance:p.bound??null,rows,receipts:d.receipts}
}
async function start(){
  const res=await fetch('observatory-data.gz')
  if(!res.ok) throw Error('Missing snapshot')
  const d=(await new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).json()).global
  for(const c of [d.world,...d.countries.slice().sort((a,b)=>a.name.localeCompare(b.name))])
    el('place').add(new Option(c.name,c.country))
  el('place').value='US'
  for(const id of ['place','axis','slots']) el(id).oninput=()=>show(d)
  el('save').onclick=()=>{
    const link=document.createElement('a')
    link.download=`FraudLib-${report.country}-${report.axis}.json`
    link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1500)
  }
  show(d)
  el('desk').hidden=false
  el('status').textContent=''
}
start().catch(()=>{el('status').textContent='Cannot validate the snapshot. Reload over HTTPS in a browser with gzip stream support.'})
