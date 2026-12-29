// SPDX-License-Identifier: 0BSD
// The public board uses only the reviewed snapshot. Refreshes never adjudicate a case.
const caseRow=p=>review.rows.find(r=>r.pmid===p.pmid)
const reporter=code=>'https://reporter.nih.gov/quickSearch/'+code
const money=amount=>amount.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0})
const penn=30928388
function packetDetail(p){
 const r=caseRow(p)
 if(!r)return {}
 return {review:{...r,...review.groups[r.core],federalURL:pub(r.federal),
  status:'Correspondence and disposition unverified. Earlier material may have different scope.',
  funding:r.cores.map(core=>({core,url:reporter(core),projectRows:review.awards.filter(a=>a.core===core)})),
  costRule:'Deduplicate by NIH application ID across packets. These are project costs. Article-level spending and losses unknown.',
  dependencies:p.pmid===penn?review.dependencies.map(([a,n,y])=>({article:pub(a),retraction:pub(n),year:y})):[]}}
}
function outcomeHtml(p){
 const r=caseRow(p)
 if(!r)return ''
 const g=review.groups[r.core]
 const deps=p.pmid===penn?'<h3>Five source studies</h3>'+review.dependencies.map(([a,n,y])=>'<div>'+link(pub(a),a)+' → '+link(pub(n),'Retraction '+y)+'</div>').join('')+
 '<p>These are notices for source studies. The review has its own publication record.</p>':''
 const prior=r.earlier&&!p.prior?'<p>Earlier addendum · '+link(doi(r.earlier),r.earlier)+'</p>':''
 return '<p><b>'+esc(r.topic)+'</b><br>'+esc(r.journal)+' · '+r.year+'</p>'+prior+
 '<p>'+link(r.publisher,'Publisher')+' · '+link(pub(r.federal),'Federal record')+' · '+link('https://api.crossref.org/works/'+p.doi,'Crossref')+'</p>'+
 '<p>'+esc(r.check)+'</p>'+deps+'<details><summary>'+esc(g.name)+' · records to check</summary><p>'+esc(g.action)+'</p><p>'+esc(g.university)+'</p></details>'+
 '<details><summary>'+esc(g.agency)+' · funding trail</summary><p>'+esc(g.support)+'</p>'+
 (g.extraURL?link(g.extraURL,'Funding statement'):'')+
 '<p>'+r.cores.map(c=>link(reporter(c),c)).join(' · ')+'</p><p>'+esc(g.funder)+'</p></details>'
}
function drawLedger(rows){
 const box=byId('ledger')
 const selected=rows.map(caseRow).filter(Boolean)
 box.hidden=!selected.length
 if(!selected.length)return
 const codes=[...new Set(selected.flatMap(r=>r.cores))]
 box.innerHTML='<h2>NIH projects in these checks</h2><p>Each fiscal-year entry appears once per application. A project can support many papers. The amounts cannot be assigned to a paper or treated as financial loss.</p>'+
 codes.map(c=>{
  const hits=selected.filter(r=>r.cores.includes(c)).length
  const costs=review.awards.filter(a=>a.core===c)
  const label=costs.length?costs.map(a=>a.fy+' · '+money(a.usd)).join(' / '):'Amount pending verification'
  return '<details><summary>'+esc(c)+' · '+hits+' linked '+(hits===1?'paper':'papers')+'</summary><p>'+esc(label)+'</p>'+
  costs.map(a=>'<div>'+link('https://reporter.nih.gov/project-details/'+a.id,a.number)+' · '+a.org+' · notice '+a.notice+' · FY '+a.fy+' · '+money(a.usd)+'</div>').join('')+
  '<p>'+link(reporter(c),'NIH project history')+'</p></details>'
 }).join('')+'<small>'+esc(review.window)+'</small>'
}
