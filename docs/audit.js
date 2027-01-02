/* SPDX-License-Identifier: 0BSD */
(function(root){
'use strict';
const ceilDiv=(a,b)=>a>=0n?(a+b-1n)/b:a/b;
function parseNat(x,label){if(typeof x!=='string'||!/^\d{1,18}$/.test(x.trim()))throw new Error(label+' must be a nonnegative integer (up to 18 digits).');return BigInt(x.trim())}
function parseDecimal(s){s=s.trim();if(!/^\d{1,12}(?:\.\d{1,9})?$/.test(s))throw new Error('Reported mean must be a nonnegative decimal (up to 9 decimal places).');const [whole,frac='']=s.split('.');return {k:BigInt(whole+frac),scale:10n**BigInt(frac.length),digits:frac.length};}
function audit({n,lo,hi,mean}){const N=parseNat(n,'Sample size'),L=parseNat(lo,'Lower bound'),U=parseNat(hi,'Upper bound');if(N===0n)throw new Error('Sample size must be positive.');if(L>U)throw new Error('Lower bound must not exceed upper bound.');const{k,scale,digits}=parseDecimal(mean);const rawLow=ceilDiv((2n*k-1n)*N,2n*scale),rawHigh=ceilDiv((2n*k+1n)*N,2n*scale)-1n;const physicalLow=N*L,physicalHigh=N*U;const low=rawLow>physicalLow?rawLow:physicalLow,high=rawHigh<physicalHigh?rawHigh:physicalHigh;
// The one total half up leaves out: an exact tie just above the printed value. Lean: rounding_rule_decides_iff.
const top=(2n*k+1n)*N,tie=top%(2n*scale)===0n?top/(2n*scale):null,tieFits=tie!==null&&tie>=physicalLow&&tie<=physicalHigh;
return{kind:low<=high?'compatible':tieFits?'rule':'inconsistent',tie:tieFits?tie:null,n:N,k,scale,digits,rawLow,rawHigh,physicalLow,physicalHigh,low,high,count:low<=high?high-low+1n:0n};}
if(typeof module==='object'&&module.exports)module.exports={audit,ceilDiv};else root.FraudAudit={audit,ceilDiv};
})(typeof globalThis==='object'?globalThis:this);
