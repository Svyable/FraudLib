'use strict';
const el=id=>document.getElementById(id);
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const a=(url,label)=>/^https:\/\//.test(url)?`<a href="${esc(url)}">${esc(label)}</a>`:esc(label);
const pm=id=>a('https://pubmed.ncbi.nlm.nih.gov/'+id+'/',id);
const doi=id=>id?a('https://doi.org/'+encodeURI(id).replaceAll('#','%23'),id):'DOI unavailable';
const fmt=x=>x.toLocaleString('en-US');
const sum=x=>x.reduce((v,w)=>v+w,0);
const day=86400000;
const iso=t=>new Date(t).toISOString().slice(0,10);
const base='https://github.com/Svyable/FraudLib/tree/main/observatory/';
async function start(){
 const response=await fetch('recovery.json');
 if(!response.ok)throw Error('snapshot');
 const d=await response.json();
 const place=el('place'),year=el('year'),view=el('view'),query=el('query');
 const totals=c=>year.value==='All'?[0,1].map(i=>sum(c[2].map(v=>v[i]))):c[2][+year.value-2015];
 for(const c of [...d.geo].sort((x,y)=>x[0].localeCompare(y[0])))place.add(new Option(c[0],c[1]));
 place.value='World';
 for(let i=2015;i<=2020;i++)year.add(new Option(i,i));
 function select(){
  const c=d.geo.find(c=>c[1]===place.value),[n,f]=totals(c);
  el('maptext').textContent=c[0]+' · '+fmt(n)+' articles · '+fmt(f)+' indexed retraction flags'+(n?' · one flag changes the rate by '+(10000/n).toPrecision(3)+' per 10,000':' · rate unavailable');
  el('mix').textContent='All years, top subfields by article volume · '+[...c[4]].sort((x,y)=>y[1]-x[1]).slice(0,5).map(x=>x[0]+' '+fmt(x[1])).join(' · ');
  el('map').innerHTML=Array.from({length:11},(_,i)=>`<path stroke="#286064" d="M${60*i+60} 0v360 M0 ${30*i+30}h720"/>`).join('')+
   d.geo.filter(c=>c[3]&&totals(c)[0]).sort((x,y)=>totals(y)[0]-totals(x)[0]).map(c=>{
    const [lon,lat]=c[3],n=totals(c)[0];
    return `<circle data-code="${esc(c[1])}" cx="${360+lon*2}" cy="${180-lat*2}" r="${Math.sqrt(Math.log2(1+n))*2}" fill="${place.value===c[1]?'#ffb850':'#80e5ce'}"><title>${esc(c[0])} · ${fmt(n)}</title></circle>`;
   }).join('');
 }
 el('map').onclick=e=>{if(e.target.dataset.code){place.value=e.target.dataset.code;select()}};
 place.onchange=select;select();
 const kind=el('kind'),slider=el('day');
 for(const k of Object.keys(d.daily))kind.add(new Option(k));
 kind.value='Reinstatement';
 function chart(){
  const k=kind.value,counts=d.daily[k],dates=Object.keys(counts).sort(),first=Date.parse(dates[0]),end=Date.parse(d.feeds.rw.asOf.slice(0,10)),max=sum(Object.values(counts));
  let n=0,path='M0 150';
  for(const s of dates){n+=counts[s];path+=' H'+(Date.parse(s)-first)*500/(end-first)+' V'+(150-145*n/max)}
  el('chart').innerHTML=`<path d="${path} H500 V150Z" fill="#85d1ba" stroke="#00695f" stroke-width="2"/><path id="cursor" stroke="#953710" stroke-width="3"/>`;
  slider.max=(end-first)/day;slider.value=slider.max;
  slider.oninput=()=>{
   const stamp=iso(first+day*slider.value),x=500*slider.value/slider.max;
   el('cursor').setAttribute('d','M'+x+' 0v155');
   el('chartText').textContent=dates[0]+' → '+stamp+' · '+fmt(sum(dates.filter(s=>s<=stamp).map(s=>counts[s])))+' of '+fmt(max)+' dated rows · '+fmt(d.actions[k]-max)+' excluded';
  };slider.oninput();
 }
 kind.onchange=chart;chart();
 const lags=()=>d.lags.filter(x=>!el('strict').checked||x[8]).sort((x,y)=>x[0]-y[0]);
 function timing(){
  const t=lags(),n=t.length;
  el('median').textContent=(t[Math.floor(n/2)][0]+t[Math.floor((n-1)/2)][0])/2+' days';
  el('timing').textContent='Median across '+fmt(n)+' pairs from '+fmt(d.actions['Expression of concern'])+' concern rows. '+fmt(t.filter(r=>r[0]<=365).length)+' pairs were within 365 days.';
 }
 timing();
 function follow(){
  const horizon=Number(el('horizon').value), strict=el('requirePM').checked;
  const {cohort,cutoff}=d.followup;
  const labels=['Retraction by deadline','Retraction after deadline','No linked retraction','Ambiguous linkage or dates'];
  const colors=['#00695f','#748da6','#cfdbd6','#e7ac50'];
  const selected=cohort.filter(x=>!strict||x.concern.pmid).map(x=>{
   const status=!x.ends.length?2:x.lag===null||(strict&&!x.ends[0].pmid)?3:x.lag<=horizon?0:1;
   const full=x.observed>=horizon;
   const uncertain=status===3||(!full&&status!==0);
   return {...x,full,uncertain,classification:labels[status]};
  });
  const tally=labels.map(label=>selected.filter(x=>x.full&&x.classification===label).length);
  const n=sum(tally),all=selected.length;
  const hits=selected.filter(x=>x.classification===labels[0]).length;
  const unknown=selected.filter(x=>x.uncertain).length;
  const pct=(num,den)=>(100*num/den).toFixed(1)+'%';
  el('fraction').textContent=pct(tally[0],n);
  el('eligible').textContent=fmt(tally[0])+' of '+fmt(n)+' starts have a linked retraction by day '+horizon+'. '+fmt(all-n)+' starts lack the full calendar window.';
  el('segments').innerHTML=tally.map((v,i)=>'<span style="background:'+colors[i]+';width:'+100*v/n+'%"></span>').join('');
  el('breakdown').innerHTML=labels.map((label,i)=>'<p><span aria-hidden="true" style="color:'+colors[i]+'">■</span> '+label+' · <b>'+fmt(tally[i])+'</b></p>').join('');
  el('range').textContent=pct(hits,all)+' – '+pct(hits+unknown,all);
  el('bounds').textContent=fmt(hits)+' observed by day '+horizon+' among '+fmt(all)+' starts, including '+fmt(hits-tally[0])+' early events from shorter windows. '+fmt(unknown)+' outcomes are uncertain. Counting none or all gives '+fmt(hits)+' to '+fmt(hits+unknown)+' events.';
  el('exportFollow').onclick=()=>{
   const data={cutoff,horizon,strict,source:d.feeds.rw,files:d.files,fullWindow:n,observed:hits,unknown,selected};
   const link=document.createElement('a');
   link.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));
   link.download='concerns-'+cutoff+'-'+horizon+(strict?'-pmid':'')+'.json';
   link.click();
   setTimeout(()=>URL.revokeObjectURL(link.href),10000);
  };
 }
 el('horizon').onchange=el('requirePM').onchange=follow;
 follow();
 function checkpoint(){
  const all=d.pairs.filter(r=>r[2]===el('auditAction').value);
  const group=all.slice(0,Number(el('limit').value)||all.length);
  const distinct=i=>new Set(group.map(r=>r[i])).size;
  el('auditResult').textContent=group.length+' of '+all.length+' links · '+distinct(0)+' paper IDs · '+distinct(1)+' notice IDs · '+(group.length-distinct(1))+' repeated notice lookups · '+group.filter(r=>r[3]===2).length+' reciprocal links · '+group.filter(r=>r[4].length).length+' exact cross-source matches.';
 }
 el('auditAction').onchange=el('limit').onchange=checkpoint;
 checkpoint();
 const lists={
 'Notice pairs':()=>['PubMed updates, 14–28 Dec 2026. Of 3,430 distinct paper / notice / action triples, 101 also appear in Retraction Watch. 159 link observations lack a target PMID. Two directions means reciprocal indexing in this window. No match can reflect missing IDs, scope or timing.',d.pairs.map(([p,n,k,v,ids])=>[k,p,n,v,ids.length?'Matched':'Unmatched',ids.join(', ')]).sort((x,y)=>x[4].localeCompare(y[4])),r=>esc(r[0])+' · Paper '+pm(r[1])+' → notice '+pm(r[2])+' · '+r[3]+' direction(s) · '+r[4]+' '+r[5]],
 'Timing':()=>['Days between indexed actions. Uses the PMID switch above. RW numbers identify the two source rows.',lags(),r=>r[0]+' days · '+doi(r[1])+'<br>'+r[4]+' → '+r[5]+' · RW '+r[2]+' / '+r[3]+' · '+doi(r[6])+' → '+doi(r[7])],
 'Reinstatements':()=>['167 action rows. No defensible paired median. 166 lack a unique retraction by paper DOI and one pair has date uncertainty. Editorial reinstatement alone cannot establish exoneration.',d.reinstated,r=>'RW '+r[0]+' · '+esc(r[4])+' · '+esc(r[6])+'<br>Paper '+doi(r[1])+' · Action '+doi(r[2])],
 'Countries':()=>['Article coverage by affiliation, ordered by volume for the year above. Overlap prevents summation. Select a code for composition.',d.geo.slice(0,-2).sort((x,y)=>totals(y)[0]-totals(x)[0]),c=>`<button data-place="${esc(c[1])}">${esc(c[0])}</button> ${fmt(totals(c)[0])} articles · ${fmt(totals(c)[1])} flags`],
 'Institutions':()=>['Selected OpenAlex education groups, Medicine 2015–20. Ordered by article volume. 4,268 linked flag entries represent 2,784 distinct works. The 1,484 repeats are potential review reuse, with no observed time savings.',d.schools.sort((x,y)=>y[2]-x[2]),r=>a('https://openalex.org/'+r[4],r[0])+' · '+esc(r[1])+' · '+fmt(r[2])+' articles · '+r[3]+' flags '+a(r[5]||'','ROR')+(r[6].length?'<details><summary>Work identifiers</summary>'+r[6].map(w=>a('https://openalex.org/'+w,w)).join(' ')+'</details>':'')],
 'Journals':()=>['PubMed update window. Counts of records in the notice subset, including papers and notices. Abbreviations can collide. No journal publication denominator or quality score.',Object.entries(d.journals).map(([j,v])=>[j,sum(Object.values(v)),Object.entries(v).join(' · ')]).sort((x,y)=>y[1]-x[1]),r=>esc(r[0])+' · '+r[1]+' records · year,count '+esc(r[2])],
 'Contributors':()=>['Selected credit receipts by role. One investigation can yield multiple credits. These do not measure hours or verified downstream use.',d.credits.map(c=>[c.by,c.role,c.url,c.why,c.sha]).sort((x,y)=>x[0].localeCompare(y[0])),r=>a(r[2],r[0])+' · '+esc(r[1])+'<br>'+esc(r[3])+'<details><summary>Receipt digest</summary>'+esc(r[4])+'</details>']
 };
 let page=0;
 function render(){
  const [scope,data,row]=lists[view.value](),s=query.value.trim().toLowerCase();
  const rows=s?data.filter(r=>r.join(' ').toLowerCase().includes(s)):data;
  el('scope').textContent=scope;
  el('total').textContent=fmt(rows.length)+' of '+fmt(data.length)+' · page '+(page+1);
  el('rows').innerHTML=rows.slice(page*8,page*8+8).map(r=>'<article>'+row(r)+'</article>').join('');
  el('prev').disabled=!page;el('next').disabled=(page+1)*8>=rows.length;
 }
 function reset(){page=0;render()}
 el('rows').onclick=e=>{if(e.target.dataset.place){place.value=e.target.dataset.place;select();place.focus()}};
 el('prev').onclick=()=>{page--;render()};el('next').onclick=()=>{page++;render()};
 view.onchange=()=>{query.value='';reset()};query.oninput=reset;
 el('strict').onchange=()=>{timing();reset()};year.onchange=()=>{select();reset()};
 el('inspect').onclick=()=>{view.value='Timing';view.onchange();view.focus()};
 render();
 const sources=Object.entries(d.feeds).map(([k,v])=>[k.toUpperCase()+' · '+fmt(v.records)+' rows',v.url||base+'ingest',v]);
 sources.push(['PubMed · 16 updates',base+'pubmed',d.sources],['OpenAlex · Medicine',base+'global','CC0 metadata · institutional selection and country coverage'],
 ['ORI · Federal Register','https://github.com/Svyable/FraudLib/tree/main/evidence/actions','Selected clauses and public findings. Three notices, nine papers.'],
 ['ORI · active actions','https://ori.hhs.gov/content/case_summary','Discovery only. Expired actions absent.'],
 ['ClinicalTrials.gov',base+'registry','Registry baseline and history · NLM terms'],
 ['CMS Open Payments',base+'followup/cms','Selected payment records. No personal attribution.'],
 ['Europe PMC and Sebo comparison',base,'Separate affiliation queries and CC BY 4.0 comparison'],
 ['PLOS and PMC','https://github.com/Svyable/FraudLib/tree/main/evidence','Article-level rights apply.'],
 ['Snapshot fingerprints','recovery.json',d.files]);
 function registry(){
  el('registry').innerHTML=sources.filter(r=>JSON.stringify(r).toLowerCase().includes(el('find').value.toLowerCase())).map(([name,url,v])=>'<details><summary>'+esc(name)+'</summary>'+a(url,'Source and method')+'<p>'+esc(JSON.stringify(v))+'</p></details>').join('');
 }
 el('find').oninput=registry;registry();
}
start().catch(e=>{el('maptext').textContent='Snapshot unavailable. Load the published release or rebuild locally.';console.error(e)});
