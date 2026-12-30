/* SPDX-License-Identifier: 0BSD
 * Standalone synthetic calibration demonstration, not an empirical FPR study.
 * No networks, real publication images, third-party assets or allegations.
 * Reproduce: node evidence/image-calibration/synthetic.mjs
 */
let seed=82>>>0;
const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const noise=a=>a*(2*random()-1);
const M=4, gauss=x=>Math.exp(-(x*x));
function assert(condition,message){if(!condition)throw new Error(message)}

function strips(n,H,W,kind){
  const h=H+2*M,w=W+2*M;
  return Array.from({length:n},()=>{
    const a=new Float64Array(h*w);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const yy=y-M,xx=x-M;
      const template=kind==="template"?
        50*gauss((yy-5)/1.4)-45*gauss((yy-12)/1.9)
        +40*gauss((xx%63-18)/2)-30*gauss((xx%63-46)/1.4):0;
      a[y*w+x]=128+template+noise(8);
    }
    return {a,h,w};
  });
}
function crop(s,H,W,dx=0,dy=0){
  const a=new Float64Array(H*W);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++)
    a[y*W+x]=s.a[(y+M+dy)*s.w+x+M+dx];
  return a;
}
function pearson(a,b){
  assert(a.length===b.length&&a.length>1,"mismatched or empty crops");
  let n=a.length,sa=0,sb=0,aa=0,bb=0,ab=0;
  for(let i=0;i<n;i++){
    const x=a[i],y=b[i];
    if(!Number.isFinite(x)||!Number.isFinite(y))return null;
    sa+=x;sb+=y;aa+=x*x;bb+=y*y;ab+=x*y;
  }
  const va=aa-sa*sa/n,vb=bb-sb*sb/n;
  if(!(va>0&&vb>0))return null; // constant / numerically degenerate: indeterminate
  const r=(ab-sa*sb/n)/Math.sqrt(va*vb);
  return Number.isFinite(r)?r:null;
}
// An unrounded diagnostic score. Earliest offset wins exact ties.
// This differs deliberately from focus.py's rounded tuple comparison.
function search(a,b,H,W){
  const ac=crop(a,H,W);
  let best=-Infinity,dx=0,dy=0,valid=0,skipped=0;
  for(let x=-4;x<=4;x++)for(let y=-4;y<=4;y++){
    const r=pearson(ac,crop(b,H,W,x,y));
    if(r===null){skipped++;continue}
    valid++;
    if(r>best){best=r;dx=x;dy=y}
  }
  return {r:valid?best:null,dx,dy,ac,bc:valid?crop(b,H,W,dx,dy):null,valid,skipped};
}
function residual(a,H,W){
  const row=new Float64Array(H),col=new Float64Array(W);let total=0;
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
    let v=a[y*W+x];row[y]+=v;col[x]+=v;total+=v;
  }
  return a.map((v,i)=>v-row[Math.floor(i/W)]/W-col[i%W]/H+total/(H*W));
}
function highPass(a,H,W){
  const k=Array.from({length:7},(_,i)=>Math.exp(-((i-3)**2)/(2*1.35**2)));
  const ks=k.reduce((x,y)=>x+y),refl=(i,n)=>i<0?-i:i>=n?2*n-2-i:i;
  const mid=new Float64Array(H*W);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let z=-3;z<=3;z++)
    mid[y*W+x]+=a[y*W+refl(x+z,W)]*k[z+3]/ks;
  const out=a.slice();
  for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let z=-3;z<=3;z++)
    out[y*W+x]-=mid[refl(y+z,H)*W+x]*k[z+3]/ks;
  return out;
}
function quantiles(values){
  const a=values.slice().sort((x,y)=>x-y);
  return {median:a[Math.floor(a.length*.5)],q95:a[Math.floor(a.length*.95)],max:a.at(-1)};
}
function measuredPair(a,b,H,W){
  const z=search(a,b,H,W);
  assert(z.r!==null&&z.valid===81,"unexpected synthetic invalid window");
  return {r:z.r,dx:z.dx,dy:z.dy,res:pearson(residual(z.ac,H,W),residual(z.bc,H,W)),
    hp:pearson(highPass(z.ac,H,W),highPass(z.bc,H,W))};
}
function descendingWeakRank(scores,i){return scores.filter(s=>s>=scores[i]).length}
function conservativeP(target,controls){
  assert(Number.isFinite(target)&&controls.every(Number.isFinite),"invalid rank score");
  return (1+controls.filter(x=>x>=target).length)/(controls.length+1);
}
function rankControl(){
  let multisets=0,thresholds=0;
  for(let n=2;n<=7;n++){
    function visit(v,min){
      if(v.length===n){
        multisets++;
        const rank=v.map((_,i)=>descendingWeakRank(v,i));
        for(let k=0;k<=n;k++){
          assert(rank.filter(r=>r<=k).length<=k,"conservative rank theorem failed");
          thresholds++;
        }
        return;
      }
      for(let x=min;x<=3;x++)visit(v.concat(x),x);
    }
    visit([],0);
  }
  return {multisets,thresholds,violations:0};
}
// review.py concatenates original descriptors then flipped descriptors;
// query slicing at len(d)//2 is not necessarily the original boundary.
function descriptorBoundary(original,flipped){
  const oldPrefix=Math.floor((original+flipped)/2);
  const oldOriginalQueries=Math.min(original,oldPrefix);
  const omitted=original-oldOriginalQueries;
  const flippedQueriesDiscarded=Math.max(0,oldPrefix-original);
  return {original,flipped,oldPrefix,oldOriginalQueries,omitted,flippedQueriesDiscarded,
    recordedBoundaryQueries:original};
}
const descriptorControls=[descriptorBoundary(7,3),descriptorBoundary(3,7),descriptorBoundary(5,5)];
assert(descriptorControls[0].omitted===2,"unequal descriptor omission regression");
assert(descriptorControls[1].omitted===0&&descriptorControls[1].flippedQueriesDiscarded===2,"flipped query filter regression");
assert(descriptorControls[2].omitted===0,"equal descriptor cardinality control");
assert(pearson(new Float64Array([1,1,1]),new Float64Array([1,2,3]))===null,"constant crop must be indeterminate");
const constant={a:new Float64Array(19*56).fill(1),h:19,w:56};
const invalid=search(constant,constant,11,48);
assert(invalid.r===null&&invalid.valid===0&&invalid.skipped===81,"invalid search handling");

const template=strips(6,19,382,"template"),ts=[];
for(let i=0;i<6;i++)for(let j=i+1;j<6;j++)
  ts.push({i,j,...measuredPair(template[i],template[j],19,382)});
const templateSummary={raw:quantiles(ts.map(x=>x.r)),centered:quantiles(ts.map(x=>x.res)),
  highPass:quantiles(ts.map(x=>x.hp)),best:ts.sort((a,b)=>b.r-a.r)[0]};
const nullGroups=[];
for(let i=0;i<150;i++){
  const st=strips(6,11,48,"noise");
  const fixed=pearson(crop(st[0],11,48),crop(st[1],11,48));
  const pair=search(st[0],st[1],11,48).r;let max=-Infinity;
  for(let a=0;a<6;a++)for(let b=a+1;b<6;b++)max=Math.max(max,search(st[a],st[b],11,48).r);
  nullGroups.push({fixed,pair,max});
}
const matched=[];
for(let i=0;i<20;i++){
  const st=strips(6,19,382,"template"),scores=[];
  for(let a=0;a<6;a++)for(let b=a+1;b<6;b++)scores.push(search(st[a],st[b],19,382).r);
  matched.push(Math.max(...scores));
}
// True-copy control: independent base noise, known translation, gain and
// additive perturbation. Seed, search budget and phases are deterministic.
const st=strips(2,19,382,"noise");
for(let y=0;y<st[0].h;y++)for(let x=0;x<st[0].w;x++){
  const xx=x+2,yy=y-3;
  if(xx>=0&&xx<st[1].w&&yy>=0&&yy<st[1].h)
    st[1].a[yy*st[1].w+xx]=.9*st[0].a[y*st[0].w+x]+5+noise(1);
}
const positive=measuredPair(st[0],st[1],19,382);
const report={
  scope:"Synthetic floating-point illustration only; no publication-level evidence or empirical FPR",
  seed:82,scoreVersion:"unrounded Pearson; first offset on tie; no invalid scores",
  template:templateSummary,
  searchNull:{replicates:nullGroups.length,shape:"11x48",fixed:quantiles(nullGroups.map(x=>x.fixed)),
    pairMax:quantiles(nullGroups.map(x=>x.pair)),groupMax:quantiles(nullGroups.map(x=>x.max)),
    countAbovePoint1:["fixed","pair","max"].map(k=>[k,nullGroups.filter(x=>x[k]>.1).length])},
  matchedTemplateRank:{matchedControls:matched.length,observedMax:templateSummary.best.r,
    controlMax:quantiles(matched),conservativeP:conservativeP(templateSummary.best.r,matched)},
  positive,descriptorControls,invalidControl:{valid:invalid.valid,skipped:invalid.skipped},rankControl:rankControl()
};
assert(templateSummary.best.r>.95&&templateSummary.best.hp>.70&&Math.abs(templateSummary.best.res)<.04,
  "shared template artifact stress control");
assert(positive.dx===2&&positive.dy===-3&&positive.r>.98&&positive.res>.98&&positive.hp>.98,"true-copy recovery");
assert(report.searchNull.countAbovePoint1.map(x=>x[1]).join()==="1,89,150","seeded search inflation changed");
assert(report.matchedTemplateRank.conservativeP===3/21,"matched rank calibration changed");
console.log(JSON.stringify(report,null,2));
