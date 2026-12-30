'use strict';
const $ = id => document.getElementById(id);
const escapeText = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;')
  .replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const paper = id => 'https://pubmed.ncbi.nlm.nih.gov/'+id+'/';
const link = (url, text) => `<a href="${escapeText(url)}">${escapeText(text)} ↗︎</a>`;
const trial = n => `<button class="tag" data-trial="${n}">${n} →</button>`;
const fixed = x => x.toFixed(1).replace('-','−');
const signed = x => (x>0?'+':'')+fixed(x);
let data, rows, filtered, page=0;
const marks = new Set(), size=10;
const key = 'FraudLib.read.v1';
const cues = {early:'Earliest year',F:'Follow-up',S:'Secondary',Q:'Quality / harms'};

function frame(label,title,intro,chart,notes,refs) {
  return `<div class="feature"><div class="narrative"><div class="eyebrow">${label}</div>
    <h2>${title}</h2><p>${intro}</p>${notes}</div>
    <div class="chart">${chart}</div></div><div class="sources">${refs}</div>`;
}
function interval(x,l,h,scale) {
  return `<div class="track" aria-hidden="true"><i style="left:${scale(l)}%;width:${scale(h)-scale(l)}%"></i><b style="left:${scale(x)}%"></b></div>`;
}
function correction() {
  const [old,now]=data.jama;
  const chart = `<h3>Overall quality of life at three months</h3>
    <div class="muted">Mean difference in points · 95% confidence interval</div>
    ${data.jama.map(([title,a,b,x,l,h,p,url])=>`<div class="estimate">
      <div class="bar"><strong>${link(url,title)}</strong><span><b>${fixed(x)}</b> [${fixed(l)}, ${fixed(h)}]</span></div>
      ${interval(x,l,h,x=>5*x)}
      <div class="muted">${fixed(a)} − (${fixed(b)}) &nbsp; · &nbsp; P = ${p}</div></div>`).join('')}
    <div class="axis">${[0,5,10,15,20].map(x=>`<span>${x}</span>`).join('')}</div>
    <p class="muted">Zero means no difference. Positive values favor radiosurgery alone on this secondary outcome.</p>`;
  return frame('Brain metastases · JAMA', 'A correction changed the size of the difference.',
    `The PubMed abstract still showed the earlier estimate when we checked. JAMA identified duplicate patient data in a supplement and corrected the article in 2018. The gap shrank by <b>${fixed(old[3]-now[3])} points</b>. Both intervals remain above zero.`,chart,
    `<p class="note">Compare the changes from baseline after radiosurgery alone and after radiosurgery with whole-brain radiation. This calculation does not reassess the primary cognitive outcome.</p>`,
    [trial('NCT00377156'),link(old[7],'Brown et al. · 2016'),link('https://jamanetwork.com/journals/jama/fullarticle/2695648','JAMA correction · 2018'),link(now[7],'Corrected article')].join(''));
}

// Exact integer comparison with the unrounded log-scale Peto interval at z=49/25.
function outside(a,b,n,m) {
  const [x,y,u,v]=[a,b,n,m].map(BigInt), t=x+y, N=u+v;
  if (t===0n || t===N) return null;
  return (x*v-y*u)**2n*(N-1n)*625n > 2401n*u*v*t*(N-t);
}
function nearest(a,b,n,m) {
  const start=outside(a,b,n,m);
  if(start===null) throw Error('No variation');
  for(let k=1;k<=n+m;k++) {
    for(let i=-k;i<=k;i++) {
      const x=a+i, j=k-Math.abs(i);
      for(const y of [b-j,b+j]) {
        if(x<0 || x>n || y<0 || y>m) continue;
        if(outside(x,y,n,m)===(!start)) return [k,x,y];
      }
    }
  }
  throw Error('No alternate classification');
}
function timing() {
  const {periods,source}=data.whs;
  const scale=x=>100*Math.log(x/.4)/Math.log(2/.4);
  const chart=`<h3>Colorectal cancer incidence</h3>
    <div class="muted">Peto odds ratio · 95% interval · log scale</div>
    <div class="forest"><div class="forestrow captions"><span>Years</span><span>← Lower &nbsp; | &nbsp; Higher →</span><span>OR [95% CI]</span></div>
    ${periods.map(([years,a,b,x,l,h],i)=>`${i===3?'<div class="muted separate">Separate follow-up periods</div>':''}<button class="forestrow" data-period="${i}" aria-pressed="false">
    <span>${years}</span>${interval(x,l,h,scale)}<span>${x.toFixed(2)} [${l.toFixed(2)}, ${h.toFixed(2)}]</span></button>`).join('')}</div>
    <div class="muted">Dashed line at 1. Select a row to test sensitivity.</div>
    <div id="sensitivity" aria-live="polite"></div>`;
  return frame('Women’s Health Study · aspirin vs placebo','Which years are we counting?',
    'The interval included 1 at 10.3 years, excluded it at 17.5 and included it again at 26. The first three windows overlap. Selecting only the middle estimate hides the uncertainty at longer follow-up.',chart,
    `<p class="note">Later follow-up was observational with attrition. The review used additional data supplied by investigators. Cook et al. also reported more gastrointestinal bleeding and ulcers in the aspirin arm. These aggregate odds ratios cannot replace a time-to-event analysis.</p>`,
    [trial('NCT00000479'),link(source,'USPSTF review · Table 12'),link(paper(23856681),'Cook et al. · follow-up and harms')].join(''));
}
function selectPeriod(i) {
  document.querySelectorAll('[data-period]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.period===i));
  const {arms:[n,m],periods}=data.whs;
  const [years,a,b]=periods[i], [k,x,y]=nearest(a,b,n,m);
  $('sensitivity').innerHTML=`<strong>${years} years &nbsp; · &nbsp; ${a} / 19,934 vs ${b} / 19,942</strong>
    <p><b>${k} hypothetical changes</b> in case status are the minimum to ${outside(a,b,n,m)?'include':'exclude'} 1. One example gives ${x} vs ${y} cases. Arm sizes stay fixed. This tests one row in isolation and implies no data errors.</p>`;
}
function joint() {
  return frame('TEXT + SOFT · breast cancer','Two trial IDs, one comparison.',
    'Three papers in the queue link to both trials. A fourth report extends follow-up to 15 years. In that analysis the disease-free survival gap was 3.6 percentage points. The overall survival gap was 0.8 points.',
    `<h3>Same comparison at four horizons</h3>
    <div class="switch"><button data-outcome="0">Disease-free survival</button><button data-outcome="1">Overall survival</button></div>
    <div id="paired" aria-live="polite"></div>`,
    `<p class="note">Start with 3,047 SOFT participants. Exclude 1,017 in the tamoxifen-only group and add 2,660 TEXT participants. That gives <b>4,690 in the pooled analysis</b>. A 2023 figure correction belongs to a separate SOFT-only report.</p>`,
    [trial('NCT00066690'),trial('NCT00066703'),link('https://pmc.ncbi.nlm.nih.gov/articles/PMC13484932/','15-year report · Fig 4'),link('https://ascopubs.org/doi/10.1200/JCO.23.01370','SOFT-only correction')].join(''));
}
function selectOutcome(o) {
  document.querySelectorAll('[data-outcome]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.outcome===o));
  $('paired').innerHTML=`<div class="muted">Exemestane vs tamoxifen, both with ovarian suppression</div>
   <div class="pair captions"><span>Report</span><span>Rates (%)</span><span>Gap (pp)</span></div>
   ${data.pooled.map(r=>{
     const a=r[1+2*o],b=r[2+2*o],d=a-b;
     return `<div class="pair"><span>${link(paper(r[5]),r[0]+' yr')}</span>
      <span>${fixed(a)} / ${fixed(b)}</span><span class="gap"><i style="left:${(Math.min(d,0)+2)*12.5}%;width:${Math.abs(d)*12.5}%"></i></span><b>${signed(d)}</b></div>`;
   }).join('')}
   <p class="note">15-year hazard ratio · ${o?'0.94 (95% CI 0.80–1.11). An overall survival benefit remains uncertain.':'0.82 (95% CI 0.73–0.92). This endpoint includes more events than death alone.'}</p>
   <div class="muted">Gaps in percentage points use displayed rates. Each paper uses its own data cutoff.</div>`;
}
function show(name) {
  document.querySelectorAll('[data-case]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.case===name));
  $('story').innerHTML=({change:correction,time:timing,joint,cost:economics})[name]();
  if(name==='time') selectPeriod(1);
  if(name==='joint') selectOutcome(0);
  if(name==='cost') costMode(0);
}

function assemble(meta,queue,plan,links) {
  const byId={};
  for(const [nct,edges] of Object.entries(queue)) {
    const start=Math.min(...edges.map(e=>e[1]));
    for(const [id,year,flags] of edges) {
      const [title,author,journal,notes]=meta[id];
      const row=byId[id]??={id,title,author,journal,notes,year,trials:[],tasks:[],chosen:plan.codes[id]<plan.minimum};
      row.trials.push(nct);
      for(const tag of year===start?['early']:[...'FSQ'].filter(t=>flags.includes(t))) row.tasks.push([nct,tag]);
    }
  }
  for(const r of Object.values(byId)) {
    r.amendments=r.notes.map(([type,q])=>{
      if(!q) return {type,q,text:links.unresolved[r.id].join(' · ')+(r.id===data.cost.pmid?' · '+data.cost.correction:'')};
      const inv=type==='UpdateIn'?'UpdateOf':'ErratumFor';
      if(!links.backlinks[q].some(([t,p])=>p===r.id && t===inv)) throw Error('Unverified notice');
      return {type,q,text:(type==='UpdateIn'?'Update':'Correction')+' · '+q};
    });
    r.search=[r.id,r.title,r.author,r.journal,r.year,...r.trials,...r.amendments.map(a=>a.text)].join(' ').toLowerCase();
  }
  return Object.values(byId).sort((a,b)=>a.year-b.year||a.id-b.id);
}

function match(r,g) {
  switch(g) {
    case 'all': return true;
    case 'shared': return r.trials.length>1;
    case 'notices': return r.notes.length>0;
    case 'unresolved': return r.notes.some(([t,q])=>!q);
    case 'read': return marks.has(r.id);
    default: return r.notes.some(([t])=>t===g)||r.tasks.some(([,t])=>t===g);
  }
}
function render(reset=true) {
  if(reset) page=0;
  const terms=$('search').value.toLowerCase().trim().split(/\s+/);
  filtered=rows.filter(r=>(!$('plan').checked||r.chosen)&&match(r,$('group').value)&&terms.every(t=>r.search.includes(t)));
  const pages=Math.ceil(filtered.length/size);
  page=Math.max(0,Math.min(page,pages-1));
  $('count').textContent=filtered.length+' '+(filtered.length===1?'paper':'papers')+' · '+filtered.filter(r=>marks.has(r.id)).length+' read';
  $('export').disabled=!filtered.length;
  $('page').textContent=pages?`${page+1} / ${pages}`:'—';
  $('prev').disabled=page===0;
  $('next').disabled=page+1>=pages;
  const exact=$('search').value.toUpperCase().trim();
  const registry=/^NCT[0-9]{8}$/.test(exact)&&rows.some(r=>r.trials.includes(exact));
  const additional=['42229584','NCT00066690','NCT00066703'].includes(exact);
  $('extra').innerHTML=(registry?link('https://clinicaltrials.gov/study/'+exact,exact+' · registry'):'')+
    (additional?'<p>Outside this list and export · '+link(paper(42229584),'Francis et al. · 15-year TEXT + SOFT update')+'</p>':'');
  $('rows').innerHTML=filtered.slice(page*size,(page+1)*size).map(r=>{
    const tags=[...new Set(r.tasks.map(([,t])=>cues[t]))];
    return `<article>
      <div class="year">${r.year}${r.chosen?'<small>In plan</small>':''}</div>
      <div class="record">
        <h3>${link(paper(r.id),r.title)}</h3>
        <div class="muted">${escapeText(r.author)} · ${escapeText(r.journal)} · PMID ${r.id}</div>
        <div class="tags">${r.trials.map(trial).join('')} ${tags.map(t=>`<span>${t}</span>`).join('')}</div>
        ${r.amendments.map(a=>`<div class="notice">${a.q?link(paper(a.q),a.text)+' · reciprocal link':'Correction · missing PMID · '+escapeText(a.text)+(r.id===data.cost.pmid?' · '+link('?view=cost#cases','See the correction'):'')}</div>`).join('')}
      </div>
      <label class="check"><input type="checkbox" data-mark="${r.id}" ${marks.has(r.id)?'checked':''}> Read</label>
    </article>`;
  }).join('')||'<p>No papers match. Try another term or reset the filters.</p>';
}
function exportCsv(){
  const cell=x=>'"'+(/^[\s]*[=+@-]/.test(x)?"'":"")+String(x).replaceAll('"','""')+'"';
  const record=r=>[r.id,paper(r.id),r.year,r.title,r.author,r.journal,r.trials.join(' | '),
    r.amendments.map(a=>a.type+' '+(a.q?paper(a.q):a.text)).join(' | '),
    [...r.tasks.map(([n,t])=>n+'/'+t),...(r.notes.length?['notice/'+r.id]:[])].join(' | '),r.chosen,marks.has(r.id)];
  const csv=[['PMID','Source','Year','Title','First listed author','Journal','Trial IDs','Notice links or citations','Eligible tasks','Minimum plan','Marked read'],...filtered.map(record)]
    .map(row=>row.map(cell).join(',')).join('\r\n');
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
  a.download='FraudLib-reading-list.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
function choose(q='',plan=false) {
  $('search').value=q;
  $('plan').checked=plan;
  $('group').value='all';
  render();
  $('library').scrollIntoView();
}
async function start() {
  const [cases,meta,graph,plan,links,cost]=await Promise.all(['cases','metadata','../evidence-map','plan','links','economics'].map(async name=>{
    const response=await fetch(name+'.json');
    if(!response.ok) throw Error(name);
    return response.json();
  }));
  data={...cases,cost};
  rows=assemble(meta,graph.queue,plan,links);
  try {
    const saved=JSON.parse(localStorage.getItem(key)||'[]');
    for(const r of rows) if(saved.includes(r.id)) marks.add(r.id);
  } catch { $('privacy').textContent='Storage unavailable. Export your marks before leaving.'; }
  const view=new URLSearchParams(location.search).get('view');
  show(['joint','time','cost'].includes(view)?view:'change');
  render();
  $('search').oninput=()=>render();
  $('plan').onchange=$('group').onchange=()=>render();
  $('clear').onclick=()=>choose();
  $('openPlan').onclick=()=>choose('',true);
  $('export').onclick=exportCsv;
  $('prev').onclick=$('next').onclick=e=>{
    page+=e.currentTarget.id==='prev'?-1:1;
    render(false);
    $('count').scrollIntoView({block:'start'});
  };
  $('rows').onchange=e=>{
    const id=e.target.dataset.mark;
    if(!id) return;
    if(e.target.checked) marks.add(id); else marks.delete(id);
    try { localStorage.setItem(key,JSON.stringify([...marks])); }
    catch { $('privacy').textContent='Storage unavailable. Export your marks before leaving.'; }
    render(false);
    document.querySelector('[data-mark="'+id+'"]')?.focus({preventScroll:true});
  };
  document.addEventListener('click',e=>{
    const d=e.target.closest('button')?.dataset;
    if(!d) return;
    if(d.case) {
      show(d.case);
      history.replaceState(null,'','?view='+d.case+'#cases');
    }
    if(d.period!==undefined) selectPeriod(+d.period);
    if(d.outcome!==undefined) selectOutcome(+d.outcome);
    if(d.cost!==undefined) costMode(+d.cost);
    if(d.trial) choose(d.trial);
  });
}
start().catch(err=>{
  console.error(err);
  $('story').textContent='The research files could not be loaded. Reload the page or use the source links below.';
  document.querySelectorAll('button,select,input').forEach(el=>el.disabled=true);
});

function economics() {
  const {indexed,rows,pmid,correction,journal}=data.cost;
  const corrected=rows[0][2];
  const usd=x=>'$'+x.toLocaleString('en-US');
  return frame('Diabetes prevention · ten years','A corrected cost per year of healthy life.',
    `The indexed abstract still showed ${usd(indexed)} per quality-adjusted life-year (QALY) gained. The journal’s updated estimate was <strong>${fixed((corrected/indexed-1)*100)}% higher</strong>. The authors reported that their overall conclusion held.`,
    `<h3>Lifestyle intervention vs placebo</h3>
      <div class="muted">Health system perspective · costs and QALYs discounted at 3%</div>
      <div class="cash"><div>Indexed abstract<b>${usd(indexed)}</b></div><div>Corrected article<b>${usd(corrected)}</b></div></div>
      <div class="muted">Difference of ${usd(corrected-indexed)} per QALY. This ratio does not measure financial loss.</div>
      <div class="switch"><button data-cost="0">Printed values</button><button data-cost="1">Test rounding</button></div>
      <div id="costbox" aria-live="polite"></div>`,
    `<p class="note">The research group identified missing inpatient costs and incorporated more complete follow-up data. The correction covers several changes. The table cannot tell us how much each contributed.</p>`,
    [trial('NCT00038727'),link(paper(pmid),'DPP Research Group · PubMed'),link(correction,'Correction · Table 3'),link(journal,'Corrected paper'),link('https://github.com/Svyable/FraudLib/blob/main/evidence/linked-reports/Economics.lean','Rounding proof')].join(''));
}
function costMode(example) {
  document.querySelectorAll('[data-cost]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.cost===example));
  const {rows,qaly,example:q}=data.cost;
  const dollars=x=>'$'+x.toLocaleString('en-US');
  const low=Math.max(qaly-.005,...rows.map(([,c,r])=>(c-.5)/(r+.5)));
  const high=Math.min(qaly+.005,...rows.map(([,c,r])=>(c+.5)/(r-.5)));
  $('costbox').innerHTML=example?
    `<p>Try a common gain of <b>${q} QALYs</b>. Multiply by each reported ratio. The resulting costs round to all three printed values.</p>
    ${rows.map(([label,c,r])=>`<div class="costrow"><span>${label}</span><b>$${(r*q).toFixed(4)} → ${dollars(c)}</b></div>`).join('')}
    <p class="muted">Jointly compatible gains span about ${low.toFixed(6)}–${high.toFixed(6)} QALYs under nearest-unit rounding with either tie rule. This is one possible reconstruction.</p>`:
    `<div class="muted">Table 3 · extra cost and reported cost per QALY</div>
     ${rows.map(([label,c,r])=>`<div class="costrow"><span>${label}</span><b>${dollars(c)} · ${dollars(r)}/QALY</b></div>`).join('')}
     <p class="note">Dividing ${dollars(rows[0][1])} by the printed ${qaly} QALYs gives about ${dollars(Math.round(rows[0][1]/qaly))}. Does the gap survive rounding?</p>`;
}
