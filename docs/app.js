/* SPDX-License-Identifier: 0BSD */
'use strict';
const form=document.getElementById('form'),result=document.getElementById('result'),e=id=>document.getElementById(id);
const interval=(a,b)=>a>b?'∅ (no integers)':a===b?String(a):a+' … '+b;
const verdicts={compatible:'Compatible under assumptions',inconsistent:'Inconsistent under assumptions',rule:'Depends on the rounding rule'};
const reasons={
compatible:()=>'At least one integer aggregate total meets both constraints. This does not authenticate the source.',
inconsistent:()=>'No integer total within the bounds rounds to this mean, whichever way ties are rounded. Check the sample size, range, weights and missing answers against the original report.',
rule:a=>'The total '+a.tie+' falls exactly halfway between two printed values. Rounding half up would not print this mean, but '+(a.k%2n===0n?'rounding half to even, common in R and Python, would.':'another rule for ties could.')+' Ask which rule was used.'};
function run(){try{const data=Object.fromEntries(new FormData(form)),a=FraudAudit.audit(data);result.dataset.kind=a.kind;e('verdict').textContent=verdicts[a.kind];e('why').textContent=reasons[a.kind](a);e('rounded').textContent=interval(a.rawLow,a.rawHigh);e('bounds').textContent=interval(a.physicalLow,a.physicalHigh);e('overlap').textContent=interval(a.low,a.high)+' · '+a.count+' possible';}catch(err){result.dataset.kind='unknown';e('verdict').textContent='Missing or invalid context';e('why').textContent=err.message;for(const id of ['rounded','bounds','overlap'])e(id).textContent='—';}}
form.addEventListener('submit',ev=>{ev.preventDefault();run()});form.addEventListener('input',run);
const examples={bad:['3','0','5','1.1'],ok:['3','0','5','1.3'],tie:['2','0','1','1'],rule:['8','0','5','2.12']};
document.querySelectorAll('[data-example]').forEach(btn=>btn.addEventListener('click',()=>{const values=examples[btn.dataset.example];['n','lo','hi','mean'].forEach((name,i)=>form.elements.namedItem(name).value=values[i]);run()}));run();
