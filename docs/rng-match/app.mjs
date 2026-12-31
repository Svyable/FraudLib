// SPDX-License-Identifier: 0BSD
import {parseRows,affineFeasibility,midpointLeastSquares,format,parseAlarmBounds,unionBudget} from './model.mjs';
const $=id=>document.getElementById(id);
const el=(tag,text='',cls='')=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n};
const examples={leastSquares:'0, -6, 6\n1, -6, 6\n2, 14, 26',noFit:'0, 0, 0\n1, 0, 0\n2, 20, 20',repeat:'1, 0, 1\n1, 2, 3',negative:'0, 3, 3\n1, 2, 2\n2, 1, 1'};
const statuses={illustrative:'Illustrative synthetic example — no empirical allegation.',uncertain:'Uncertain context — numerical compatibility cannot establish whether the model applies.',raw:'Raw records and stated procedure needed — no interpretation or finding asserted.'};
function boundText(b,kind){return b?kind+' '+format(b.value)+' (ordered rows '+b.pair.join(', ')+')':kind==='lower'?'lower unbounded':'upper unbounded'}
function card(title,cls){const r=el('article','','result '+cls);r.append(el('h3',title));return r}
function fit(){
 $('fit-error').textContent='';$('fit-result').replaceChildren();
 try{
  const rows=parseRows($('rows').value),r=affineFeasibility(rows),ls=midpointLeastSquares(rows);
  const box=el('div','','comparison'),exact=card(r.feasible?'Compatible with this model':'No fit under this model',r.feasible?'fit':'nofit');
  if(r.feasible){
   exact.append(el('p','Witness a = '+format(r.a)+', b = '+format(r.b),'metric'),el('p','Slope interval: '+boundText(r.lower,'lower')+'; '+boundText(r.upper,'upper')),el('p','Every row rechecked against the exact rational witness.'));
   const list=el('div','','rows');for(let i=0;i<rows.length;i++)list.append(el('div','Row '+(i+1)+': '+format(rows[i].l)+' ≤ '+format(r.predictions[i])+' ≤ '+format(rows[i].u),'row'));exact.append(list);
  }else if(r.reason==='same-x-disjoint'){
   exact.append(el('p','Incompatible intervals at equal x: ordered rows '+r.pair.join(', ')+'.','metric'));
  }else{
   exact.append(el('p','Required lower slope '+format(r.lower.value)+' exceeds required upper slope '+format(r.upper.value)+'.','metric'),el('p',boundText(r.lower,'lower')+'; '+boundText(r.upper,'upper')));
  }
  const diag=card('Midpoint least squares','');
  diag.append(el('p','a = '+format(ls.a)+', b = '+format(ls.b),'metric'),el('p','Largest absolute center residual: '+format(ls.maxResidual)),el('p',ls.fit?'Least-squares candidate satisfies every interval.':'Least-squares candidate misses at least one interval.'),el('p',ls.singular?'Constant x: using the constant least-squares representative.':'Ordinary unweighted fit to interval midpoints.','note'));
  if(r.feasible&&!ls.fit)diag.append(el('p','Synthetic false negative of the least-squares fit rule: the exact interval witness exists despite the missed least-squares candidate.','metric'));
  box.append(exact,diag);$('fit-result').append(box,el('p','Compatibility is model-only. Neither result determines empirical provenance, randomness, authorship, error or misconduct.','note'));
 }catch(e){$('fit-error').textContent='Cannot evaluate: '+e.message;}
}
function budget(){
 $('budget-error').textContent='';$('budget-result').replaceChildren();
 try{
  const b=parseAlarmBounds($('bounds').value),r=unionBudget(b),box=card('Conditional bound only','');
  box.append(el('p','Σ assumed bounds = '+format(r.total),'metric'),el('p','Union probability at most '+format(r.cap),'metric'),el('p','For '+b.length+' supplied bounds; valid only if each is a true conditional upper bound for the same fixed context. No independence or calibration assumed.'));
  $('budget-result').append(box);
 }catch(e){$('budget-error').textContent='Cannot evaluate: '+e.message;}
}
$('fit-form').addEventListener('submit',e=>{e.preventDefault();fit()});$('budget-form').addEventListener('submit',e=>{e.preventDefault();budget()});
for(const b of document.querySelectorAll('[data-example]'))b.addEventListener('click',()=>{$('rows').value=examples[b.dataset.example];fit()});
$('semantics').addEventListener('change',()=>{$('semantic-result').textContent=statuses[$('semantics').value]});
fit();budget();
