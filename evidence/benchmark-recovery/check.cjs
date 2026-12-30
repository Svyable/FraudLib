'use strict';
// SPDX-License-Identifier: 0BSD
// Exact integer arithmetic in printed score units, not a statistical test.
// q denotes the probability assigned to the second undominated row.
function requireSafeInteger(x) {
  if (!Number.isSafeInteger(x)) throw new Error('unsafe integer');
  return x;
}
function inspectMatrix(scores, rounding = 0) {
  if (![0, 1].includes(rounding)) throw new Error('rounding: 0 or 1 difference unit');
  if (!Array.isArray(scores) || scores.length < 2 || !Array.isArray(scores[0]) ||
      !scores[0].length || scores.some(r => !Array.isArray(r) || r.length !== scores[0].length ||
        r.some(x => !Number.isSafeInteger(x) || x < 0 || x > 1000)))
    throw new Error('expected rectangular nonnegative tenths-of-percent matrix (0...1000)');
  if (rounding && scores.some(r=>r.some(x=>x===0||x===1000)))
    throw new Error('rounded exact certificate requires interior score intervals');
  // Replacing a dominated row by a dominating row never increases regret.
  // In the rounding regime a pairwise score difference may vary by at most one unit.
  const dominates = (i, j) => i !== j && scores[i].every((x,k) => x-scores[j][k] >= rounding)
      && scores[i].some((x,k) => x-scores[j][k] > rounding);
  const survivors = scores.map((_,i)=>i).filter(i=>!scores.some((_,j)=>dominates(j,i)));
  if (survivors.length !== 2) return {status:'blocked',survivors};
  const [first,second] = survivors;
  const d = scores[first].map((x,j)=>scores[second][j]-x);
  const a = Math.max(...d) + rounding;
  const b = -Math.min(...d) + rounding;
  // This routine requires strict opposition in all permitted rounding realizations.
  if (Math.max(...d) <= rounding || -Math.min(...d) <= rounding)
    return {status:'blocked',survivors};
  const denominator = a+b;
  // Regret max(a*(1-q), b*q) in tenths of a pp: optimal q=a/(a+b).
  return {status:'exact',survivors,a,b,qNumerator:a,qDenominator:denominator,
    regretNumerator:requireSafeInteger(a*b),regretDenominator:requireSafeInteger(10*denominator)};
}
function enumerate(scores, denominator) {
  if (!Number.isSafeInteger(denominator) || denominator < 1 || denominator > 40)
    throw new Error('small grid denominator required');
  const oracle = scores[0].map((_,j)=>Math.max(...scores.map(r=>r[j])));
  let checked=0,best=Infinity,witness=null,ties=0;
  function go(prefix,remainder,i) {
    if (i === scores.length-1) {
      const w=[...prefix,remainder];
      const worst=Math.max(...oracle.map((v,j)=>denominator*v-
        w.reduce((s,n,k)=>s+n*scores[k][j],0)));
      requireSafeInteger(worst); checked++;
      if (worst < best) { best=worst; witness=w; ties=1; }
      else if (worst === best) ties++;
      return;
    }
    for (let n=0;n<=remainder;n++) go([...prefix,n],remainder-n,i+1);
  }
  go([],denominator,0);
  return {oracle,checked,best,denominator:10*denominator,witness,ties};
}
function controls(data, runEnumeration=true) {
  const scores=data.scores;
  const fail=s=>{throw new Error(s)};
  const check=(a,b,s)=>{if(JSON.stringify(a)!==JSON.stringify(b))fail(s)};
  const nominal=inspectMatrix(scores,0), robust=inspectMatrix(scores,1);
  // Ascending row order: first FLYP+WiSE-FT, second CLIPood.
  // Thus q=28/33 and q_robust=29/35 (CLIPood); complements choose FLYP+WiSE-FT.
  check(nominal,{status:'exact',survivors:[2,6],a:28,b:5,qNumerator:28,qDenominator:33,
    regretNumerator:140,regretDenominator:330},'nominal certificate');
  check(robust,{status:'exact',survivors:[2,6],a:29,b:6,qNumerator:29,qDenominator:35,
    regretNumerator:174,regretDenominator:350},'rounding certificate');
  // Exact dual certificate: domain weights 28/33 Clipart +5/33 Infograph.
  const oracle=scores[0].map((_,j)=>Math.max(...scores.map(r=>r[j])));
  check(oracle,[781,547,725,207,857,699],'oracle');
  check(scores.map(r=>28*(oracle[0]-r[0])+5*(oracle[1]-r[1])),
    [849,624,140,990,605,771,140],'dual prices');
  // Countervailing objectives. These are numerator/denominator pairs in percentage points.
  const meanC = scores[6].reduce((s,v)=>s+v,0);
  const meanF = scores[2].reduce((s,v)=>s+v,0);
  const mixedMean = 28*meanC+5*meanF;
  check([meanC,meanF,mixedMean],[3811,3717,125293],'sum of reported domain scores');
  const worstC=Math.min(...scores[6]);
  const bestPureWorst=Math.max(...scores.map(r=>Math.min(...r)));
  const mixedWorst=Math.min(...scores[6].map((v,j)=>28*v+5*scores[2][j]));
  check([worstC,bestPureWorst,mixedWorst],[207,207,6796],'absolute worst-domain objective');
  if (!(mixedMean < 33*meanC && mixedWorst < 33*worstC)) fail('countervailing losses missing');
  // Synthetic robust, incompatible and boundary controls.
  check(inspectMatrix([[90,70],[80,100],[60,60]],0),
    {status:'exact',survivors:[0,1],a:30,b:10,qNumerator:30,qDenominator:40,
      regretNumerator:300,regretDenominator:400},'synthetic two-row tradeoff');
  check(inspectMatrix([[900,0,0],[0,900,0],[0,0,900]],0),
    {status:'blocked',survivors:[0,1,2]},'three incomparable rows blocked');
  check(inspectMatrix([[10,9],[9,10]],1),
    {status:'blocked',survivors:[0,1]},'rounding sign boundary blocked');
  const grid=runEnumeration ? enumerate(scores,33) : null;
  if (grid) check(grid,{oracle,checked:3262623,best:140,denominator:330,
    witness:[0,0,5,0,0,0,28],ties:1},'independent exhaustive grid');
  return {nominal,robust,grid,countervailing:{
    meanC:[meanC,60],meanF:[meanF,60],meanMixed:[mixedMean,1980],
    worstC:[worstC,10],worstMixed:[mixedWorst,330]}};
}
module.exports={inspectMatrix,enumerate,controls};
if(require.main===module) {
  const data=require('./case.json');
  console.log(JSON.stringify(controls(data,!process.argv.includes('--quick')),null,2));
}
