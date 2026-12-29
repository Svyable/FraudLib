// SPDX-License-Identifier: 0BSD
'use strict'
const byId=id=>document.getElementById(id)
const {papers,cases}=evidence
const sources=p=>p.sources.map(i=>cases[i-1])
const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const link=(url,label)=>'<a href="'+esc(url)+'">'+esc(label)+' ↗</a>'
const pub=id=>'https://pubmed.ncbi.nlm.nih.gov/'+id+'/'
const doi=d=>'https://doi.org/'+encodeURI(d)
const isRemoval=([k])=>['Retraction','Withdrawal'].includes(k)
const queues=[
 ['Check retractions and withdrawals',p=>p.notices.some(isRemoval)],
 ['Find outcome evidence',p=>!p.notices.length],
 ['Check correction or editorial scope',p=>p.notices.some(n=>!isRemoval(n))],
 ['Reconcile citation spelling',p=>p.raw]
].sort((a,b)=>papers.filter(b[1]).length-papers.filter(a[1]).length)
const roles=[
 'Match local output records by DOI and version. Ask an independent reviewer to compare the journal response with the ORI action and record any later amendment.',
 'Read the original decision and verify its scope and effective dates. Separately reconcile any award against the actual award file and article acknowledgments. Record exclusions and disputes.',
 'Verify the original article and linked notices. Compare affected figures or claims with the decision. Check reciprocal links and document any correction, reinstatement or unresolved difference.'
]
const fields=['Reviewer','Review date','Publisher URL and version','Scope compared','Contrary evidence','Outcome','Second reviewer','Next check']
const total=papers.flatMap(p=>p.notices)
const segments=[papers.filter(queues.find(q=>q[0].startsWith('Check retractions'))[1]).length,papers.filter(p=>p.notices.length&&!p.notices.some(isRemoval)).length,papers.filter(p=>!p.notices.length).length]
byId('metrics').innerHTML=[[cases.length,'ORI summaries'],[papers.length,'Papers traced'],[total.length,'Linked notices'],[segments[2],'Outcomes to check']].map(([v,k])=>'<div><strong>'+v+'</strong>'+k+'</div>').join('')
byId('band').innerHTML=segments.map((n,i)=>'<span style="flex:'+n+';background:'+['#87e1c3','#95bfe9','#ffc57d'][i]+'"></span>').join('')
byId('legend').textContent=segments[0]+' papers with retraction or withdrawal · '+segments[1]+' with other notices only · '+segments[2]+' without a matched outcome in this review'
let mode=queues.findIndex(q=>q[0]==='Find outcome evidence')
const buttons=queues.map(([label,test],i)=>{
 const b=document.createElement('button')
 b.innerHTML=esc(label)+'<b>'+papers.filter(test).length+'</b>'
 b.onclick=()=>choose(i)
 byId('queues').append(b)
 return b
})
function choose(i){mode=i;draw()}
byId('all').onclick=()=>choose(-1)
byId('directory').onclick=()=>choose(-2)
function sourceCard(c){
 const grants=c.tokens.filter(t=>!t.startsWith('10.'))
 return '<article><small>'+esc(c.year)+' · ORI closure group</small><h2>'+link(c.source,c.key)+'</h2><p>'+c.tokens.length+' distinct reference strings</p><details><summary>Show literal source inventory</summary><p>Funding-shaped tokens include applications and partial codes. Treat each as a lookup key only.</p><code>'+esc(grants.join(' · ')||'None captured')+'</code><p>DOI strings include notices and possible errors.</p><code>'+esc(c.tokens.filter(t=>t.startsWith('10.')).join(' · ')||'None captured')+'</code></details></article>'
}
function paperCard(p){
 const missing=!p.notices.length
 const notes=p.notices.map(([kind,id])=>link(pub(id),kind+' · '+id)).join('<br>')
 return '<article class="'+(missing?'pending':'')+'"><small>'+esc(p.context)+'</small><h2>'+link(pub(p.pmid),'PMID '+p.pmid)+'</h2>'+
 link(doi(p.doi),p.doi)+'<p>'+sources(p).map(c=>link(c.source,c.key+' · '+c.year)).join(' / ')+'</p>'+
 outcomeHtml(p)+
 (p.raw?'<p><b>'+p.role+' DOI check</b><br>ORI <code>'+esc(p.raw)+'</code><br>PubMed '+link(doi(p.repair),p.repair)+'</p>':'')+
 (p.prior?'<p>Earlier editorial material · '+link(doi(p.prior),p.prior)+'</p>':'')+
 '<p>'+(notes||'<b>Outcome unverified</b> · Check publisher history and correspondence.')+'</p>'+
 '<details><summary>Review steps</summary><ol>'+steps(p).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol></details></article>'
}
function steps(p){
 return [roles[byId('role').selectedIndex],p.raw?'Match journal, pagination and title before changing a DOI. Preserve both spellings.':'Confirm article identity and notice direction.',
 p.notices.length?'Read the linked notice. Record its scope and date independently of the ORI action.':'Check publisher updates and archival records. Keep unresolved where evidence is unavailable.',
 'Record contrary evidence and obtain second review before any external use.']
}
function draw(){
 const dir=mode===-2
 const q=byId('query').value.trim().toLowerCase()
 const rows=(dir?cases:papers).filter(x=>mode<0||queues[mode][1](x)).filter(x=>JSON.stringify(dir?x:[x,...sources(x).map(c=>[c.key,c.tokens]),caseRow(x),review.groups[caseRow(x)?.core]?.name]).toLowerCase().includes(q))
 buttons.forEach((b,i)=>b.setAttribute('aria-pressed',mode===i))
 byId('all').setAttribute('aria-pressed',mode===-1)
 byId('directory').setAttribute('aria-pressed',dir)
 byId('status').textContent=rows.length+(dir?' summaries · source order':' papers · '+(mode===-1?'All papers':queues[mode][0]))
 byId('task').textContent=dir?'Source tokens are leads for manual lookup. No award-to-paper link is inferred.':roles[byId('role').selectedIndex]
 byId('records').innerHTML=rows.map(dir?sourceCard:paperCard).join('')||'No matches. Clear the search or change queue.'
 drawLedger(dir?[]:rows)
 byId('download').disabled=!rows.length
 byId('download').onclick=()=>{
  const packet={asOf:evidence.asOf,index:evidence.index,selection:byId('status').textContent,reviewFor:byId('role').value,
   scope:'Public source worksheet. No finding by FraudLib. Check current terms and amendments. Source tokens do not establish funding, responsibility, compliance, or loss.',
   records:dir?rows:rows.map(p=>({...p,...packetDetail(p),ori:sources(p).map(c=>c.source),article:pub(p.pmid),publisher:doi(p.doi),noticeURLs:p.notices.map(n=>pub(n[1])),steps:steps(p),worksheet:Object.fromEntries(fields.map(f=>[f,'']))}))}
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(packet,null,2)],{type:'application/json'}))
  a.download='FraudLib-action-review.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }
}
byId('chain').innerHTML=[...review.dependencies].sort((a,b)=>a[2]-b[2]).map(([id,n,y])=>
 '<div><small>'+y+' · RETRACTION</small>'+link(pub(id),'Study '+id)+link(pub(n),'Notice '+n)+'</div>').join('')
byId('query').oninput=byId('role').onchange=draw
draw()

for(const button of document.querySelectorAll('[data-office]')){
 button.onclick=()=>{
  byId('query').value=button.dataset.office
  choose(queues.findIndex(q=>q[0]==='Find outcome evidence'))
  byId('status').scrollIntoView({block:'start'})
 }
}
