/* SPDX-License-Identifier: 0BSD */
(function(root){
'use strict';
const names=['N','a','b','c','p','q','r'];
function nat(s,k){if(typeof s!=='string'||!/^\d{1,18}$/.test(s.trim()))throw new Error(k+' must be a nonnegative integer (up to 18 digits).');return BigInt(s.trim());}
function auditTables(input){const [N,a,b,c,p,q,r]=names.map(k=>nat(input[k],k));if(N===0n)throw new Error('Use a positive common population size.');
const faults=[];for(const [name,x] of [['A',a],['B',b],['C',c]])if(x>N)faults.push(name+' count exceeds population');
const pairs=[['AB',a,b,p],['AC',a,c,q],['BC',b,c,r]];
for(const [name,x,y,z] of pairs){if(z>x||z>y)faults.push(name+' overlap exceeds a marginal');if(x+y-z>N)faults.push(name+' union exceeds population');}
if(faults.length)return {kind:'local-invalid',faults};
const lower=[{term:'111 ≥ 0',bound:0n},{term:'100 ≥ 0',bound:p+q-a},{term:'010 ≥ 0',bound:p+r-b},{term:'001 ≥ 0',bound:q+r-c}];
const upper=[{term:'110 ≥ 0',bound:p},{term:'101 ≥ 0',bound:q},{term:'011 ≥ 0',bound:r},{term:'000 ≥ 0',bound:N-a-b-c+p+q+r}];
const L=lower.reduce((x,y)=>y.bound>x.bound?y:x),U=upper.reduce((x,y)=>y.bound<x.bound?y:x); const violations=[p+q-r-a,p+r-q-b,q+r-p-c,a+b+c-N-p-q-r]; const v=violations.reduce((x,y)=>x>y?x:y,0n);
const make=t=>[t,p-t,q-t,r-t,a-p-q+t,b-p-r+t,c-q-r+t,N-a-b-c+p+q+r-t];
return {discrepancy:v,kind:L.bound<=U.bound?'compatible':'joint-inconsistent',L,U,lower,upper,count:L.bound<=U.bound?U.bound-L.bound+1n:0n,lowWitness:L.bound<=U.bound?make(L.bound):null,highWitness:L.bound<=U.bound?make(U.bound):null};}
if(typeof module==='object'&&module.exports)module.exports={auditTables};else root.FraudTables={auditTables};})(typeof globalThis==='object'?globalThis:this);
