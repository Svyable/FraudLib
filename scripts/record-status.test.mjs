// SPDX-License-Identifier: 0BSD
import assert from "node:assert/strict";
import {resolveStatus, statuses} from "../docs/record-status.mjs";

const keys = [
  {source:"index",recordId:"same-id"},
  {source:"publisher",recordId:"same-id"},
  {source:"index",recordId:"distinct-notice"}
];
const pool = keys.flatMap((k,i)=>[0,1].flatMap(n=>statuses.slice(0,3).map((status,j)=>({
  ...k,ordinal:n,digest:((1+i*6+n*3+j).toString(16).padStart(2,"0")).repeat(32),status
}))));
function oracle(xs,key) {
  const match=o=>o.source===key.source && o.recordId===key.recordId;
  const relevant = xs.filter(match);
  // Independently use pairwise domination, not highest-ordinal selection.
  const current = relevant.filter(o=>!relevant.some(q=>q.ordinal>o.ordinal));
  return {kind:current.length===0?"unknown":
    new Set(current.map(o=>o.status)).size===1?"single":"conflict",
    ordinal:current[0]?.ordinal??null,
    statuses:statuses.filter(s=>current.some(o=>o.status===s)),current,history:relevant};
}
function view({kind,ordinal,statuses}) {return {kind,ordinal,statuses};}
let cases=0;
function check(xs) {
  for(const key of keys) {
    const r=resolveStatus(xs,key);
    assert.deepEqual(r,oracle(xs,key));
    assert.deepEqual(view(resolveStatus(xs.slice().reverse(),key)),view(r));
    if(xs.length) assert.deepEqual(view(resolveStatus([...xs,xs[0]],key)),view(r));
    for(const o of pool) {
      if(o.source!==key.source||o.recordId!==key.recordId||r.ordinal!==null&&o.ordinal<r.ordinal)
        assert.deepEqual(view(resolveStatus([...xs,o],key)),view(r));
    }
    cases++;
  }
}
function visit(xs,remaining) {
  check(xs);
  if(remaining>0) for(const o of pool) visit([...xs,o],remaining-1);
}
visit([],3);
const a={...keys[0],ordinal:3,digest:"a".repeat(64),status:"retraction"};
const b={...a,ordinal:4,digest:"b".repeat(64),status:"concern"};
const t={...b,digest:"c".repeat(64),status:"retraction"};
assert.deepEqual(view(resolveStatus([a,b],keys[0])),{kind:"single",ordinal:4,statuses:["concern"]});
assert.deepEqual(view(resolveStatus([t,b,a],keys[0])),{kind:"conflict",ordinal:4,statuses:["retraction","concern"]});
for(const s of statuses) {
  const o={...b,status:s};
  assert.deepEqual(view(resolveStatus([a,o],keys[0])),{kind:"single",ordinal:4,statuses:[s]});
}
for(const bad of [{...a,ordinal:-1},{...a,ordinal:2.5},{...a,ordinal:2**53},{...a,digest:"bad"},{...a,status:"fraud"},{...a,source:""},{...a,recordId:""}])
  assert.throws(()=>resolveStatus([bad],keys[0]),TypeError);
assert.throws(()=>resolveStatus(null,keys[0]),TypeError);
assert.throws(()=>resolveStatus([],{}),TypeError);
console.log(`Passed ${cases} exact history/key comparisons, reversal/duplicate/stale controls, tag coverage and invalid-input controls.`);
