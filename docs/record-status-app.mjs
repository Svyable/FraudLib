// SPDX-License-Identifier: 0BSD
import {resolveStatus} from "./record-status.mjs";
const $ = id => document.getElementById(id);
const key = {source:"synthetic-index",recordId:"record-1"};
const row = (ordinal,status,char,extra={}) => ({...key,ordinal,status,digest:char.repeat(64),...extra});
const old = row(1,"retraction","a"), newer = row(2,"concern","b");
const distinct = row(4,"correction","c",{source:"synthetic-publisher",recordId:"notice-2"});
const demos = {
  revision:[old,newer,distinct],
  conflict:[old,newer,row(2,"retraction","d"),distinct],
  missing:[distinct],
  withdrawn:[old,newer,row(3,"noAssertion","e"),distinct]
};
const display = {
  correction:"Correction", retraction:"Retraction", concern:"Expression of concern",
  removal:"Removal", reinstatement:"Reinstatement", noAssertion:"No assertion",
  other:"Other / unclassified"
};
function draw() {
  $("history").replaceChildren();
  $("result-detail").textContent = "";
  try {
    const r = resolveStatus(JSON.parse($("ledger").value),{
      source:$("source").value,recordId:$("recordId").value
    });
    const label = r.statuses.map(s => display[s]).join(" · ");
    $("result").textContent = r.kind==="unknown" ? "Unknown — no matching source record." :
      r.kind==="conflict" ? "Unresolved conflict — " + label : "Latest source assertion — " + label;
    $("result-detail").textContent = r.ordinal === null ? "No inference of clearance." :
      "Highest recorded observation ordinal: " + r.ordinal + ". " + r.history.length +
      " matching observations retained; " + r.current.length + " at the highest cut.";
    for(const o of r.history) {
      const li = document.createElement("li");
      const h = document.createElement("strong");
      h.textContent = display[o.status] + " · observation " + o.ordinal +
        (o.ordinal===r.ordinal ? " · current cut" : " · superseded");
      const d = document.createElement("code");
      d.textContent = o.digest;
      li.append(h,d);
      $("history").append(li);
    }
  } catch (error) {
    $("result").textContent = "Invalid input — no status inferred.";
    $("result-detail").textContent = error.message;
  }
}
function load() {
  $("source").value = key.source;
  $("recordId").value = key.recordId;
  $("ledger").value = JSON.stringify(demos[$("scenario").value],null,2);
  draw();
}
$("scenario").addEventListener("change",load);
$("resolve").addEventListener("click",draw);
load();
