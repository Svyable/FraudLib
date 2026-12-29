'use strict';
const $ = id => document.getElementById(id);
const esc = v => String(v ?? '').replace(/[&<>"']/g, s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const num = v=>v.toLocaleString('en-US');
const money = (c,v)=>c==='JPY'?c+' '+num(v/100):c+' '+(v/100).toLocaleString('en-US',{minimumFractionDigits:2, maximumFractionDigits:2});
const cents = g=>Number(g.amount.replace('.',''));
const link = (url,label)=>/^https:\/\/[^ \t\r\n]+$/i.test(url)?'<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(label)+' ↗</a>':esc(label);
const doiURL = d=>'https://doi.org/'+d.split('/').map(encodeURIComponent).join('/');
const fold = s=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase();
const extra = ['#07816d','#6273bc','#c88b44','#468ca0','#7a64b3','#c7776b','#2e8c86'];
const funders = {cihr:'Canada',ukri:'United Kingdom',nhmrc:'Australia',nih:'United States',eu:'Horizon Europe',snsf:'Switzerland',kaken:'Japan'};
const basis = {eu:'EU · Maximum project contribution · CORDIS',snsf:'SNSF approved funding · Reported output',kaken:'KAKENHI · Direct and indirect budget',cihr:'CIHR full award · PubMed grant reference',ukri:'MRC full award · Gateway to Research output',nhmrc:'NHMRC annual round · Crossref reference',nih:'NIH fiscal year application · PubMed core project'};
const keys = Object.keys(funders);
const orgKey=g=>g.key+'|'+(g.orgId||'label:'+g.org);
const unitKey=g=>orgKey(g)+'|'+g.unit;
const personKey=(g,p)=>g.key+'|'+p.id;
const action=(what,i,label,cl='textbutton')=>'<button class="'+cl+'" data-do="'+what+'" data-i="'+i+'">'+esc(label)+'</button>';
const options=xs=>xs.map(x=>'<option>'+esc(x)+'</option>').join('');
// Keep native listboxes small even for thousands of reported labels.
function suggest(id,labels,apply){
  const input=$(id),list=$(id+'s'),terms=labels.map(label=>[label,fold(label)]);
  const update=()=>{
    const q=fold(input.value.trim());
    list.replaceChildren(...terms.filter(([,key])=>key.includes(q)).slice(0,60).map(([v])=>new Option(v,v)));
  };
  input.onfocus=update;
  input.oninput=()=>{update();apply()};
  update();
}
let db,feeds,grants,rows,selected,filtered,pg=0,tab='fund',focus=null;
let focusLabel='',selKind='award',slot=0,teamPage=0,paperPage=0,picked=new Set(),allow=true;
let noticesByDoi=new Map(),pubMap=new Map(), searchText,noticeMatches=[],noticePage=0,noticeText,bylines;
const byDoi = p=>bylines[p.doi];
function searchTerms(g){
  let terms=[g.id,g.core,g.title,g.org,g.orgId,g.location,g.unit,g.start,g.key];
  for(const p of g.people) terms.push(p.name,p.role,p.id,p.orcid);
  for(const p of g.papers){
    terms.push(p.journal,p.issn,p.year,p.doi,p.pmid,p.grantTag,p.title);
    for(const a of byDoi(p)?.authors||[]) terms.push(a[1],a[2],...a[3].map(x=>x[0]));
  }
  return fold(terms.join(' '));
}
function pageBar(n,start,limit,what){
  return '<div class="pages">'+action(what,Math.max(0,start-limit),'‹','prev').replace('<button','<button aria-label="Previous" '+(!start?'disabled':''))+
    '<small>'+(n?num(start+1)+'–'+num(Math.min(start+limit,n)):'0')+' of '+num(n)+'</small>'+
    action(what,start+limit,'›','next').replace('<button','<button aria-label="Next" '+(start+limit>=n?'disabled':''))+'</div>';
}
const sum = arr=>arr.reduce((x,g)=>x+cents(g),0);
function paperMatch(p){
  const e=$('event').value,j=journalQuery,y=$('paperYear').value;
  return (!e||noticesByDoi.get(p.doi)?.some(t=>t[5]===e))&&(!j||(journalLabels.has(j)?p.journal===j:fold(p.journal||'').includes(fold(j))))&&(!y||String(p.year)===y)&&
    ($('mode').value!=='notice'||noticesByDoi.has(p.doi))&&($('mode').value!=='shared'||pubMap.get(p.doi).length>1);
}
function paperFilter(){
  return Boolean($('journal').value||$('paperYear').value||$('event').value||['notice','shared'].includes($('mode').value));
}
function stats(){
  $('totals').innerHTML=keys.map((key,i)=>{
    const arr=filtered.filter(g=>g.key===key);
    const count=new Set(arr.flatMap(g=>g.papers.map(p=>p.doi))).size;
    return '<button style="--accent:'+extra[i]+'" class="'+($('agency').value===key?'active':'')+'" data-do="filter" data-i="'+i+'"><span class="row"><b>'+key.toUpperCase()+
      '</b><small>'+funders[key]+'</small></span><strong>'+money(feeds[key].grants[0].currency,sum(arr))+'</strong><small>'+num(arr.length)+(key==='nih'?' applications':' awards')+' · '+num(count)+' DOIs</small></button>';
  }).join('');
  const matched=filtered.flatMap(g=>g.papers).filter(paperMatch);
  $('totals').innerHTML+='<button data-do="links"><span class="row"><b>Notice links ↗</b><small>All fields</small></span><strong>'+num([...noticesByDoi.keys()].filter(d=>pubMap.has(d)).length)+' matching DOIs</strong><small>Inspect linked records</small></button>';
  $('coverage').textContent=(paperFilter()?num(new Set(matched.map(p=>p.doi)).size)+' matching DOIs · ':'')+num(filtered.length)+' award records in selection · '+num(new Set(filtered.flatMap(g=>g.papers.map(p=>p.doi))).size)+' distinct DOIs · '+
    num(filtered.reduce((n,g)=>n+g.papers.length,0))+' publication links · '+num(filtered.reduce((n,g)=>n+g.people.length,0))+' investigator roles · '+num(new Set(filtered.map(orgKey)).size)+' recipient keys across the selection';
}
function clear(){
  for(const id of ['query','agency','mode','event','country','journal','paperYear'])$(id).value='';
  focus=null;
}
let journalLabels=new Set(),journalQuery='';
function refresh(prefer){
  journalQuery=$('journal').value.trim();
  const q=fold($('query').value.trim()),k=$('agency').value,m=$('mode').value;
  const location=$('country').value,test=paperFilter();
  filtered=grants.filter(g=>(!location||g.location===location)&&(!test||g.papers.some(paperMatch))&&(!focus||focus(g))&&(!k||k===g.key)&&(!q||searchText[g.index].includes(q))
    &&(!m||(m==='unit'?g.unit:m==='lab'?/\blaborator(?:y|ies)\b|\blabs?\b/i.test(g.unit):
      m==='notice'?g.papers.some(p=>noticesByDoi.has(p.doi)):m==='shared'?g.papers.some(p=>pubMap.get(p.doi).length>1):!g.papers.length)));
  const i=Math.max(0,filtered.findIndex(g=>g===prefer));
  pg=Math.floor(i/12)*12;
  $('context').textContent=focus?'Following '+focusLabel+' · '+num(filtered.length)+' award records. Reset to explore all.':'';
  stats();
  select(filtered[i]);
}
function drawList(){
  $('page').innerHTML=pageBar(filtered.length,pg,12,'browse');
  $('result').innerHTML=filtered.slice(pg,pg+12).map(g=>
    '<button data-do="grant" data-i="'+g.index+'" class="pick '+(selected===g?'active':'')+'"><span class="k">'+g.key.toUpperCase()+' · '+esc(g.id)+'</span><b>'+esc(g.org)+'</b><small>'+esc(g.unit||g.title)+'</small><small>'+money(g.currency,cents(g))+' · '+g.papers.length+' DOI'+(g.papers.length===1?'':'s')+'</small></button>').join('');
}
function select(g){
  selected=g; slot=paperPage=teamPage=0;selKind='award';allow=true;
  drawList();
  if(!g){$('selection').innerHTML='<p class="pad card">No awards match. Try a shorter search or reset the filters.</p>';return}
  if(paperFilter()){
    const pos=g.papers.findIndex(paperMatch);
    if(pos>=0){slot=pos;selKind='paper';paperPage=4*Math.floor(pos/4)}
  }
  picked=new Set(g.papers.length?[selKind==='paper'?slot:0]:[]);
  $('selection').innerHTML='<div class="dark" id="map"></div><div class="split"><div class="pad card" id="inspector"></div><div class="pad card" id="bounds"></div></div>';
  drawGraph();inspect();bounds();
}
function wires(){
  const root=$('graph');
  if(!root || tab!=='fund')return;
  const svg=root.querySelector('svg'),box=root.getBoundingClientRect(),center=root.querySelector('[data-kind=award]').getBoundingClientRect();
  const vert=matchMedia('(max-width:650px)').matches;
  const cx=center.x+center.width/2-box.left,cy=center.y+center.height/2-box.top;
  let lines='';
  for(const node of root.querySelectorAll('.node:not([data-kind=award])')){
    const b=node.getBoundingClientRect(),x=b.x+b.width/2-box.left,y=b.y+b.height/2-box.top;
    const xx=(cx+x)/2,yy=(cy+y)/2;
    const path=vert?[cx,yy,x,yy]:[xx,cy,xx,y];
    lines+='<path d="M '+cx+' '+cy+' C '+path.join(' ')+' '+x+' '+y+'" fill="none" stroke="'+(node.classList.contains('active')?'#a4ecd3':'#628d98')+'" stroke-width="'+(node.classList.contains('active')?3:1.6)+'"/>';
  }
  svg.innerHTML=lines;
}
const sizeWatch=new ResizeObserver(wires);
function drawGraph(){
  const g=selected;
  const node=(kind,i,h,b,d)=>'<button data-kind="'+kind+'" data-i="'+i+'" class="node '+(selKind===kind&&slot===i?'active':'')+'"><span class="k">'+esc(h)+'</span><b>'+esc(b)+'</b><small>'+esc(d)+'</small></button>';
  let left=node('org',0,g.key==='eu'?'Coordinator · '+g.location:'Recipient',g.org,g.key==='eu'&&g.coordinatorNet?'Coordinator net · EUR '+Number(g.coordinatorNet).toLocaleString('en-US',{minimumFractionDigits:2}):'Explore all awards ↗');
  if(g.unit)left+=node('unit',0,'Research unit',g.unit,'As recorded on award');
  left+=g.people.slice(teamPage,teamPage+3).map((p,i)=>node('person',teamPage+i,'Investigator',p.name||p.id,p.role)).join('');
  if(g.people.length>3)left+=pageBar(g.people.length,teamPage,3,'team');
  let right=g.papers.slice(paperPage,paperPage+4).map((p,i)=>{
    const n=pubMap.get(p.doi).length;
    return node('paper',paperPage+i,'Paper '+(paperPage+i+1)+(noticesByDoi.has(p.doi)?' · '+noticesByDoi.get(p.doi)[0][5]:'')+(n>1?' · '+n+' awards':''),p.pmid?'PMID '+p.pmid:p.doi,[p.journal,p.year].filter(Boolean).join(' · ')||p.doi);
  }).join('')||'<small>No DOI-linked paper in this sample.</small>';
  if(g.papers.length>4)right+=pageBar(g.papers.length,paperPage,4,'papers');
  $('map').innerHTML='<div class="row"><div><span class="k">'+esc(basis[g.key])+'</span><h2>'+esc(g.title)+'</h2></div>'+link(g.url,g.key==='cihr'?'Workbook · row '+g.row:g.key==='nhmrc'?'Annual workbook':'Award record')+'</div>'+
    '<div id="graph"><svg aria-hidden="true"></svg><div>'+left+'</div><div class="middle">'+node('award',0,g.key.toUpperCase()+' · '+g.id,money(g.currency,cents(g)),[g.start,g.end].filter(Boolean).join(' – '))+'</div><div>'+right+'</div></div>'+
    '<small>Choose a node to inspect the evidence below. Each line joins an award to a record. It carries no payment amount.</small>';
  sizeWatch.disconnect();sizeWatch.observe($('graph'));wires();
}
function follow(predicate,label){
  clear();focus=predicate;focusLabel=label;refresh(selected);
  $('context').scrollIntoView({block:'nearest'});
}
function neighbors(list){
  return '<h3>'+num(list.length)+' connected award records</h3>'+action('follow',0,'Filter to this connection →')+
    '<div class="list">'+list.filter(a=>a!==selected).map(a=>'<div class="entry">'+action('jump',a.index,a.key.toUpperCase()+' · '+a.id+' · '+a.org)+'<br><small>'+money(a.currency,cents(a))+'</small></div>').join('')+'</div>';
}
function connected(){
  const g=selected;
  if(selKind==='person'){
    const p=g.people[slot];return [a=>a.people.some(r=>personKey(a,r)===personKey(g,p)),p.name||p.id];
  }
  if(selKind==='paper'){
    const p=g.papers[slot];return [a=>pubMap.get(p.doi).includes(a),p.doi];
  }
  if(selKind==='unit')return [a=>unitKey(a)===unitKey(g),g.unit];
  return [a=>orgKey(a)===orgKey(g),g.org];
}
// A dated source check applies only while the full event and award keys agree.
const reviews={
  8073:{
    key:'ukri',award:'MR/L012618/1',event:'Correction',doi:'10.1073/pnas.1518634113',notice:'10.1073/pnas.1704696114',
    finding:'PNAS reports that an independent university investigation found accidental image selection errors in figures 2 and 3. The original data were available and reviewers approved the replacement figures.',
    funding:'UKRI and PubMed link MR/L012618/1. The printed acknowledgments list other MRC grants and omit this reference. Treat it as an indexed output. The institution that investigated the figures differs from the award recipient.',
    sources:[['https://gtr.ukri.org/find-research-and-innovation/publication/3dd34100-321e-4bbb-ad51-251efd425056','UKRI output'],['https://pubmed.ncbi.nlm.nih.gov/26733682/','PubMed grants']]
  },
  56862:{
    key:'nhmrc',award:'1194713',event:'Reinstatement',doi:'10.1016/j.drugalcdep.2024.112428',notice:'10.1016/j.drugalcdep.2024.112428',
    finding:'Retraction Watch records a temporary removal after a publishing error. The article was restored. The exact removal and reinstatement dates are uncertain.',
    funding:'The article acknowledges NHMRC APP1194713. The grant amount covers the entire project.',
    sources:[['https://researchdata.edu.au/minimising-uptake-e-adolescents-adults/1778877','Grant record'],['https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/','Notice data']]
  },
  70927:{
    key:'eu',award:'101069213',event:'Retraction',doi:'10.1038/s41467-022-34704-9',notice:'10.1038/s41467-026-73429-x',
    finding:'The editors report that narrower time windows around daylight saving transitions did not reproduce the associations. The authors disagreed with the retraction.',
    funding:'CORDIS lists this article. The paper acknowledges project 101069213 among several sources. Its share of the project budget is unknown.',
    sources:[['https://cordis.europa.eu/project/id/101069213/results','CORDIS results']]
  }
};
function sourceNote(g,r){
  const a=reviews[r[0]];
  if(!a||g.key!==a.key||g.id!==a.award||r[1]!==a.doi||r[3]!==a.notice||r[5]!==a.event)return '';
  const refs=[[doiURL(a.doi),'Article'],...a.sources];
  if(a.notice!==a.doi)refs.unshift([doiURL(a.notice),'Journal notice']);
  return '<div class="entry"><span class="k">Source review · 29 Dec 2026</span><p>'+esc(a.finding)+'</p><p>'+esc(a.funding)+'</p>'+
    '<small>These records establish neither misconduct nor a financial loss.</small><p>'+refs.map(([url,label])=>link(url,label)).join(' · ')+'</p></div>';
}
function traceEvent(i){
  const r=rows.find(r=>r[0]===i),d=r?.[1],group=pubMap.get(d);
  if(!group){show('notices');resetEvents();$('nquery').value=d||String(i);findNotices();return}
  const g=group.find(g=>sourceNote(g,r))||group[0];
  show('fund');clear();$('query').value=d;refresh(g);
  slot=g.papers.findIndex(p=>p.doi===d);paperPage=Math.floor(slot/4)*4;selKind='paper';
  picked=new Set([slot]);drawGraph();inspect();bounds();$('map').scrollIntoView();
}
function inspect(){
  const g=selected;
  let s='<span class="k">Record inspector · '+esc(selKind)+'</span>';
  if(selKind==='award'){
    s+='<h2>'+esc(g.key.toUpperCase()+' '+g.id)+'</h2><p>'+esc(g.org)+' · '+esc([g.start,g.end].filter(Boolean).join(' – '))+'</p><p>'+g.people.length+' investigator roles · '+g.papers.length+' distinct publication DOIs.</p>';
    if(g.key==='nhmrc')s+='<p>Round '+esc(g.round)+', row '+esc(g.sourceRow)+' in the '+link(feeds.nhmrc.receipts[0].url,'pinned BioCommons extract')+'. The workbook link is reconstructed.</p>';
    if(g.key==='eu')s+='<p class="note">The maximum belongs to the whole project. '+(g.coordinatorNet?'The coordinator net amount of EUR '+Number(g.coordinatorNet).toLocaleString('en-US',{minimumFractionDigits:2})+' is contained within it.':'No separate coordinator amount is available.')+'</p>';
    if(g.key==='kaken')s+='<p>Direct · JPY '+num(g.directJPY)+' · Indirect · JPY '+num(g.indirectJPY)+'</p>';
    if(g.core)s+='<p>Core project '+esc(g.core)+' · '+action('core',0,'Show related applications')+'</p>';
    if(g.key==='cihr')s+='<p>Funding reference from row '+esc(g.row)+' in the '+link(g.url,'Canadian investments workbook')+'.</p>';
    s+='<p class="muted">Select an institution, investigator or paper in the graph to follow its other connections.</p>';
  }else{
    const [predicate,label]=connected();
    s+='<h2>'+esc(label)+'</h2>';
    if(selKind==='paper'){
      const p=g.papers[slot],b=byDoi(p);
      s+='<p>'+esc(b?.title||p.title||'')+'</p><p>'+link(doiURL(p.doi),'DOI')+' · '+link(p.url,'Source')+(p.pmid?' · '+link('https://pubmed.ncbi.nlm.nih.gov/'+p.pmid+'/','PMID '+p.pmid):'')+'</p>';
      for(const event of noticesByDoi.get(p.doi)||[]){
        const [id,doi,pmid,notice,noticePmid,kind,date]=event;
        s+='<div class="note"><b>'+esc(kind)+'</b> · '+(event[9].some(x=>/Date.*Unknown/i.test(x))?'Date uncertain':esc(date))+' · Crossref / Retraction Watch #'+esc(id)+'<br>Original DOI match. Check the event history before interpreting this record. '+action('record',id,'Inspect notice')+'</div>'+sourceNote(g,event);
      }
      if(p.journal)s+='<p>'+action('journal',slot,p.journal)+' · '+esc(p.year||'Year unknown')+'</p>';
      if(p.source)s+='<p><small>'+esc(p.source)+'</small></p>';
      if(p.grantTag)s+='<small>Project reference · '+esc(p.grantTag)+'</small>';
      const review=g.key==='cihr'&&db.review?.find(t=>t.grant===g.id&&t.pmid===p.pmid);
      if(review)s+='<p class="note">Candidate only · '+esc(review.name)+' matches byline position '+esc(review.slot)+' by name and institution'+(review.unitConfirmed?' and research unit':'')+'. Identity has not been confirmed.</p>';
      if(b)s+='<details open><summary>'+b.authors.length+' PubMed byline positions</summary><div class="list">'+b.authors.map(([pos,name,id,labs])=>'<div class="entry">'+pos+' · '+esc(name)+(id?' · '+link('https://orcid.org/'+id,'ORCID')+' · <button data-author="'+esc(id)+'">Follow ID</button>':'')+labs.map(([lab,aff])=>'<p><button data-lab="'+esc(lab)+'">Follow label · '+esc(lab)+'</button></p><details><summary>Affiliation</summary>'+esc(aff)+'</details>').join('')+'</div>').join('')+'</div></details>';
      if(p.labs?.length)s+='<p>Lab affiliations on the paper · '+esc(p.labs.join(' · '))+'</p>';
    }else if(selKind==='person'){
      const p=g.people[slot];
      s+='<p>'+esc(p.role)+' · '+esc(p.id)+'</p><p>'+(p.url?link(p.url,'Source profile'):link(g.url,'Source award'))+(p.orcid?' · '+link('https://orcid.org/'+p.orcid,'ORCID'):'')+'</p><p class="muted">Role on this award. Authorship requires separate evidence. Role identifiers can be limited to one grant or snapshot.</p>';
    }else{
      s+='<p>'+esc(selKind==='unit'?g.org:(g.orgId?'Agency ID · '+g.orgId:'Exact label in this source'))+'</p><p class="muted">We use the organization and unit as reported. A department may cover many labs.</p>';
    }
    s+=neighbors(grants.filter(predicate));
  }
  $('inspector').innerHTML=s;
}
function measure(){
  const g=selected;
  const low=(!allow&&picked.size===g.papers.length&&picked.size)?cents(g):0, high=picked.size?cents(g):0;
  $('range').textContent=money(g.currency,low)+(high===low?'':' – '+money(g.currency,high));
  $('description').textContent=picked.size+' of '+g.papers.length+' papers selected. '+(low===high?'Only one amount is possible under this assumption.':'Every whole minor unit in this range is possible under the model.');
}
function bounds(){
  const g=selected;
  $('bounds').innerHTML='<span class="k">Lean · allocation bounds</span><h2>What could reach these papers?</h2>'+
    '<p class="muted">A hypothetical allocation of the full budget. The records do not tell us how much was spent.</p>'+
    (g.papers.length?'<div class="range" id="range"></div><p id="description"></p><label class="check"><input type="checkbox" id="outside" checked>Allow other uses of the award</label>'+
    '<div class="tools">'+action('all',1,'Select all')+action('all',0,'Clear selection')+'</div><div class="list">'+
    g.papers.map((p,i)=>'<div class="paperrow"><input type="checkbox" aria-label="Include paper '+(i+1)+'" data-pick="'+i+'" '+(picked.has(i)?'checked':'')+'>'+action('paperLink',i,p.doi)+'</div>').join('')+'</div>':'<p>No publication destination in this sample. The whole budget remains outside the selection.</p>')+
    '<p class="quiet">'+link('https://github.com/Svyable/FraudLib/blob/main/bridge/network/Funding.lean','Read the Lean theorem')+'</p>';
  if(g.papers.length)measure();
}
const distinct=xs=>[...new Set(xs.filter(Boolean))].sort();
const uncertain=r=>r[9].some(x=>/Date.*Unknown/i.test(x));
function initNotices(){
  const years=values=>options(distinct(values).reverse());
  const control=(id,label,values)=>'<label class="field">'+label+'<select id="'+id+'"><option value="">All</option>'+values+'</select></label>';
  const areas={'HSC':'Health sciences','BLS':'Basic life sciences','B/T':'Business and technology',ENV:'Environment',HUM:'Humanities',PHY:'Physical sciences',SOC:'Social sciences'};
  $('notices').innerHTML='<div class="card pad"><span class="k">Crossref / Retraction Watch · '+num(rows.length)+' records in the complete source extract</span><h2>Notice records worldwide</h2>'+
    '<p>Each row is an indexed event. Country and subject tags can overlap. A journal’s count depends on publication volume, reporting and correction practices. These counts cannot measure fraud rates.</p>'+
    '<div class="tools"><input id="nquery" type="search" aria-label="Search notice records" placeholder="Journal, publisher, country, reason, DOI or PMID"><button id="linkedNotices">With funding links</button><button id="clearNotices">Reset filters</button></div>'+
    '<div class="filtergrid">'+control('area','Discipline',Object.entries(areas).map(([id,label])=>'<option value="'+id+'">'+label+'</option>').join(''))+
    control('nature','Event',options(distinct(rows.map(r=>r[5]))))+control('pcountry','Country tag',options(distinct(rows.flatMap(r=>r[7]))))+
    control('py','Paper year',years(rows.map(r=>r[11])))+control('ny','Notice year',years(rows.map(r=>uncertain(r)?null:r[6].slice(0,4))))+
    control('pfield','Subject',options(distinct(rows.flatMap(r=>r[8]))))+'</div>'+
    '<p><small>Year filters exclude records flagged with date uncertainty. Journal labels follow the source. Select a bar to filter within these results.</small></p><div id="exact"></div><div id="nrows"></div></div>';
  $('area').value='HSC';
  let timer;
  $('nquery').oninput=()=>{clearTimeout(timer);timer=setTimeout(findNotices,130)};
  for(const el of $('notices').querySelectorAll('select'))el.onchange=findNotices;
  $('clearNotices').onclick=()=>{resetEvents();findNotices()};
  $('linkedNotices').onclick=()=>{
    const on=!$('linkedNotices').classList.contains('active');
    if(on)resetEvents();
    $('linkedNotices').classList.toggle('active',on);findNotices()
  };
}
let exactJournal='';
function resetEvents(){
  exactJournal='';$('linkedNotices').classList.remove('active');$('nquery').value='';
  for(const el of $('notices').querySelectorAll('select'))el.value='';
}
function facet(title,field){
  const hits=new Map(),health=$('area').value==='HSC';
  for(const r of noticeMatches){
    const values=field===10?[r[10]]:field===8&&health?r[14]:r[field];
    for(const label of new Set(values))if(label)hits.set(label,(hits.get(label)||0)+1);
  }
  const top=[...hits].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).slice(0,7);
  return '<div><h3>'+title+' · '+num(hits.size)+'</h3>'+top.map(([label,n])=>'<button class="facet" data-term="'+esc(label)+'" data-field="'+field+'"><span class="row"><span>'+esc(label)+'</span><b>'+num(n)+'</b></span><div class="bar"><span style="width:'+100*n/top[0][1]+'%"></span></div></button>').join('')+'</div>';
}
function findNotices(){
  const q=fold($('nquery').value.trim()),type=$('nature').value,code=$('area').value,ct=$('pcountry').value,
    py=$('py').value,ny=$('ny').value,subject=$('pfield').value,only=$('linkedNotices').classList.contains('active');
  noticeMatches=rows.filter(r=>(!type||type===r[5])&&(!code||r[13].includes(code))&&(!ct||r[7].includes(ct))&&
    (!py||String(r[11])===py)&&(!ny||(!uncertain(r)&&r[6].startsWith(ny)))&&(!subject||(code==='HSC'?r[14]:r[8]).includes(subject))&&
    (!exactJournal||r[10]===exactJournal)&&(!only||pubMap.has(r[1]))&&(!q||fold(r.join(' ')).includes(q)));
  $('exact').innerHTML=exactJournal?action('unpin',0,'Clear journal · '+exactJournal+' ×'):'';
  noticePage=0;showNotices();
}
function showNotices(){
  $('nrows').innerHTML='<h3 id="eventsCount">'+num(noticeMatches.length)+' events · '+num(new Set(noticeMatches.map(r=>r[1]).filter(Boolean)).size)+' original DOIs</h3>'+
    '<div class="facets">'+facet('Journal labels',10)+facet('Country tags',7)+facet('Subjects',8)+'</div>'+
    pageBar(noticeMatches.length,noticePage,15,'moreNotices')+
    noticeMatches.slice(noticePage,noticePage+15).map(record=>{
    const [id,d,p,nd,np,t,date,c,s,r,j,y,publisher]=record;
    return '<div class="entry"><span class="k">'+esc(t+' · '+(uncertain(record)?'Date uncertain':date)+' · #'+id)+'</span><h3>'+esc(j)+(y?' · '+y:'')+'</h3><small>'+esc(publisher)+'</small><p>'+(d?link(doiURL(d),d):p?link('https://pubmed.ncbi.nlm.nih.gov/'+p+'/','PMID '+p):'No article identifier')+
    ' · '+(nd?link(doiURL(nd),'Read notice'):np?link('https://pubmed.ncbi.nlm.nih.gov/'+np+'/','Read notice'):'No notice identifier')+(pubMap.has(d)?' · '+action('trace',id,'View linked awards'):'')+'</p><p>'+esc(c.join(', ')+' · '+s.join(', '))+'</p><small>'+esc(r.join(' · '))+'</small></div>'}).join('');
}
// The portfolio consists of whole, distinct, source-scoped awards in one currency.
// Bits 1, 2 and 4 denote the two journal labels and other eligible uses.
function portfolio(list,a,b,outside){
  if(!a||!b||a===b)throw Error('Select two different labels');
  let maskTotals=Array(8).fill(0),seen=new Set(),shared=[],matched=[];
  for(const g of list){
    let id=g.key+'|'+g.id;
    if(seen.has(id))throw Error('Repeated award');
    seen.add(id);
    let mask=outside?4:0;
    for(const p of g.papers)mask|=p.journal===a?1:p.journal===b?2:4;
    maskTotals[mask||4]+=cents(g);
    if(mask&3)matched.push(g);
    if((mask&3)===3)shared.push(g);
  }
  const [,la,lb,ab,,ao,bo,any]=maskTotals;
  return {a,b,outside,maskTotals,la,lb,ha:la+ab+ao+any,hb:lb+ab+bo+any,
    low:la+lb+ab,high:la+lb+ab+ao+bo+any,overlap:ab+any,shared,matched};
}
function interval(z,x){
  if(!Number.isSafeInteger(x)||x<z.la||x>z.ha)throw Error('Out of range');
  return [Math.max(z.lb,z.low-x),Math.min(z.hb,z.high-x)];
}
let pairState,study;
function beginPair(){
  $('compare').innerHTML='<div class="card pad stack"><div><span class="k">Two journals · One currency</span><h2>Which budgets overlap?</h2><p>Compare the awards with outputs in two journals. Each award enters the combined total once. The model lets you try hypothetical allocations. The sources do not report journal-level costs.</p></div>'+
    '<div class="tools"><label>Funder <select id="pairAgency">'+keys.map(k=>'<option value="'+k+'">'+k.toUpperCase()+'</option>').join('')+'</select></label><label class="check"><input id="free" type="checkbox" checked>Allow other uses of every award</label></div>'+
    '<div class="split"><label class="field">Journal A<input type="search" id="ja" list="jas" placeholder="Choose an exact journal label"><datalist id="jas"></datalist></label><label class="field">Journal B<input type="search" id="jb" list="jbs" placeholder="Choose an exact journal label"><datalist id="jbs"></datalist></label></div>'+
    '<div id="both" class="stack"></div><details><summary>Assumptions and proof</summary><p>This panel uses every award for the selected funder, independent of the graph filters. The two groups use distinct journal labels as reported, with at most one label per publication within an award. Spelling variants can split a journal. Unlabelled publications and publications in other outlets count as other uses. Unchecking the box restricts uses to observed outputs when the award has any. Both assumptions are hypothetical.</p>'+
    '<p>The lower bound counts funds confined to the selection and the upper bound counts awards eligible for it. The six inequalities for A, B and their combined amount are jointly sufficient. Lean proves every amount in the conditional interval can occur and that the two separate maxima can coexist exactly when the overlap has zero value.</p>'+
    link('https://github.com/Svyable/FraudLib/blob/main/bridge/network/Journals.lean','Lean source')+'</details></div>';
  $('pairAgency').value='eu';
  $('pairAgency').onchange=choosePair;
  $('free').onchange=drawPair;
  choosePair();
}
let pairLabels=new Set();
function choosePair(){
  study=grants.filter(g=>g.key===$('pairAgency').value);
  const labels=new Map();
  for(const g of study)for(const j of new Set(g.papers.map(p=>p.journal).filter(Boolean)))labels.set(j,(labels.get(j)||0)+1);
  const names=[...labels.keys()].sort((a,b)=>labels.get(b)-labels.get(a)||a.localeCompare(b));
  pairLabels=new Set(names);
  let a=names.find(j=>study.some(g=>g.papers.some(p=>p.journal===j)&&g.papers.some(p=>p.journal&&p.journal!==j)))||names[0];
  const common=new Map();
  for(const g of study)if(g.papers.some(p=>p.journal===a)){
    for(const j of new Set(g.papers.map(p=>p.journal)))if(j&&j!==a)common.set(j,(common.get(j)||0)+1);
  }
  $('ja').value=a;
  $('jb').value=[...common.keys()].sort((a,b)=>common.get(b)-common.get(a))[0]||names[1]||'';
  for(const id of ['ja','jb'])suggest(id,names,drawPair);
  drawPair();
}
function drawPair(){
  const a=$('ja').value,b=$('jb').value;
  if(!pairLabels.has(a)||!pairLabels.has(b)||a===b){$('both').textContent='Select two different journal labels.';pairState=null;return}
  const z=pairState=portfolio(study,a,b,$('free').checked);
  const c=study[0].currency,cash=n=>money(c,n),step=c==='JPY'?100:1;
  $('both').innerHTML='<div class="dark stack"><div class="row"><div><span class="k">Combined maximum · '+num(z.matched.length)+' distinct awards</span><h2>'+cash(z.high)+'</h2></div><div><span class="k">Counted twice if added · '+num(z.shared.length)+' shared</span><h2>'+cash(z.overlap)+'</h2></div></div>'+
    '<div class="band"><span style="width:'+100*(z.ha-z.overlap)/z.high+'%"></span><span style="width:'+100*z.overlap/z.high+'%"></span><span style="width:'+100*(z.hb-z.overlap)/z.high+'%"></span></div>'+
    '<div class="row"><small>A only · '+cash(z.ha-z.overlap)+'</small><small>Shared · '+cash(z.overlap)+'</small><small>B only · '+cash(z.hb-z.overlap)+'</small></div></div>'+
    '<div class="split"><div><span class="k">Try an amount for A</span><h2 id="xa"></h2><input type="range" id="assign" aria-label="Allocation to first journal" min="'+z.la+'" max="'+z.ha+'" step="'+step+'" value="'+z.ha+'"><div class="row"><small>'+cash(z.la)+'</small><small>'+cash(z.ha)+'</small></div></div>'+
    '<div><span class="k">Possible amounts for B</span><h2 id="yb" aria-live="polite"></h2><p id="warning"></p></div></div>'+
    '<div class="tools">'+action('pairA',0,'Browse A')+action('pairB',0,'Browse B')+(z.shared.length?action('pairBoth',0,'Inspect shared awards →'):'')+'</div>';
  $('assign').oninput=()=>{
    const x=+$('assign').value, [lo,hi]=interval(z,x);
    z.x=x;z.minB=lo;z.maxB=hi;
    $('xa').textContent=cash(x);
    $('yb').textContent=cash(lo)+(lo===hi?'':' to '+cash(hi));
    $('warning').textContent=hi<z.hb?'This choice reduces B’s maximum by '+cash(z.hb-hi)+'.':'B can still reach its separate maximum.';
  };
  $('assign').oninput();
}
function sources(){
  const info={
    eu:'European Commission CORDIS. Horizon Europe medical and health projects with reported outputs, grouped by coordinator country. Amounts are maximum consortium contributions. Coordinator net amounts are included and never added.',
    snsf:'Swiss National Science Foundation. Swiss-hosted health awards since 2018 with recent peer-reviewed outputs. Grant IDs are exact. Role IDs are local to the snapshot. The Swiss adaptation remains under CC BY-SA 4.0.',
    kaken:'KAKEN, National Institute of Informatics and PubMed. Screen 200 recent cancer query results and check up to 44 eligible references. Supplement with project outputs. Require direct and indirect amounts to reconcile with annual rows. Journal listings can include preprints.',
    cihr:'The latest complete annual workbook supplies Canadian dollars over the full award, including administered partner funding. A rolling PubMed grant search screens up to 2,000 records plus two controls. The recipient is the paid institution.',
    ukri:'Gateway to Research v3, MRC, up to eight per theme across cancer, dementia, cardiovascular research, depression, asthma, infection, diabetes and malaria. Includes awards with no matched output. Contains UKRI Gateway to Research metadata under the Open Government Licence v3.0.',
    nih:'NIH RePORTER updates amounts for 157 applications. The source sample holds the publication links, institutions and investigator roles fixed. A core project can span several fiscal years. CMS disclosures remain in the separate Open Payments view.',
    nhmrc:'Application-round values use the pinned 2013–25 Australian BioCommons extract. Up to 1,000 recent Crossref journal articles for each of three years are screened for explicit award references. Registry totals can differ from initial recommendations. Annual workbook URLs are reconstructed.',
    rw:'Crossref / Retraction Watch Database. The global health-sciences filter uses HSC subject codes. Record IDs are unique, while articles can have multiple notices. Completeness varies by event type and country.'
  };
  $('methods').innerHTML='<div class="stack"><div class="pad card"><h2>How to read the graph</h2>'+
    '<p>One grant connects a set of people, units and papers. Select a node, then follow its connections to filter the graph. DOIs match across funders. Investigator and organization IDs are local to the source. Missing organization IDs use the exact reported name. A lab term can describe a discipline or a department. No lab membership is inferred.</p>'+
    '<p>Every matching award counts once, even if several papers refer to it. Keep currencies and reporting periods separate. Totals describe this sample only. Sampling windows change and records can drop out. The Lean proof assumes one consistent amount per award, split in integer minor units between selected papers and available alternatives. It checks the mathematics only.</p>'+
    '<p>Daily refresh scheduled for 11:17 UTC. A retained feed shows its last successful check. '+link('https://github.com/Svyable/FraudLib/actions/workflows/pages.yml','Run history')+' · '+link('https://github.com/Svyable/FraudLib/tree/main/observatory/ingest','Methods and licenses')+'</p></div>'+
    [...keys,'rw'].map(k=>{
      const f=feeds[k],r=k==='rw'?[f]:f.receipts;
      return '<div class="pad card"><span class="k">'+(k==='rw'?'Global notices':k.toUpperCase())+' · checked '+esc(f.checked)+'</span>'+
       (f.retained?'<p class="note">Prior snapshot retained on '+esc(f.retained)+' · '+esc(f.failure)+'</p>':'')+'<p>'+esc(info[k])+'</p><small>'+esc(f.attribution)+'</small>'+
       '<p>'+[f.asOf||f.sourceDate||f.year, f.licence?link(f.licence,'Terms'):'',f.license?link(f.license,'Licence'):'',f.official?link(f.official,'Official annual outcomes'):'',k==='rw'?link('https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/','Source guide'):''].map((x,i)=>i?x:esc(x)).filter(Boolean).join(' · ')+'</p>'+
       '<details><summary>'+r.length+' source receipts</summary><div class="list">'+r.map(t=>'<div class="entry">'+link(t.url,t.url)+'<br><small>SHA-256 · '+esc(t.sha256)+'</small></div>').join('')+'</div></details></div>';
    }).join('')+'</div>';
}
function show(t){
  tab=t;
  $('summary').hidden=t!=='fund';
  if(t==='compare'&&!$('pairAgency'))beginPair();
  for(const b of document.querySelectorAll('[data-tab]')){b.classList.toggle('active',b.dataset.tab===t);$(b.dataset.tab).hidden=b.dataset.tab!==t}
  if(t==='notices'){if(!$('nquery')){initNotices();findNotices()}}
  if(t==='methods')sources();
  $('download').textContent=t==='notices'?'Export notices ↓':t==='methods'?'Export receipts ↓':'Export selection ↓';
  if(t==='fund')wires();
}
document.addEventListener('click',event=>{
  const b=event.target.closest('button');if(!b)return;
  const {tab:t,kind,do:what,term,field}=b.dataset, i=Number(b.dataset.i);
  if(t){show(t);return}
  if(b.dataset.author||b.dataset.lab){
    const {author,lab}=b.dataset;
    const matches=a=>author?a[2]===author:a[3].some(x=>x[0]===lab);
    follow(g=>g.papers.some(p=>byDoi(p)?.authors.some(matches)),author?'byline ORCID '+author:'affiliation label '+lab);
    return;
  }
  if(term){
    if(+field===10)exactJournal=term;
    else $(+field===7?'pcountry':'pfield').value=term;
    findNotices();return;
  }
  if(kind){
    selKind=kind;slot=i;drawGraph();inspect();
    if(innerWidth<980)$('inspector').scrollIntoView({block:'nearest'});
    return;
  }
  switch(what){
    case 'unpin':exactJournal='';findNotices();break;
    case 'links':show('notices');resetEvents();$('linkedNotices').classList.add('active');findNotices();break;
    case 'journal':{
      const label=selected.papers[i].journal;clear();$('journal').value=label;refresh(selected);break;
    }
    case 'pairBoth':{
      const shared=new Set(pairState.shared);show('fund');follow(g=>shared.has(g),pairState.a+' and '+pairState.b);break;
    }
    case 'pairA':case 'pairB':{
      show('fund');clear();$('agency').value=$('pairAgency').value;
      $('journal').value=what==='pairA'?pairState.a:pairState.b;refresh();break;
    }
    case 'record':{
      show('notices');resetEvents();$('nquery').value=rows.find(r=>r[0]===i)[1];$('nature').value='';findNotices();$('notices').scrollIntoView();break;
    }
    case 'trace':traceEvent(i);break;
    case 'moreNotices':noticePage=i;showNotices();break;
    case 'filter':clear();$('agency').value=keys[i];show('fund');refresh();break;
    case 'browse':pg=i;select(filtered[i]);$('result').scrollTo(0,0);break;
    case 'grant':select(grants[i]);break;
    case 'jump':clear();refresh(grants[i]);$('map').scrollIntoView({block:'nearest'});break;
    case 'follow':follow(...connected());break;
    case 'core':{const key=selected.core;follow(a=>a.key==='nih'&&a.core===key,key);break}
    case 'team':teamPage=i;selKind='person';slot=i;drawGraph();inspect();break;
    case 'papers':paperPage=i;selKind='paper';slot=i;drawGraph();inspect();break;
    case 'paperLink':paperPage=4*Math.floor(i/4);slot=i;selKind='paper';drawGraph();inspect();$('inspector').scrollIntoView({block:'nearest'});break;
    case 'all':picked=new Set(i?selected.papers.map((p,j)=>j):[]);for(const c of document.querySelectorAll('[data-pick]'))c.checked=!!i;measure();break;
  }
});
document.addEventListener('change',event=>{
  const b=event.target;
  if(b.id==='outside'){allow=b.checked;measure()}
  if(b.dataset.pick!==undefined){const i=+b.dataset.pick;if(b.checked)picked.add(i);else picked.delete(i);measure()}
});
function download(){
  const sources=Object.fromEntries(Object.entries(feeds).map(([k,{grants,rows,...info}])=>[k,info]));
  const data={built:db.built,edition:db.edition,sources};
  if(tab==='notices'){data.rows=noticeMatches;data.fields=['id','doi','pmid','noticeDOI','noticePMID','nature','date','countries','subjects','reasons','journal','paperYear','publisher','disciplineCodes','healthSubjects']}
  if(tab==='fund'){
    data.awards=filtered;data.basis=basis;
    data.filters=Object.fromEntries(['query','agency','country','journal','paperYear','event','mode'].map(id=>[id,$(id).value]));
    data.matchedLinks=filtered.flatMap(g=>g.papers.filter(paperMatch).map(p=>[g.key,g.id,p.doi]));
  }
  if(tab==='notices'||tab==='fund')data.sourceReviews=(tab==='notices'?noticeMatches:rows)
    .filter(r=>reviews[r[0]]&&pubMap.get(r[1])?.some(g=>(tab==='notices'||filtered.includes(g))&&sourceNote(g,r)))
    .map(r=>({reviewed:'2026-12-29',record:r[0],...reviews[r[0]]}));
  if(tab==='compare'&&pairState){
    const {matched,shared,...terms}=pairState;
    data.scenario=terms;data.awards=matched;data.sharedAwardIDs=shared.map(g=>g.id);
    data.scenarioUnit='Hundredths of the currency. Yen allocations move in steps of 100 hundredths.';
  }
  const blob=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));
  const a=document.createElement('a');a.download='FraudLib-'+db.edition+'-'+tab+'.json';a.href=blob;a.click();setTimeout(()=>URL.revokeObjectURL(blob),30000);
}
async function loadData(){
  if($('snapshot')){
    const bytes=Uint8Array.from(atob($('snapshot').textContent),v=>v.charCodeAt(0));
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
  }
  const response=await fetch('network.gz?v=2',{cache:'no-cache'});
  if(!response.ok)throw Error('Source unavailable');
  const bytes=new Uint8Array(await response.arrayBuffer());
  if(bytes[0]===31&&bytes[1]===139)return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
  return JSON.parse(new TextDecoder().decode(bytes));
}
async function start(){
  db=await loadData();
  if(db.version!==2||(! $('snapshot')&&db.edition!=='public'))throw Error('Unexpected release');
  feeds=db.feeds;bylines=db.bylines||{};rows=feeds.rw.rows.slice().sort((a,b)=>b[6].localeCompare(a[6]));
  for(const r of rows)if(r[1]){
    if(!noticesByDoi.has(r[1]))noticesByDoi.set(r[1],[]);
    noticesByDoi.get(r[1]).push(r);
  }
  grants=keys.flatMap(key=>feeds[key].grants.map(g=>({...g,key})));
  // Keep the worked example in view on the first page of results.
  const sample=grants.findIndex(g=>g.key==='cihr'&&g.id==='178168_1');
  if(sample>0)grants.unshift(grants.splice(sample,1)[0]);
  grants.forEach((g,i)=>{
    g.index=i;
    g.location=g.countryName||g.country||funders[g.key];
    for(const p of g.papers){if(!pubMap.has(p.doi))pubMap.set(p.doi,[]);pubMap.get(p.doi).push(g)}
  });
  searchText=grants.map(searchTerms);
  const papers=grants.flatMap(g=>g.papers);
  journalLabels=new Set(distinct(papers.map(p=>p.journal)));
  suggest('journal',[...journalLabels],()=>{focus=null;refresh()});
  $('country').insertAdjacentHTML('beforeend',options(distinct(grants.map(g=>g.location))));
  $('paperYear').insertAdjacentHTML('beforeend',options(distinct(papers.map(p=>p.year)).reverse()));
  $('event').insertAdjacentHTML('beforeend',options(distinct(rows.map(r=>r[5]))));
  for(const id of ['country','paperYear','event'])$(id).onchange=()=>{focus=null;refresh()};
  for(const k of keys)$('agency').add(new Option(k.toUpperCase(),k));
  const retained=Object.keys(feeds).filter(k=>feeds[k].retained);
  $('stamp').textContent=(db.edition==='private'?'Private · named snapshot':'Public · role identifiers')+' · '+db.built.slice(0,10)+(retained.length?' · retained previous '+retained.join(', ').toUpperCase():'');
  if(retained.length)$('stamp').classList.add('note');
  $('query').oninput=$('mode').onchange=$('agency').onchange=()=>{focus=null;refresh()};
  if(db.edition==='private')$('query').placeholder='Search by researcher, lab, university, award or paper';
  const initial=grants.find(g=>g.key==='cihr'&&g.id==='178168_1')||grants.find(g=>g.unit&&g.papers.length);
  $('reset').onclick=()=>{clear();refresh(initial)};
  $('app').hidden=false;
  $('download').disabled=false;$('download').onclick=download;
  refresh(initial);
  let anchor='';try{anchor=decodeURIComponent(location.hash.slice(1))}catch{}
  if(['methods','notices','compare'].includes(anchor))show(anchor);
  else if(/^notice-\d+$/.test(anchor))traceEvent(Number(anchor.slice(7)));
  else if(anchor==='retractions'){show('fund');$('event').value='Retraction';refresh()}
  else if(anchor==='journals-2025'){show('notices');$('nature').value='Retraction';$('py').value='2025';findNotices()}
  else if(anchor==='linked'){$('mode').value='notice';refresh()}
  else if(anchor){const g=grants.find(a=>a.key+'-'+a.id===anchor);if(g)refresh(g)}
}
start().catch(e=>{$('stamp').textContent='Unable to load the network. Refresh or try a recent browser.';console.error(e)});
