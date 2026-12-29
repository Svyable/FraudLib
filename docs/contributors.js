'use strict'
const roles = {
 reported:['Named reports','A publisher explicitly thanked a person for raising a concern. This does not establish priority.'],
 discovery:['Original discovery','The primary account identifies who made the initial observation. A survey counts once.'],
 reproduction:['Independent reproduction','A second analysis reproduced an observation from source material. It did not repeat the biological experiment.'],
 correction:['Published correction','A notice confirms a change to the record and identifies the contributor.'],
 resolution:['Documented exoneration','A review explicitly cleared the concern. A negative scan or absence of action cannot earn credit.'],
 preservation:['Evidence preservation','Versioned receipts record retrieval locations and digests for later verification.'],
 reviewed:['Documented review','A source identifies who checked the concern. Multiple works may belong to one investigation.'],
 community:['Community reports','Collective acknowledgments stay with the community. No identities are inferred.']
}
function tally(data,role) {
 const revoked = new Set(data.withdrawals.map(x=>JSON.stringify([x.role,x.by,x.work])))
 const groups = new Map()
 for(const r of data.items) {
  if(r.role!==role || revoked.has(JSON.stringify([role,r.by,r.work])))continue
  if(!groups.has(r.by))groups.set(r.by,new Map())
  const works=groups.get(r.by)
  if(!works.has(r.work))works.set(r.work,new Map())
  works.get(r.work).set(r.url,r)
 }
 return Array.from(groups,([name,works])=>({name,works})).sort((a,b)=>b.works.size-a.works.size||a.name.localeCompare(b.name,'en'))
}
// BioFors pair availability is not random sampling. These are sharp
// identification bounds conditional on precision/recall being defined,
// with no information about any missing pair's truth or prediction.
const countKeys=['TP','FP','FN','TN','missing']
function safeSum(values){
 if(values.some(v=>!Number.isSafeInteger(v)||v<0))throw Error('Invalid benchmark counts')
 const n=values.reduce((a,b)=>a+b,0)
 if(!Number.isSafeInteger(n))throw Error('Benchmark count overflow')
 return n
}
function fraction(num,den){return den===0?null:{num,den}}
function metricBounds(tp,errors,missing){
 const observedDen=safeSum([tp,errors]), fullDen=safeSum([observedDen,missing])
 return {
  observed:fraction(tp,observedDen),
  lower:fraction(tp,fullDen),
  upper:fraction(safeSum([tp,missing]),fullDen),
  // When no observed denominator exists, some completions leave
  // the metric undefined even if its conditional interval is [0,1].
  mayBeUndefined:observedDen===0,
 }
}
function summarizeBenchmark(benchmark){
 if(!benchmark||typeof benchmark!=='object'||Array.isArray(benchmark)||!Object.hasOwn(benchmark,'All'))
  throw Error('Missing benchmark aggregate')
 const entries=Object.entries(benchmark)
 const categories=entries.filter(([name])=>name!=='All')
 if(!categories.length)throw Error('Missing benchmark categories')
 for(const [name,row] of entries){
  if(!name||!row||typeof row!=='object'||Array.isArray(row)||countKeys.some(k=>!Object.hasOwn(row,k)||!Number.isSafeInteger(row[k])||row[k]<0))
   throw Error('Invalid benchmark counts')
  safeSum(countKeys.map(k=>row[k]))
 }
 for(const k of countKeys)
  if(safeSum(categories.map(([,row])=>row[k]))!==benchmark.All[k])throw Error('Benchmark categories do not reconcile')
 const summary=([name,row])=>{
  const observed=safeSum([row.TP,row.FP,row.FN,row.TN]), total=safeSum([observed,row.missing])
  return {...row,name,observed,total,coverage:fraction(observed,total),missingFraction:fraction(row.missing,total),
   precision:metricBounds(row.TP,row.FP,row.missing),recall:metricBounds(row.TP,row.FN,row.missing)}
 }
 return [summary(['All',benchmark.All]),...categories.map(summary)]
}
function percent(r){return r===null?'Unavailable':(100*r.num/r.den).toFixed(2)+'%'}
function boundPercent(r,upper){
 if(r===null)return 'Unavailable'
 const den=BigInt(r.den), units=BigInt(r.num)*10000n
 const rounded=(units+(upper?den-1n:0n))/den
 return String(rounded/100n)+'.'+String(rounded%100n).padStart(2,'0')+'%'
}
function interval(metric){
 if(metric.lower===null)return 'Unavailable (denominator zero in every completion)'
 const bounds=boundPercent(metric.lower,false)+'–'+boundPercent(metric.upper,true)
 return bounds+(metric.mayBeUndefined?' (if defined; some completions undefined)':'')
}
if(typeof module!=='undefined')module.exports={roles,tally,summarizeBenchmark,metricBounds,boundPercent,percent,interval}
if(typeof document!=='undefined'){
 const $=id=>document.getElementById(id),root=$('main')
 const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
 const fmt=n=>n.toLocaleString('en-US')
 const link=(u,t)=>/^https:\/\//.test(u)?'<a rel="noopener noreferrer" target="_blank" href="'+esc(u)+'">'+esc(t)+' ↗</a>':esc(t)
 const doi=k=>link('https://doi.org/'+k,k)
 let data, role='reported', coverage
 function board(){
  const list=tally(data,role)
  root.innerHTML='<div class="label">Separate leaderboards · selected sources</div><div class=grid>'+Object.keys(roles).map(k=>'<button data-role="'+k+'" aria-pressed="'+(k===role)+'"><strong>'+tally(data,k).reduce((s,x)=>s+x.works.size,0)+'</strong>'+roles[k][0]+'</button>').join('')+'</div><h2>'+roles[role][0]+'</h2><p>'+roles[role][1]+'</p><div class="row muted"><span>Rank · contributor</span><span>Distinct works credited</span></div>'+
  list.map(row=>{
   const n=row.works.size,rank=list.findIndex(r=>r.works.size===n)+1
   return '<details><summary><span class=rank><span class=label>#'+rank+'</span><span>'+esc(row.name)+'<span class=track style="display:block"><span style="display:block;height:6px;border-radius:4px;background:#168571;width:'+n/list[0].works.size*100+'%"></span></span></span><span class=num>'+n+'</span></span></summary>'+
   Array.from(row.works.values(),sources=>'<article>'+Array.from(sources.values(),s=>'<p>'+link(s.url,s.what)+'</p><small>'+esc(s.why)+'</small>').join('')+'</article>').join('')+'</details>'
  }).join('')+'<p class=note>Each tile counts contributor–work credits in this sample. Open a name to see its sources. A retraction and its correction can describe one work. Counts across roles overlap.</p>'
  for(const b of root.querySelectorAll('[data-role]'))b.onclick=()=>{role=b.dataset.role;board();root.querySelector("[aria-pressed=true]").focus({preventScroll:true})}
 }
 function methods(){
 root.innerHTML='<h2>What earns credit?</h2><p>Each contributor receives one credit per work per role. Equal counts share a rank. No combined points, financial weights or bonuses for retraction. A correction or clearance is valuable regardless of the outcome of a report.</p>'+Object.values(roles).map(([k,v])=>'<div class=tile><b>'+k+'</b><br>'+v+'</div>').join('')+
 '<h2>Coverage &amp; amendments</h2><p>Named and community reports come from selected Frontiers notices. The 45 notices include 42 work groups after matching titles without leading correction and retraction prefixes. Other examples are documented individually. Names follow the publications. The sample is selective and does not measure worldwide performance.</p><p>Independent reproduction and preservation include disclosed project credits. Project and team credits are never silently assigned to individuals. No misconduct allegation, upload or screening flag earns a credit. A superseding record can withdraw specific credits without erasing their sources.</p><p>'+link('https://github.com/Svyable/FraudLib/blob/main/contributors/README.md','Submit a documented amendment')+'</p>'
 }
 function benchmark(){
 let rows
 try{rows=summarizeBenchmark(data.benchmark)}catch{
  root.textContent='Benchmark unavailable: the source counts are missing, invalid or do not reconcile.'
  return
 }
 const all=rows[0]
 const coverageBar=r=>r.coverage===null?'': '<meter aria-label="'+esc(r.name)+' observed pair coverage" min="0" max="'+r.total+'" value="'+r.observed+'" style="display:block;width:100%;height:24px">'+percent(r.coverage)+'</meter>'
 const metricCard=(name,metric)=>'<div class=tile><strong>'+name+'</strong><p>Observed: <b>'+percent(metric.observed)+'</b></p><p>Full-frame identification bounds: <b>'+interval(metric)+'</b></p>'+
   (metric.lower===null?'':'<small>Exact endpoints: '+fmt(metric.lower.num)+' / '+fmt(metric.lower.den)+' and '+fmt(metric.upper.num)+' / '+fmt(metric.upper.den)+'</small>')+'</div>'
 root.innerHTML='<h2>How well does the detector work?</h2><p>BioFors external duplication detection · pair classification. This task compares separate panels within source papers. It does not measure accuracy on the PLOS whole-figure collection.</p>'+
 '<section class=tile aria-labelledby=coverage-heading><h3 id=coverage-heading>Coverage of the benchmark frame</h3><p><strong>'+fmt(all.observed)+' / '+fmt(all.total)+'</strong> pairs processed ('+percent(all.coverage)+')</p>'+coverageBar(all)+
 '<p><b>'+fmt(all.missing)+' missing pairs ('+percent(all.missingFraction)+')</b> · missing is not negative.</p></section>'+
 '<p class=note>Available images were not randomly sampled: archive retrieval was interrupted by quota. Observed accuracy measures only processed pairs. Full-frame bounds make no assumptions about labels or predictions for missing pairs; they are sharp identification bounds, not statistical confidence intervals. The percentages are rounded outward; exact fractions remain visible.</p>'+
 rows.map(r=>'<section class=tile><h3>'+esc(r.name==='All'?'All categories (aggregate)':r.name)+'</h3><p>'+fmt(r.observed)+' observed · '+fmt(r.missing)+' missing · '+percent(r.coverage)+' coverage</p>'+coverageBar(r)+
 '<p>True positives: <b>'+fmt(r.TP)+'</b> · False positives: <b>'+fmt(r.FP)+'</b> · Missed positives: <b>'+fmt(r.FN)+'</b> · True negatives: <b>'+fmt(r.TN)+'</b></p>'+
 '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:8px">'+metricCard('Precision',r.precision)+metricCard('Recall',r.recall)+'</div></section>').join('')+
 '<p class=note>All is the aggregate of the four categories, not another independent category. Each missing pair can be any of the four outcomes. Two extremes attain each metric separately; they need not be simultaneous. A zero observed denominator is unavailable, not 0%; full-frame bounds are conditional on the metric being defined.</p><p>ORB feature matching and a geometric consistency test identify candidate overlaps. Letters, graphs and scale bars can match. Only source review can establish what was actually compared.</p>'+link('https://github.com/vimal-isi-edu/BioFors/tree/19a2b9b10471d4ca053a457978cfe03ea9c8c8eb','BioFors annotations, Sabir et al.')
 }
 async function papers(){
 root.textContent='Opening the figure index…'
 if(!coverage){
  const r=await fetch('coverage.gz?v=2')
  if(!r.ok)throw Error('Index unavailable')
  const bytes=new Uint8Array(await r.arrayBuffer())
  coverage=bytes[0]===31?await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json():JSON.parse(new TextDecoder().decode(bytes))
 }
 if(tab!=='papers')return
 const rows=coverage.papers
 root.innerHTML='<h2>Paper index</h2><p class=note>Inclusion means a paper matched one of eight PLOS cancer queries mentioning western blot. It carries no judgment. Screening describes processing only. No unverified match or personal ranking is published here.</p><p>'+fmt(rows.length)+' papers · '+fmt(coverage.count)+' figure DOIs · '+fmt(coverage.scanned)+' screened · '+fmt(coverage.failed)+' unavailable · '+fmt(coverage.limited||0)+' insufficient features · '+fmt(coverage.count-coverage.scanned-coverage.failed-(coverage.limited||0))+' pending</p><div class=flex><input type=search id=query aria-label="Search papers" placeholder="Paper title, DOI, topic or PMCID"><select id=mode aria-label="Coverage"><option>All papers</option><option>Pending</option><option>Screened in full</option><option>Unavailable figures</option><option>Insufficient features</option></select></div><p class=muted>Screened means the detector extracted at least five keypoints and indexed the image for matching. Images with fewer keypoints cannot pass the geometry test. A partial or negative result cannot authenticate the figure. Open a row for each figure’s state.</p><div id=results></div>'
 let cap=25
 function draw(){
 const q=$('query').value.trim().toLowerCase(),m=$('mode').selectedIndex
 const found=rows.filter(x=>x.slice(0,4).join(' ').toLowerCase().includes(q)&&(!m||[false,x[4].some(t=>t.endsWith('P')),x[4].length>0&&x[4].every(t=>t.endsWith('S')),x[4].some(t=>t.endsWith('U')),x[4].some(t=>t.endsWith('L'))][m]))
 $('results').innerHTML=fmt(found.length)+' results'+found.slice(0,cap).map(([id,title,topics,pm,figs])=>'<details><summary>'+esc(title)+'<br><small>'+esc(id)+' · '+figs.filter(t=>t.endsWith('S')).length+' / '+figs.length+' screened</small></summary><p>'+doi(id)+(pm?' · '+link('https://pmc.ncbi.nlm.nih.gov/articles/'+pm+'/',pm):'')+'</p>'+figs.map(k=>'<article class=row>'+doi(id+'.'+k.slice(0,-1))+'<span class=pill>'+({S:'Screened',U:'Unavailable',L:'Insufficient features',P:'Pending'}[k.slice(-1)])+'</span></article>').join('')+'</details>').join('')+(found.length>cap?'<button id=more>Show more</button>':'')
 if($('more'))$('more').onclick=()=>{cap+=25;draw()}
 }
 $('query').oninput=$('mode').onchange=()=>{cap=25;draw()};draw()
 }
 let tab='board'
 async function select(){
 tab=location.hash.slice(1)||'board'
 const pages={board,methods,benchmark,papers}
 if(!Object.hasOwn(pages,tab))tab='board'
 for(const b of document.querySelectorAll('[data-tab]'))b.setAttribute('aria-pressed',String(b.dataset.tab===tab))
 try{await pages[tab]()}catch{root.textContent='Unable to open this section. Reload or download the data files below.'}
 }
 fetch('credits.json').then(r=>r.json()).then(x=>{data=x;for(const b of document.querySelectorAll('[data-tab]'))b.onclick=()=>{location.hash=b.dataset.tab};window.onhashchange=select;select()}).catch(()=>{root.textContent='Could not load credit data.'})
}
