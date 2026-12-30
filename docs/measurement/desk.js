'use strict';
const $=id=>document.getElementById(id);
const names={ISQ:'IT service quality · ISQ',EW:'Ecological worldview · EW',
  F1:'Professional situation · F1',F2:'Advocating situation · F2',F3:'Caring situation · F3',
  Plant:'Synthetic · joint conflict',Control:'Synthetic · compatible',
  PE:'Performance expectancy',EE:'Effort expectancy',SI:'Social influence',FC:'Facilitating conditions',
  PR:'Perceived risk',BI:'Behavioral intention',UB:'Usage behavior'};
const codes=['PE','EE','SI','FC','PR','BI','UB'];
const sources={
 ISQ: ['https://doi.org/10.1186/s12913-025-12438-w','Hospital records survey · Table 6',
 'Four IT service quality items. Both individual intervals overlap the reports, but their joint ceiling is just below the reliability rounding cell. Check the exact estimator and precision first. The discrepancy is small and does not reverse the reported screening thresholds.'],
 EW:['https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2022.979728/pdf#page=8','Environmental behavior survey · Table 2',
 'The methods specify five items. Under the standard calculation their mean squared loading is 0.51586, above 0.50. The authors already accepted the construct. A hypothetical sixth loading of 0.10 would reproduce both printed summaries. There is no evidence of such an item.'],
 nursing:['https://pmc.ncbi.nlm.nih.gov/articles/PMC7908233/#ijerph-18-01080-t002','Korean nursing scale · Table 2',
 'Use the FL column and the second CR column from the confirmatory sample of 218. F1 and F3 fall below 0.50 under the standardized model. F1’s upper square root is about 0.6204, below its reported 0.66 correlation with F3. Allowing a different residual mass per construct can reproduce the printed pairs. Request the exact denominator and factor model.'],
 study:['https://www.frontiersin.org/journals/public-health/articles/10.3389/fpubh.2025.1508716/pdf#page=7','Technology adoption survey · Table 4',
 'The text distinguishes exploratory and confirmatory analyses. Treat the loading calculation as illustrative. The item-count test uses only the two reported summaries, assuming a common measurement model.'],
 Plant:['','Planted disagreement','The individual checks both overlap. No three aligned items can produce these two rounded statistics together under the common-residual model.'],
 Control:['','Known compatible inputs','Three loadings of 0.70 imply AVE 0.49 and CR about 0.74242. This is a constructed test with an explicit solution.']
};
const D=2000000n;
const decimal=/^(?:0?\.[0-9]{1,6}|1\.0{1,6})$/;
function box(s,wide){
  if(!decimal.test(s)) throw Error('Enter unsigned decimals between 0 and 1 with 1–6 decimal places. Check signs and reverse coding first.');
  const u=D/(10n**BigInt(s.split('.')[1].length));
  const x=BigInt(s.replace('.',''))*u, d=wide?u:u/2n;
  return [x<d?0n:x-d,x+d>D?D:x+d];
}
const ratio=([n,d])=>Number(n)/Number(d);
const fmt=x=>x.toFixed(6);
function audit(row,wide){
  const n=row.loads.length;
  if(n<2||n>80) throw Error('Enter between 2 and 80 loadings.');
  const xs=row.loads.map(s=>box(s,wide)),a=box(row.ave,wide),c=box(row.cr,wide),k=BigInt(n);
  function corner(j){
    let S=0n,Q=0n;
    for(const x of xs){ S+=x[j]; Q+=x[j]*x[j]; }
    return [[Q,k*D*D],[S*S,S*S+k*D*D-Q]];
  }
  const lo=corner(0),hi=corner(1);
  function metric(label,t,j,cut){
    const [m,p]=lo[j],[M,P]=hi[j];
    const state=t[0]*P>M*D?'Printed higher':t[1]*p<m*D?'Printed lower':'Overlap';
    const above=t[1]<cut&&m*D>cut*p;
    const below=t[0]>cut&&M*D<cut*P;
    return {label,state,printed:t.map(x=>ratio([x,D])),bounds:[ratio(lo[j]),ratio(hi[j])],
      crossing:(above||below)?(above?'Reconstruction above ':'Reconstruction below ')+ratio([cut,D]).toFixed(2):''};
  }
  const L=c[0]*(D-a[1]),B=a[1]*(D-c[0]);
  return {n,wide,metrics:[metric('AVE',a,0,D/2n),metric('CR',c,1,7n*D/10n)],
    ceiling:ratio([k*a[1],D+(k-1n)*a[1]]),floor:ratio([c[0],D]),
    required:Number((L+B-1n)/B)||1,joint:L>k*B};
}
function interval(range,kind,min,span){
  return `<div class="track"><i class="${kind}" style="left:${100*(range[0]-min)/span}%;width:${100*(range[1]-range[0])/span}%"></i></div>`;
}
function plot(m){
  const l=Math.min(m.printed[0],m.bounds[0]),h=Math.max(m.printed[1],m.bounds[1]);
  const pad=(h-l)*.12, start=Math.max(0,l-pad),end=Math.min(1,h+pad);
  return `<div class="metric"><div class="bar"><b>${m.label}</b>
  <strong class="${m.state==='Overlap'?'fit':'warn'}">${m.state}</strong></div>
  ${[['Printed',m.printed,'orange'],['Rebuilt',m.bounds,'teal']].map(([label,range,type])=>
    `<div class="line"><span>${label}</span>${interval(range,type,start,end-start)}
      <span>${range.map(fmt).join(' – ')}</span></div>`).join('')}
  ${m.crossing?`<strong>${m.crossing}</strong>`:''}</div>`;
}
let example,selected,exported;
function render(){
  const raw=$('loads').value.trim(),loads=raw?raw.split(/[\s,;]+/):[];
  const row={loads,ave:$('ave').value.trim(),cr:$('cr').value.trim()};
  const same=JSON.stringify(row.loads)===JSON.stringify(example[selected].loads)&&
    row.ave===example[selected].ave&&row.cr===example[selected].cr;
  const group=codes.includes(selected)?'study':selected.startsWith('F')?'nursing':selected;
  const [url,label,note]=sources[group];
  $('context').innerHTML=same?`<h3>${url?`<a href="${url}">${label} ↗</a>`:label}</h3><p>${note}${$('widen').checked?' This note describes default rounding.':''}</p>`:
    '<h3>Edited inputs</h3><p>These figures are your own scenario. Recheck item membership, coefficient definitions, rounding and model version before drawing conclusions.</p>';
  $('save').disabled=true;
  try {
    const r=audit(row,$('widen').checked);
    const mismatch=r.metrics.some(m=>m.state!=='Overlap');
    const title=r.joint?(mismatch?'The pair exceeds the ceiling.':'Separate checks pass. The pair fails.'):
      mismatch?'The loadings disagree with the report.':'No contradiction detected.';
    $('result').innerHTML=`<div class="tiny">${r.n} items &nbsp; / &nbsp; ${r.wide?'Wider tolerance':'Nearest rounding'}</div>
      <h2>${title}</h2>${r.metrics.map(plot).join('')}
      <p class="hint">Each plot uses its own zoom. Both bars within it share a scale.</p>
      <div class="joint ${r.joint?'fail':''}">
      <b>Joint ceiling ${fmt(r.ceiling)} &nbsp; ${r.joint?'&lt;':'≥'} &nbsp; ${fmt(r.floor)} CR floor</b>
      <p>${r.joint?`The printed pair needs at least <b>${r.required} items</b> under this model. Check the estimator and retained items.`:
         'The item-count bound permits this pair. This test alone cannot verify the reported model.'}</p></div>`;
    exported={origin:same?selected:'edited',source:same?url:null,row,result:r,
      assumption:'Nonnegative standardized loadings, common factor and independent residuals. Conditional arithmetic only.'};
    $('save').disabled=false;
  } catch(err) { $('result').textContent=err.message; }
}
function choose(id){
  selected=id;
  $('case').value=id;
  $('loads').value=example[id].loads.join('  ');
  $('ave').value=example[id].ave;
  $('cr').value=example[id].cr;
  $('widen').checked=false;
  document.querySelectorAll('.switch button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.code===id));
  render();
}
function studies(){
  $('studyrows').innerHTML='<div class="studyhead"><span>Scale</span><span>0.80 – 1.00</span><span>CR / limit</span><span>Min. k</span></div>'+
   codes.map(code=>{
     const row=example[code],r=audit(row,false),x=Number(row.cr),y=r.ceiling;
     return `<button class="pair" data-code="${code}" aria-label="Inspect ${names[code]}, reported ${row.cr}, limit ${fmt(y)}, minimum ${r.required} items">
     <span>${code}</span><span class="connector"><i style="left:${500*(Math.min(x,y)-.8)}%;width:${500*Math.abs(x-y)}%"></i><em style="left:${500*(x-.8)}%"></em><b style="left:${500*(y-.8)}%"></b></span>
     <span>${row.cr} / ${y.toFixed(4)}</span><strong>${r.required}</strong></button>`;
   }).join('');
  $('bars').innerHTML=[['−0.05',800],['−0.01',343],['Unaltered',0],['+0.01',342],['+0.05',800]].map(([x,n])=>
    `<div class="bench"><span>${x}</span><div><i style="width:${n/8}%"></i></div><b>${n} / 800</b></div>`).join('');
}
async function start(){
  const r=await fetch('examples.json');
  if(!r.ok) throw Error('Missing examples');
  example=Object.fromEntries((await r.json()).map(e=>[e.id,e]));
  $('case').innerHTML=Object.keys(names).map(id=>`<option value="${id}">${names[id]}</option>`).join('');
  studies();
  const id=new URLSearchParams(location.search).get('row');
  choose(Object.hasOwn(names,id)?id:'ISQ');
  function pick(code){
    choose(code);
    history.replaceState(null,'','?row='+code+'#test');
    $('test').scrollIntoView();
  }
  $('case').onchange=e=>pick(e.target.value);
  document.querySelectorAll('[data-code]').forEach(b=>b.onclick=()=>pick(b.dataset.code));
  $('inputs').onsubmit=e=>e.preventDefault();
  for(const id of ['ave','cr','loads','widen']) $(id).oninput=render;
  $('reset').onclick=()=>choose(selected);
  $('save').onclick=()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(exported,null,2)],{type:'application/json'}));
    a.download='FraudLib-measurement.json';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),2000);
  };
}
start().catch(e=>{console.error(e);$('result').textContent='Unable to load examples. Refresh or use the linked source data.';});
