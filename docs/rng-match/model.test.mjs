// SPDX-License-Identifier: 0BSD
import test from 'node:test';import assert from 'node:assert/strict';
import {rational,parseRational,format,parseRows,affineFeasibility,midpointLeastSquares,parseAlarmBounds,unionBudget,cmp,sub,div,mul} from './model.mjs';
const fmt=format;
test('exact decimal and fractional arithmetic, sign, canonicalization, malformed inputs',()=>{
 for(const [s,v] of [['-0.125','-1/8'],['+.50','1/2'],['0/123','0'],['-12/18','-2/3'],['3.000','3'],['-0','0']])assert.equal(fmt(parseRational(s)),v);
 for(const s of ['1e3','NaN','1/0','1/-2','1.','a','1000000000000','0.1234567890123',''])assert.throws(()=>parseRational(s));
 for(const rows of ['','0,1','0,2,1','0,1,2,3',Array(41).fill('0,0,0').join('\n')])assert.throws(()=>parseRows(rows));
});
test('exact interval witness beats midpoint least squares on synthetic miss',()=>{
 const rows=parseRows('0,-6,6\n1,-6,6\n2,14,26');const r=affineFeasibility(rows),ls=midpointLeastSquares(rows);
 assert.equal(r.feasible,true);assert.deepEqual([fmt(r.a),fmt(r.b)],['-2','8']);assert.deepEqual(r.predictions.map(fmt),['-2','6','14']);
 assert.equal(ls.fit,false);assert.deepEqual([fmt(ls.a),fmt(ls.b),fmt(ls.maxResidual)],['-10/3','10','20/3']);
});
test('closed endpoints, repeated x, negative slope, and direct contradiction certificates',()=>{
 const exact=affineFeasibility(parseRows('0,3,3\n1,2,2\n2,1,1'));assert.equal(exact.feasible,true);assert.equal(fmt(exact.b),'-1');assert.equal(cmp(exact.lower.value,exact.upper.value),0);
 const repeat=affineFeasibility(parseRows('1,0,1\n1,2,3'));assert.equal(repeat.feasible,false);assert.equal(repeat.reason,'same-x-disjoint');
 assert.equal(affineFeasibility(parseRows('1,0,1\n1,1,3')).feasible,true); // closed touching endpoints
 const none=affineFeasibility(parseRows('0,0,0\n1,0,0\n2,20,20'));assert.equal(none.reason,'slope-conflict');assert.equal(cmp(none.lower.value,none.upper.value),1);
 const one=affineFeasibility(parseRows('1/3,-2/7,2/7'));assert.equal(one.feasible,true);assert.equal(one.lower,null);assert.equal(one.upper,null);
 assert.equal(midpointLeastSquares(parseRows('2,0,2\n2,1,3')).singular,true);
});
test('independent small vertex-enumeration oracle across all 5832 three-row integer interval configurations',()=>{
 const q=x=>rational(BigInt(x));const options=[];
 for(const x of [-1,0,1])for(const l of [-1,0,1])for(const u of [-1,0,1])if(l<=u)options.push({x:q(x),l:q(l),u:q(u)});
 // Candidate slopes from all endpoint line intersections, plus zero.
 // Test intercept interval independently at each candidate. Any nonempty feasible slope interval
 // either contains zero or has a boundary at an intersection.
 function oracle(rows){
  const bs=[q(0)];for(const i of rows)for(const j of rows)if(cmp(i.x,j.x)!==0)for(const a of [i.l,i.u])for(const b of [j.l,j.u])bs.push(div(sub(a,b),sub(i.x,j.x)));
  return bs.some(b=>{
   const lower=rows.map(r=>sub(r.l,mul(b,r.x))).sort(cmp).at(-1);
   const upper=rows.map(r=>sub(r.u,mul(b,r.x))).sort(cmp)[0];
   return cmp(lower,upper)<=0;
  });
 }
 let total=0,repeated=0,feasible=0;
 for(const x of options)for(const y of options)for(const z of options){
  const rows=[x,y,z],r=affineFeasibility(rows),expected=oracle(rows);assert.equal(r.feasible,expected);
  total++;if(new Set(rows.map(r=>fmt(r.x))).size<3)repeated++;if(r.feasible){feasible++;assert.ok(r.predictions.every((p,i)=>cmp(rows[i].l,p)<=0&&cmp(p,rows[i].u)<=0));}
 }
 assert.equal(total,5832);console.log('exact oracle:',{total,repeated,feasible});
});
test('union bound independent of dependence assumptions, cap at 1, input validity',()=>{
 assert.deepEqual([fmt(unionBudget(parseAlarmBounds('1/10, 1/10')).total),fmt(unionBudget(parseAlarmBounds('1/10, 1/10')).cap)],['1/5','1/5']);
 assert.equal(fmt(unionBudget(parseAlarmBounds('3/4, 3/4')).cap),'1');assert.equal(fmt(unionBudget(parseAlarmBounds('0')).cap),'0');
 for(const s of ['','-0.1','1.01','1/0',Array(51).fill('0').join(',')])assert.throws(()=>parseAlarmBounds(s));
});
