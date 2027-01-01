// SPDX-License-Identifier: 0BSD
import test from 'node:test';
import assert from 'node:assert/strict';
import {fraction,compare,decimal,exact,evaluate,eligibility,limits,audit,SETTINGS} from './model.mjs';

test('Qin primary rows stay unchanged; all four printed rounded values reproduced',()=>{
 const expected=[
  ['383336658484072353/15625000000000000','5906723483552001/250000000000000','203388779193/274877906944'],
  ['69658829013425447675441759/2000000000000000000000000','8671300144306396664873721/250000000000000000000000','62218662137615433/72057594037927936']
 ];
 for(let i=0;i<SETTINGS.length;i++){
  const s=SETTINGS[i],r=audit(s,'inclusive',{mode:'unknown'}),strict=audit(s,'strict',{mode:'uncapped'});
  assert.equal(r.matchesPrint,true);assert.equal(r.feasible,true);
  assert.equal(exact(r.published.en),expected[i][0]);assert.equal(exact(r.alternative.en),expected[i][1]);
  assert.equal(exact(strict.published.power),expected[i][2]);assert.equal(strict.published.meetsPower,false);
  assert.equal(strict.disposition,'selected-reading-fails-limits');assert.equal(r.disposition,'conditional-comparison');
  assert.equal(decimal(r.alternative.en,1),s.altEN);
  assert.ok(r.simon.meetsAlpha&&r.simon.meetsPower&&compare(r.simon.en,r.published.en)<0);
 }
});

test('cap changes eligibility, never arithmetic or original row',()=>{
 for(const s of SETTINGS){
  const unknown=audit(s,'inclusive',{mode:'unknown'}),below=audit(s,'inclusive',{mode:'capped',cap:s.printed.n-1});
  const narrow=audit(s,'inclusive',{mode:'capped',cap:s.alternative.n-1});
  const enough=audit(s,'inclusive',{mode:'capped',cap:s.alternative.n});
  const noCap=audit(s,'inclusive',{mode:'uncapped'});
  assert.equal(unknown.printedEligibility,'unknown');assert.equal(below.disposition,'printed-row-excluded');
  assert.equal(narrow.disposition,'comparator-excluded');assert.equal(enough.disposition,'lower-en-feasible-comparator');
  assert.equal(noCap.disposition,'lower-en-feasible-comparator');
  assert.deepEqual(narrow.published,enough.published);assert.deepEqual(narrow.alternative,enough.alternative);
  assert.throws(()=>eligibility(s.printed,{mode:'capped',cap:0}));
 }
});

// Independent exact word enumerator: no binomial coefficients or convolution.
function wordOracle(d,p,mode){
 let rejected=0n,early=0n,used=0n,den=p.den**BigInt(d.n);
 for(let mask=0;mask<(1<<d.n);mask++){
  let x=0,y=0,w=1n;
  for(let i=0;i<d.n;i++){
   const hit=Boolean(mask&(1<<i));w*=hit?p.num:p.den-p.num;
   if(hit){if(i<d.n1)x++;else y++}
  }
  let outcome='continue';
  if(x<=d.a1)outcome='futility';
  else if(mode==='strict'?x>d.r1:x>=d.r1)outcome='efficacy';
  if(outcome!=='continue')early+=w;
  if(outcome==='efficacy'||(outcome==='continue'&&(mode==='strict'?x+y>d.r:x+y>=d.r)))rejected+=w;
  used+=w*BigInt(outcome==='continue'?d.n:d.n1);
 }
 return {reject:fraction(rejected,den),pet:fraction(early,den),en:fraction(used,den)};
}
test('independent exhaustive word oracle on small synthetic trials, including p=0 and p=1',()=>{
 let controls=0;
 for(let n=2;n<=6;n++)for(let n1=1;n1<n;n1++)for(let a1=0;a1<=n1;a1++)
 for(let r1=a1+1;r1<=n1+1;r1++)for(let r=0;r<=n+1;r++)
 for(const p of [fraction(0n),fraction(1n,3n),fraction(1n,2n),fraction(1n)])
 {
  const d={n1,a1,r1,n,r};
  assert.deepEqual(evaluate(d,p,'inclusive'),wordOracle(d,p,'inclusive'));controls++;
  // Strict reading at the shifted boundaries implements exactly the same decisions.
  if(r>0){
   const strict={...d,r1:r1-1,r:r-1};
   const got=evaluate(strict,p,'strict');
   assert.deepEqual(got,wordOracle(strict,p,'strict'));
   assert.deepEqual(got,evaluate(d,p,'inclusive'));controls++;
  }
 }
 assert.ok(controls>1000);console.log('exact synthetic word controls:',controls);
});

test('invalid inputs fail closed; probability and strict/inclusive boundaries explicit',()=>{
 assert.throws(()=>evaluate({n1:0,a1:0,r1:1,n:2,r:1},fraction(1n,2n)));
 assert.throws(()=>evaluate({n1:1,a1:0,r1:0,n:2,r:1},fraction(1n,2n)));
 assert.throws(()=>evaluate({n1:1,a1:0,r1:1,n:2,r:1},fraction(2n)));
 assert.throws(()=>evaluate({n1:1,a1:0,r1:1,n:2,r:1},fraction(1n,2n),'ambiguous'));
 assert.throws(()=>audit(SETTINGS[0],'unknown',{mode:'uncapped'}));
});
