// SPDX-License-Identifier: 0BSD
import {audit,SETTINGS,decimal,exact} from './model.mjs';
const byId=id=>document.getElementById(id);
const el=(tag,value,cls)=>{const node=document.createElement(tag);if(value!==undefined)node.textContent=value;if(cls)node.className=cls;return node};
const tuple=d=>[d.n1,d.a1,d.r1,d.n,d.r].join(', ');
const descriptions={
 'selected-reading-fails-limits':'Selected interpretation does not meet the stated endpoint limits. This is an interpretation-specific numerical discrepancy, not a judgment about an actual trial.',
 'printed-row-excluded':'This hypothetical cap excludes the printed row itself; it cannot test the source claim.',
 'comparator-excluded':'The previously published comparator exceeds this hypothetical cap. No conclusion about the capped optimum follows.',
 'no-comparison-witness':'No lower-EN feasible comparator among these two rows for this reading.',
 'conditional-comparison':'Comparator has lower EN and meets the same endpoint limits. Eligibility in the original capped problem is unknown.',
 'lower-en-feasible-comparator':'Comparator is feasible in this selected comparison class and has lower EN. This demonstrates a pairwise improvement, not a global optimum or an error relative to another cap.'
};
function bag(values,digits){
 const dl=el('dl',undefined,'metrics');
 for(const [key,value] of Object.entries(values)){
  const item=el('div',undefined,'metric');item.append(el('dt',key),el('dd',typeof value==='string'?value:decimal(value,digits)));dl.append(item);
 }return dl;
}
function metricCard(title,d,metrics,eligibility,sub){
 const div=el('section',undefined,'cardrow');
 div.append(el('h3',title),el('p','(n₁, a₁, r₁, n, r) = ('+tuple(d)+')','muted'));
 if(sub)div.append(el('p',sub,'muted'));
 div.append(el('p','Cap eligibility: '+eligibility,'tag'));
 div.append(bag({'Type-I error':metrics.alpha,'Power':metrics.power,'Early stop at p₀':metrics.pet,'EN at p₀':metrics.en},6));
 div.append(el('p','Endpoint tests: '+(metrics.meetsAlpha?'type-I met':'type-I not met')+' · '+(metrics.meetsPower?'power met':'power not met'),'muted'));
 const det=el('details');det.append(el('summary','Exact fractions'),el('pre',Object.entries({alpha:metrics.alpha,power:metrics.power,pet:metrics.pet,en:metrics.en}).map(([k,v])=>k+' = '+exact(v)).join('\n')));div.append(det);return div;
}
function render(){
 const mode=byId('scope').value,reading=byId('reading').value;
 byId('cap-wrap').hidden=mode!=='capped';byId('cap').disabled=mode!=='capped';
 const error=byId('error'),results=byId('results');error.hidden=true;results.replaceChildren();
 try{
  const raw=byId('cap').value;
  if(mode==='capped'&&!/^\d{1,3}$/.test(raw))throw Error('Select an integer hypothetical cap between 1 and 100.');
  const scope=mode==='capped'?{mode,cap:Number(raw)}:{mode};
  for(const setting of SETTINGS){
   const r=audit(setting,reading,scope),card=el('article');card.dataset.setting=setting.id;
   card.append(el('h2',setting.id+'% required power'),el('p','Primary label: Optimal · source data retained','tag'));
   const printed=el('div',undefined,'cardrow reported');
   printed.append(el('h3','As printed in Table 2'),bag({'Type-I error':setting.reported.alpha,'Power':setting.reported.power,'Early stop at p₀':setting.reported.pet,'EN at p₀':setting.reported.en},3));
   card.append(printed,metricCard('Recomputed Qin row',setting.printed,r.published,r.printedEligibility,
    reading==='inclusive'?'At least at both efficacy boundaries.':'Strictly more than at both efficacy boundaries.'),
    metricCard('Previously published 2010 comparator',setting.alternative,r.alternative,r.alternativeEligibility,
    'Original notation: '+setting.altOriginal+' · displayed counts translated into inclusive convention.'));
   card.append(el('p',r.matchesPrint?'All four rounded values reproduce the printed row.':'One or more rounded values differ under this reading.','muted'),
    el('p','EN difference (printed − comparator): '+decimal(r.delta,6)+' expected observations under p₀.','muted'),
    el('p',descriptions[r.disposition],'status'));
   results.append(card);
  }
  byId('announcement').textContent='Two benchmark cases recomputed with exact fractions.';
 }catch(e){results.replaceChildren();error.hidden=false;error.textContent=e.message;byId('announcement').textContent='No audit result for invalid assumptions.'}
}
byId('settings').addEventListener('submit',event=>{event.preventDefault();render()});
byId('scope').addEventListener('change',render);byId('reading').addEventListener('change',render);byId('cap').addEventListener('change',render);
render();
