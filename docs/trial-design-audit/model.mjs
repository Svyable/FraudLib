// SPDX-License-Identifier: 0BSD
// Independently implemented integer convolution and joint-count audit.
// No patient records, fitted model, floating-point decisions, or external requests.
const need=(ok,msg)=>{if(!ok)throw new Error(msg)};
const abs=x=>x<0n?-x:x;
const gcd=(a,b)=>{a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a};
export function fraction(num,den=1n){
  need(typeof num==='bigint'&&typeof den==='bigint'&&den>0n,'Expected integer numerator and positive denominator.');
  const g=gcd(num,den);return Object.freeze({num:num/g,den:den/g});
}
export const compare=(a,b)=>a.num*b.den<b.num*a.den?-1:a.num*b.den>b.num*a.den?1:0;
export const subtract=(a,b)=>fraction(a.num*b.den-b.num*a.den,a.den*b.den);
export const exact=a=>a.num+'/'+a.den;
export function decimal(a,digits=6){
  need(Number.isInteger(digits)&&digits>=0&&digits<=12,'Invalid decimal precision.');
  const scale=10n**BigInt(digits);
  const q=(2n*abs(a.num)*scale+a.den)/(2n*a.den);
  const s=String(q).padStart(digits+1,'0');
  return (a.num<0n?'-':'')+(digits?s.slice(0,-digits)+'.'+s.slice(-digits):s);
}
function validateProbability(p){
  need(p&&typeof p.num==='bigint'&&typeof p.den==='bigint'&&p.den>0n&&p.num>=0n&&p.num<=p.den,'Invalid exact probability.');
}
function validateDesign(d,reading){
  need(reading==='inclusive'||reading==='strict','Unknown threshold interpretation.');
  need(d&&['n1','a1','r1','n','r'].every(k=>Number.isSafeInteger(d[k])),'Design counts must be integers.');
  need(d.n1>=1&&d.n>d.n1&&d.n<=100,'Expected 1 ≤ n1 < n ≤ 100.');
  need(d.a1>=0&&d.r1>=0&&d.r>=0&&d.r<=d.n+1,'Invalid response boundary.');
  const end=d.r1+(reading==='strict'?1:0);
  need(d.a1<end&&end<=d.n1+1,'Early stop boundaries must define a disjoint partition.');
}
// Integer coefficients of (v-u + u z)^m, using successive Bernoulli convolution.
export function countWeights(m,p){
  validateProbability(p);
  need(Number.isSafeInteger(m)&&m>=0&&m<=100,'Invalid stage size.');
  let w=[1n];
  for(let step=0;step<m;step++){
    const next=Array(w.length+1).fill(0n);
    for(let k=0;k<w.length;k++){
      next[k]+=w[k]*(p.den-p.num);
      next[k+1]+=w[k]*p.num;
    }
    w=next;
  }
  return w;
}
// Count all potential stage-two responses, even when enrollment stops early.
// Their summed probability is 1; enrollment is n1 only on early stops.
export function evaluate(d,p,reading='inclusive'){
  validateDesign(d,reading);validateProbability(p);
  const w=countWeights(d.n1,p),v=countWeights(d.n-d.n1,p);
  let reject=0n,early=0n,nSum=0n,total=0n;
  for(let x=0;x<w.length;x++)for(let y=0;y<v.length;y++){
    const weight=w[x]*v[y];
    const futile=x<=d.a1;
    const efficacy=reading==='inclusive'?x>=d.r1:x>d.r1;
    const stop=futile||efficacy;
    const final=reading==='inclusive'?x+y>=d.r:x+y>d.r;
    total+=weight;
    if(efficacy||(!futile&&!efficacy&&final))reject+=weight;
    if(stop)early+=weight;
    nSum+=weight*BigInt(stop?d.n1:d.n);
  }
  const denominator=p.den**BigInt(d.n);
  need(total===denominator,'Joint count distribution does not normalize.');
  return Object.freeze({reject:fraction(reject,denominator),pet:fraction(early,denominator),en:fraction(nSum,denominator)});
}
const p0=fraction(3n,10n),p1=fraction(1n,2n),alpha=fraction(1n,20n);
const freezeDesign=(n1,a1,r1,n,r)=>Object.freeze({n1,a1,r1,n,r});
const set=(id,beta,printed,reported,alternative,altOriginal,altEN,simon)=>Object.freeze({
  id,p0,p1,alpha,beta,printed:Object.freeze(printed),reported:Object.freeze(reported),
  alternative:Object.freeze(alternative),altOriginal,altEN,simon:Object.freeze(simon)
});
export const SETTINGS=Object.freeze([
  set('80',fraction(1n,5n),freezeDesign(18,6,11,42,18),
    {alpha:'0.046',power:'0.803',pet:'0.728',en:'24.5'},
    freezeDesign(15,5,12,46,19),'(5 11)/15, 18/46','23.6',freezeDesign(15,5,16,46,19)),
  set('90',fraction(1n,10n),freezeDesign(25,8,14,56,23),
    {alpha:'0.047',power:'0.900',pet:'0.683',en:'34.8'},
    freezeDesign(24,8,15,63,25),'(8 14)/24, 24/63','34.7',freezeDesign(24,8,25,63,25))
]);
export function limits(d,setting,reading){
  const underNull=evaluate(d,setting.p0,reading),underAlt=evaluate(d,setting.p1,reading);
  return Object.freeze({alpha:underNull.reject,power:underAlt.reject,pet:underNull.pet,en:underNull.en,
    meetsAlpha:compare(underNull.reject,setting.alpha)<=0,
    meetsPower:compare(underAlt.reject,subtract(fraction(1n),setting.beta))>=0});
}
export function eligibility(d,scope){
  need(scope&&['unknown','uncapped','capped'].includes(scope.mode),'Select a valid scope.');
  if(scope.mode==='unknown')return 'unknown';
  if(scope.mode==='uncapped')return 'eligible';
  need(Number.isSafeInteger(scope.cap)&&scope.cap>=1&&scope.cap<=100,'Hypothetical cap must be an integer from 1 to 100.');
  return d.n<=scope.cap?'eligible':'excluded';
}
export function audit(setting,reading,scope){
  const published=limits(setting.printed,setting,reading);
  const alternative=limits(setting.alternative,setting,'inclusive');
  const simon=limits(setting.simon,setting,'inclusive');
  const printedEligibility=eligibility(setting.printed,scope),alternativeEligibility=eligibility(setting.alternative,scope);
  const lowerEN=compare(alternative.en,published.en)<0;
  const feasible=published.meetsAlpha&&published.meetsPower&&alternative.meetsAlpha&&alternative.meetsPower;
  let disposition;
  if(!published.meetsAlpha||!published.meetsPower)disposition='selected-reading-fails-limits';
  else if(printedEligibility==='excluded')disposition='printed-row-excluded';
  else if(alternativeEligibility==='excluded')disposition='comparator-excluded';
  else if(!alternative.meetsAlpha||!alternative.meetsPower||!lowerEN)disposition='no-comparison-witness';
  else if(printedEligibility==='unknown'||alternativeEligibility==='unknown')disposition='conditional-comparison';
  else disposition='lower-en-feasible-comparator';
  return Object.freeze({published,alternative,simon,printedEligibility,alternativeEligibility,
    lowerEN,feasible,disposition,delta:subtract(published.en,alternative.en),
    matchesPrint:decimal(published.alpha,3)===setting.reported.alpha&&
      decimal(published.power,3)===setting.reported.power&&decimal(published.pet,3)===setting.reported.pet&&
      decimal(published.en,1)===setting.reported.en});
}
