// SPDX-License-Identifier: 0BSD
// Independent small-state oracles. Run with node scripts/calibration.test.cjs.
"use strict";
const api = require("../docs/calibration/model.js");
function check(ok, message) {
  if (!ok) throw new Error(message);
}
function rejects(fn) {
  try { fn(); } catch (e) { if (e instanceof RangeError) return; throw e; }
  throw new Error("Expected invalid input to be rejected");
}
const counters = {matrices:0, extrema:0, boxes:0, portfolios:0, voting:0};
function* tuples(length, base) {
  if (!length) { yield []; return; }
  for (const rest of tuples(length-1, base))
    for (let i = 0; i < base; ++i) yield [i, ...rest];
}
// Exhaust all binary matrices. Group by actual marginals, then close
// downward by testing all dominated marginals for each proposed cap.
for (let n = 1; n <= 5; ++n) for (let m = 1; m <= 4 && n*m <= 16; ++m) {
  const outcomes = new Map();
  for (let mask = 0; mask < 2 ** (n*m); ++mask) {
    counters.matrices++;
    const marg = Array(m).fill(0);
    const tails = Array(m).fill(0);
    for (let i=0; i<n; ++i) {
      let votes = 0;
      for (let j=0; j<m; ++j) {
        const bit = (mask >> (i*m+j)) & 1;
        votes += bit; marg[j] += bit;
      }
      for (let k=0; k<votes; ++k) tails[k]++;
    }
    const key = marg.join();
    if (!outcomes.has(key)) outcomes.set(key, {marg, max:Array(m).fill(0)});
    const {max} = outcomes.get(key);
    tails.forEach((v,k) => { max[k] = Math.max(v,max[k]); });
  }
  for (const caps of tuples(m,n+1)) {
    const best = Array(m).fill(0);
    for (const {marg,max} of outcomes.values())
      if (marg.every((x,j)=>x<=caps[j])) max.forEach((v,k)=>{best[k]=Math.max(v,best[k]);});
    for (let k=1; k<=m; ++k) {
      const result = api.simultaneous({population:n, threshold:k, caps:caps.join(" ")});
      check(result.maximum === BigInt(best[k-1]), "Wrong optimum");
      const matrix = api.preview(result);
      check(matrix.length === best[k-1], "Wrong witness size");
      check(matrix.every(row=>row.length===m && row.reduce((s,v)=>s+v,0)>=k), "Wrong row");
      check(caps.every((c,j)=>matrix.reduce((s,row)=>s+row[j],0)<=c), "Wrong column");
      check(result.nextSupply === null || result.nextSupply < result.nextRequired, "No obstruction");
      counters.extrema++;
    }
  }
}
const big = api.simultaneous({population:"1000000000000000000000",threshold:"1000000",caps:"73*1000000"});
check(big.maximum === 73n && big.bins.length===1, "Compressed arithmetic");
const mixed = api.simultaneous({population:9, threshold:3, caps:"1*3,4*2,2"});
check(JSON.stringify(api.preview(mixed)) === JSON.stringify(api.preview(
  api.simultaneous({population:9, threshold:3, caps:"1 1 1 4 4 2"}))), "Group offsets");
const intervals = n => Array.from({length:n+1}, (_,j)=>Array.from({length:j+1},(_,i)=>[i,j])).flat();
for (let n=1; n<=5; ++n) {
  const choices = intervals(n);
  for (const [pl,pu] of choices) for (const [sl,su] of choices)
    for (const [fl,fu] of choices) for (let a=0; a<=n; ++a) {
      const at = p => {
        for(let s=sl;s<=su;s++) for(let f=fl;f<=fu;f++) {
          const mass = p*s+(n-p)*f;
          if (!mass || a*mass > n*p*s) return false;
        }
        return true;
      };
      const out = api.precision({scale:n,prevalence:pl+".."+pu,sensitivity:sl+".."+su,
        falseRate:fl+".."+fu,goal:a});
      let ok = true, first = null;
      for (let p=0; p<=n; p++) {
        const meets = at(p);
        if (pl<=p && p<=pu && !meets) ok = false;
        if (meets && first===null) first = BigInt(p);
      }
      check(out.meets===ok && out.first===first, "Wrong precision or inverse threshold");
      counters.boxes++;
    }
}
for (let k=1;k<=3;k++) for (const u of tuples(3,4)) for (const v of tuples(3,4)) {
  const r = api.voting({population:3,threshold:k,caps:u.join(),misses:v.join(),prevalence:1,goal:2});
  const f=Number(r.alarms.maximum), s=3-Number(r.misses.maximum);
  check(r.ppv.meets === (s>0 && 3*s>=2*(s+2*f)), "Conditional panel mismatch");
  counters.voting++;
}
let seed = 17;
const rand = n => (seed = (Math.imul(seed,1664525)+1013904223)>>>0) % n;
for (let trial=0; trial<1000; ++trial) {
  const budget = rand(21);
  const rows = Array.from({length:1+rand(9)}, () => {
    const [a,b,c] = [rand(11), rand(11), rand(11)].sort((x,y)=>x-y);
    return [rand(11), a, b-a, c-b, 10-c, rand(6), rand(6)];
  });
  const r = api.review({budget, items:rows.map(x=>x.join(" ")).join("\n")});
  const gains = rows.map(([,tp,fp,fn,tn,x,y])=>{
    const L = (tp+fn)*x, R = (fp+tn)*y;
    return Math.min(L,R)-Math.min(L,R,tp*x+tn*y,fp*y+fn*x);
  });
  let best = 0;
  for (let mask=0; mask<1<<rows.length; ++mask) {
    let cost=0, gain=0;
    rows.forEach(([c],i)=>{if ((mask>>i)&1) {cost+=c;gain+=gains[i];}});
    if (cost<=budget) best=Math.max(best,gain);
  }
  check(BigInt(best)===r.gain && r.spend<=BigInt(budget), "Suboptimal review");
  check(new Set(r.selected).size===r.selected.length, "Duplicate review");
  check(BigInt(r.selected.reduce((s,id)=>s+rows[id-1][0],0))===r.spend, "Wrong spend");
  check(r.selected.reduce((s,id)=>s+gains[id-1],0)===best, "Missing witness");
  counters.portfolios++;
}
const ex = api.review({budget:10, items:"4 8 1 2 9 1 1\n5 9 1 1 9 1 1\n5 9 1 1 9 1 1"});
check(ex.gain===16n && ex.selected.join()==="2,3", "Greedy trap");
check(api.anytime({mass:103,capital:103,boundary:20}).hit===5n, "Finite rounding");
check(api.anytime({mass:5,capital:50,boundary:2}).hit===5n, "Saturation");
rejects(()=>api.simultaneous({population:0,threshold:1,caps:"0"}));
rejects(()=>api.simultaneous({population:2,threshold:1,caps:"2*0"}));
rejects(()=>api.precision({scale:100,prevalence:"50..1",sensitivity:50,falseRate:10,goal:10}));
rejects(()=>api.voting({population:2,threshold:1,caps:"1 1",misses:"1",prevalence:1,goal:1}));
rejects(()=>api.review({budget:0,items:"0 1 2 3 4 5 6\n0 1 2 3 5 5 6"}));
rejects(()=>api.anytime({mass:1,capital:1,boundary:0}));
console.log("Calibration controls passed",counters);
