"use strict";
const byId=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString("en-US");
const base="https://raw.githubusercontent.com/Svyable/FraudLib/pubmed-index-26/";
const roleNames=["retracted article","retraction notice","article with erratum","erratum",
  "article with concern","concern notice","republished original","replacement"];
const add=(parent,tag,value)=>{
  const node=document.createElement(tag);
  if(value!==undefined)node.textContent=value;
  parent.append(node);
  return node;
};
async function get(file){
  const response=await fetch(base+file,{cache:"no-store",credentials:"omit"});
  if(!response.ok)throw new Error("Index unavailable");
  return response;
}
async function lookup(d,id){
  const key=Math.floor(id/d.width);
  if(!d.blocks[key])return 0;
  const raw=await get(key+".gz");
  const buf=await new Response(raw.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",buf)),
                      x=>x.toString(16).padStart(2,"0")).join("");
  if(sha!==d.blocks[key]||buf.byteLength!==d.width*2)throw new Error("Snapshot mismatch");
  return new DataView(buf).getUint16((id%d.width)*2,true);
}
function describe(mask){
  if(!mask)return "Absent in this snapshot. Check the source for new, changed or deleted records.";
  if(mask===2048)return "Book citation. Outside this abstract screen.";
  const roles=roleNames.filter((_,i)=>mask&(8<<i));
  return (roles.length?roles.join(", "):"No selected editorial role")+". "+
    (mask&4?"An explicit count and percentage were eligible for checking.":
      mask&2?"Abstract indexed. No eligible pair found.":"No primary abstract indexed.");
}
function display(d){
  const s=d.latest, e=s.events;
  if(d.format!==1 || !s.active || d.width!==100000 || !d.snapshots.length)throw new Error("Bad index");
  byId("status").textContent="Complete through "+s.date+" · "+fmt(d.baseline.through)+
    " baseline files + "+fmt(s.through-d.baseline.through)+" update files in sequence.";
  for(const [count,label] of [[s.active,"Live PMIDs"],[s.articles,"Article records"],
                              [s.abstracts,"With abstracts"],[s.testable,"Testable articles"]]){
    const card=add(byId("metrics"),"div");add(card,"b",fmt(count));card.append(label);
  }
  const r=s.roles;
  for(const [name,x,y] of [["Retraction",r.retracted,r.retraction_notice],
    ["Erratum",r.corrected,r.erratum],["Expression of concern",r.concern,r.concern_notice]]){
    const tr=add(byId("roles"),"tr");
    for(const v of [name,fmt(x),fmt(y)])add(tr,"td",v);
  }
  byId("balance").textContent=fmt(e.articles+e.books)+" record versions − "+fmt(e.replaced)+
    " replacements − "+fmt(e.removed)+" removals = "+fmt(s.active)+" live PMIDs.";
  byId("events").textContent=fmt(e.within+e.outside)+" pairs tested across versions. "+
    fmt(e.outside)+" fell outside the rounding interval.";
  const csv=[["through_date","file","live_pmids","new","revisions","removed","testable_articles"]];
  let prev={active:0,events:{replaced:0,removed:0}};
  for(const point of d.snapshots){
    const rm=point.events.removed-prev.events.removed;
    const row=[point.date,point.through,point.active,point.active-prev.active+rm,
               point.events.replaced-prev.events.replaced,rm,point.testable];
    csv.push(row);
    const tr=add(byId("periods"),"tr");
    add(tr,"td",point===d.snapshots[0]?"Baseline":point.date);
    row.slice(1).forEach(x=>add(tr,"td",fmt(x)));
    prev=point;
  }
  byId("ledger").href=base+"ledger.json";
  byId("run").href="https://github.com/Svyable/FraudLib/actions/runs/"+encodeURIComponent(d.run);
  byId("download").onclick=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([csv.map(r=>r.join(",")).join("\n")],{type:"text/csv"}));
    a.download="pubmed-replay.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  let serial=0;
  byId("check").onsubmit=async ev=>{
    ev.preventDefault();
    const id=Number(byId("pmid").value), token=++serial, target=byId("result");
    target.textContent="Checking the snapshot…";
    try{
      const mask=await lookup(d,id);
      if(token!==serial)return;
      target.textContent=describe(mask)+" ";
      const a=add(target,"a","PMID "+id+" ↗");a.href="https://pubmed.ncbi.nlm.nih.gov/"+id+"/";
    }catch(err){
      if(token===serial)target.textContent="Could not verify this block. Reload to check for a new snapshot.";
    }
  };
  byId("content").hidden=false;
}
get("coverage.json").then(r=>r.json()).then(display).catch(()=>{
  byId("status").textContent="A complete snapshot is not available here. Check the refresh history below.";
});
