// SPDX-License-Identifier: 0BSD
// Exact affine interval feasibility; all arithmetic is rational (BigInt).
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const abs=n=>n<0n?-n:n;
const gcd=(a,b)=>{a=abs(a);b=abs(b);while(b){[a,b]=[b,a%b]}return a};
export function rational(n,d=1n){
 need(typeof n==='bigint'&&typeof d==='bigint'&&d!==0n,'Rational denominator must be nonzero.');
 if(d<0n){n=-n;d=-d}const g=gcd(n,d);return {n:n/g,d:d/g};
}
export const add=(a,b)=>rational(a.n*b.d+b.n*a.d,a.d*b.d);
export const neg=a=>rational(-a.n,a.d);
export const sub=(a,b)=>add(a,neg(b));
export const mul=(a,b)=>rational(a.n*b.n,a.d*b.d);
export const div=(a,b)=>rational(a.n*b.d,a.d*b.n);
export const cmp=(a,b)=>a.n*b.d<b.n*a.d?-1:a.n*b.d>b.n*a.d?1:0;
export const format=a=>a.d===1n?String(a.n):String(a.n)+'/'+String(a.d);
const ZERO=rational(0n),ONE=rational(1n),TWO=rational(2n);
const min=(a,b)=>cmp(a,b)<=0?a:b;
const max=(a,b)=>cmp(a,b)>=0?a:b;
const sum=xs=>xs.reduce(add,ZERO);
export function parseRational(input){
 const s=input.trim();need(s.length<=32,'Use a decimal or fraction with at most 12 digits per integer part.');
 if(/^[+-]?\d{1,12}\/\d{1,12}$/.test(s)){const [n,d]=s.split('/');return rational(BigInt(n),BigInt(d))}
 const m=s.match(/^([+-]?)(?:(\d{1,12})(?:\.(\d{1,12}))?|\.(\d{1,12}))$/);
 need(m,'Use exact signed integers, decimals or fractions (no exponent).');
 const integer=m[2]||'0',fraction=m[3]||m[4]||'';
 return rational((m[1]==='-'?-1n:1n)*BigInt(integer+fraction),10n**BigInt(fraction.length));
}
export function parseRows(source){
 need(typeof source==='string'&&source.length<=5000,'Input too long; use at most 40 rows.');
 const lines=source.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
 need(lines.length>=1&&lines.length<=40,'Use 1–40 nonempty rows of x, lower, upper.');
 return lines.map((line,i)=>{
  const cells=line.split(',');
  need(cells.length===3,'Row '+(i+1)+': expected x, lower, upper.');
  const [x,l,u]=cells.map(parseRational);
  need(cmp(l,u)<=0,'Row '+(i+1)+': lower endpoint exceeds upper endpoint.');
  return {x,l,u};
 });
}
export function affineFeasibility(rows){
 need(Array.isArray(rows)&&rows.length>0&&rows.length<=40,'Require 1–40 rows.');
 let lower=null,upper=null;
 for(let i=0;i<rows.length;i++)for(let j=0;j<rows.length;j++){
  const d=sub(rows[i].x,rows[j].x),s=sub(rows[i].l,rows[j].u);
  const sign=cmp(d,ZERO);
  if(!sign){if(cmp(s,ZERO)>0)return {feasible:false,reason:'same-x-disjoint',pair:[i+1,j+1]};continue;}
  const value=div(s,d),bound={value,pair:[i+1,j+1]};
  if(sign>0){if(lower===null||cmp(value,lower.value)>0)lower=bound}
  else if(upper===null||cmp(value,upper.value)<0)upper=bound;
 }
 if(lower!==null&&upper!==null&&cmp(lower.value,upper.value)>0)return {feasible:false,reason:'slope-conflict',lower,upper};
 let b=ZERO;
 if(lower!==null)b=max(b,lower.value);
 if(upper!==null)b=min(b,upper.value);
 let a=sub(rows[0].l,mul(b,rows[0].x));
 for(const row of rows)a=max(a,sub(row.l,mul(b,row.x)));
 const predictions=rows.map(r=>add(a,mul(b,r.x)));
 need(predictions.every((y,i)=>cmp(rows[i].l,y)<=0&&cmp(y,rows[i].u)<=0),'Internal witness verification failed.');
 return {feasible:true,a,b,lower,upper,predictions};
}
// Unweighted least squares of the interval midpoints: a diagnostic, NOT an interval feasibility test.
export function midpointLeastSquares(rows){
 const n=rational(BigInt(rows.length)),xs=rows.map(r=>r.x),ys=rows.map(r=>div(add(r.l,r.u),TWO));
 const xm=div(sum(xs),n),ym=div(sum(ys),n);
 const xx=sum(xs.map(x=>mul(sub(x,xm),sub(x,xm))));
 const xy=sum(xs.map((x,i)=>mul(sub(x,xm),sub(ys[i],ym))));
 const b=cmp(xx,ZERO)===0?ZERO:div(xy,xx),a=sub(ym,mul(b,xm));
 const predictions=xs.map(x=>add(a,mul(b,x))),fit=predictions.every((y,i)=>cmp(rows[i].l,y)<=0&&cmp(y,rows[i].u)<=0);
 const maxResidual=predictions.reduce((m,y,i)=>max(m,cmp(y,ys[i])>=0?sub(y,ys[i]):sub(ys[i],y)),ZERO);
 return {a,b,predictions,fit,maxResidual,singular:cmp(xx,ZERO)===0};
}
export function parseAlarmBounds(source){
 need(typeof source==='string'&&source.length<=3000,'Input too long.');
 const xs=source.split(/[,\n]/).map(x=>x.trim()).filter(Boolean);
 need(xs.length>=1&&xs.length<=50,'Enter 1–50 assumed conditional upper bounds.');
 return xs.map(s=>{const p=parseRational(s);need(cmp(p,ZERO)>=0&&cmp(p,ONE)<=0,'A probability bound must lie in [0,1].');return p});
}
export function unionBudget(bounds){
 need(bounds.length>=1&&bounds.length<=50&&bounds.every(p=>cmp(p,ZERO)>=0&&cmp(p,ONE)<=0),'Invalid conditional upper bounds.');
 const total=sum(bounds);return {total,cap:min(ONE,total)};
}
