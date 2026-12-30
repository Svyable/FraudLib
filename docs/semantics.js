"use strict";
const $ = id => document.getElementById(id);
const count = n => n.toLocaleString("en-US");
const quantity = {count:"Count", proportion:"Proportion", timeAverage:"Time average", continuous:"Continuous", unknown:"Unknown"};
const spread = {sd:"SD", sem:"SEM", other:"Other", unknown:"Unknown"};
const hues = ["#ffce70","#a4e7c6","#deaff8","#8ccbf8","#73868d"];
const BMG = "10.1007/s10260-026-00861-0";
const size = 8;
let all, matches, selected, start = 0;
const el = (tag, text, cls) => {
  const node=document.createElement(tag);
  if (text !== undefined) node.textContent=text;
  if (cls) node.className=cls;
  return node;
};
function link(url, title) {
  const a=el("a",title);
  a.href=url;
  if(a.protocol!=="https:" && a.protocol!=="http:") a.removeAttribute("href");
  return a;
}
function decisions(q,s,verified,conflict) {
  return q==="count" && s==="sd" && verified===true && conflict===false;
}
function setup(){
  for(const [id,items] of Object.entries({quantity, stat:spread, tryQuantity:quantity, tryStat:spread})){
    for(const [k,title] of Object.entries(items)) $(id).add(new Option(title,k));
  }
  $("total").textContent=count(all.length);
  Object.entries(quantity).forEach(([k,title],i)=>{
    const n=all.filter(r=>r.quantity===k).length;
    const bar=el("span"),mark=el("i"),row=el("div");
    bar.style.width=100*n/all.length+"%";
    bar.style.background=mark.style.background=hues[i];
    row.append(mark,title,el("b",count(n)));
    $("bars").append(bar);
    $("legend").append(row);
  });
  const reviewed=all.filter(r=>r.doi===BMG).length;
  const windows=all.filter(r=>r.id.startsWith("window-")).length;
  $("coverage").textContent=count(all.length-reviewed-windows)+" screened pairs, "+reviewed+" factor model controls and "+windows+" time averages.";
  $("loading").hidden=true;
  $("distribution").hidden=$("desk").hidden=false;
}
function filter(id,focus=false){
  const q=$("query").value.toLowerCase().trim(),qty=$("quantity").value,s=$("stat").value,d=$("decision").value;
  matches=all.filter(r=>(!q || r.search.includes(q)) && (!qty || qty===r.quantity) &&
    (!s || s===r.stat) && (!d || (d==="conflict"?r.conflict:d==="eligible"?r.route:!r.route)));
  const i=id ? matches.findIndex(r=>r.id===id) : 0;
  $("feedback").textContent=i<0?"That saved entry is unavailable in this version. Showing the current collection.":"";
  start=Math.max(0,Math.floor(i/size)*size);
  render(matches[Math.max(0,i)],focus&&i>=0);
}
function render(r,focus){
  const n=matches.length, end=Math.min(n,start+size);
  $("matches").textContent=count(n)+(n===1?" match":" matches");
  $("csv").disabled=!n;
  $("back").disabled=!start;
  $("next").disabled=end>=n;
  $("range").textContent=n?count(start+1)+"–"+count(end)+" of "+count(n):"";
  $("entries").replaceChildren();
  $("detail").hidden=!n;
  if(!n){
    $("entries").append(el("p","No matching entries. Change a filter or reset the search."));
    selected=null;
    return;
  }
  for(const t of matches.slice(start,end)){
    const entry=el("button",undefined,"entry");
    entry.append(el("b",quantity[t.quantity]+" · "+spread[t.stat]), el("span",t.mean+" / "+t.spread,"pair"),
      el("small",(t.pmc||"BMGFFM")+" · "+t.table+" · "+(t.label||"Unlabeled")),
      el("small",t.route?"Eligible":"Withheld"));
    entry.setAttribute("aria-current",String(t===r));
    entry.onclick=()=>{
      for(const node of $("entries").children) node.setAttribute("aria-current",String(node===entry));
      choose(t,true);
    };
    $("entries").append(entry);
  }
  choose(r,focus);
}
function choose(r,focus){
  selected=r;
  $("copy").textContent="Copy link";
  const box=$("facts");
  box.replaceChildren(el("h2",r.label||"Table entry"),el("p",(r.pmc||"BMGFFM")+" · "+r.table+" · "+r.doi,"location"),
    el("p","Source indices from zero · row "+r.row+" · cell "+r.col,"location"));
  const links=el("div",undefined,"linkrow");
  links.append(link(r.source,"View source ↗"));
  if(r.quantity==="proportion" && r.stat==="sem") links.append(link("sem.html","Bounded SEM method ↗"));
  if(r.doi===BMG) links.append(link("counts.html","Gibbs replay ↗"));
  if(r.pmc==="PMC7399191") links.append(link("simulations.html","SD and SEM check ↗"));
  if(r.pmc==="PMC7456085") links.append(link("modelsize.html","Model size replay ↗"));
  if(r.pmc==="PMC12145707") links.append(link("ratio.html","Rate audit ↗"));
  const numbers=el("div",undefined,"numbers");
  for(const [caption,num] of [["First value",r.mean],["Second value",r.spread]]){
    const part=el("span",caption);part.append(el("strong",num));numbers.append(part);
  }
  const fields=el("dl");
  for(const [k,v] of [["Quantity cue",quantity[r.quantity]],["Spread cue",spread[r.stat]],
    ["Observation unit",r.unitVerified?"Reviewed assumption":"Unverified"],["Conflicting cues",r.conflict?"Yes":"None detected"]]){
    const part=el("div");part.append(el("dt",k),el("dd",v));fields.append(part);
  }
  const note=el("div",undefined,"note");
  note.append(el("b",r.route?"Eligible for the integer SD test":"Integer SD test withheld",r.route?"eligible":"held"));
  if(r.route) note.append(el("p",r.below?"Below the smallest SD consistent with integer counts under the recorded assumptions.":"The lower bound does not exclude this pair. Other checks may still apply."));
  for(const reason of r.reasons) note.append(el("p",reason));
  const clues=el("ul");
  for(const cue of r.cues) clues.append(el("li",cue));
  box.append(links,numbers,fields,note,el("h3","Source cues"),r.cues.length?clues:el("p","No cues recorded. Consult the original table."));
  $("try").open=false;
  restore();
  if(focus){
    history.replaceState(null,"","#entry="+encodeURIComponent(r.id));
    $("detail").focus({preventScroll:true});
    $("detail").scrollIntoView({block:"start"});
  }
}
function restore(){
  $("tryQuantity").value=selected.quantity;
  $("tryStat").value=selected.stat;
  $("unit").checked=selected.unitVerified;
  $("conflict").checked=selected.conflict;
  scenario();
}
function scenario(){
  const pass=decisions($("tryQuantity").value,$("tryStat").value,$("unit").checked,$("conflict").checked);
  $("outcome").textContent=pass?"Under these assumptions, the integer SD test would apply.":"Under these assumptions, the test stays withheld.";
}
function csvCell(value){
  let s=Array.isArray(value)?value.join(" | "):String(value??"");
  if(/^[\s\u0000-\u001f]*[=+@\-＝＋－＠]/u.test(s)||/^[\t\r\n]/.test(s)) s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
function exportCsv(){
  const columns=["id","pmc","doi","table","index","row","col","label","firstValue","secondValue","quantity","stat","unitVerified","conflict","eligible","belowFloorIfEligible","reasons","cues","source"];
  const lines=matches.map(r=>[r.id,r.pmc,r.doi,r.table,r.index,r.row,r.col,r.label,r.mean,r.spread,r.quantity,r.stat,r.unitVerified,r.conflict,r.route,r.route?r.below:"",r.reasons,r.cues,r.source].map(csvCell).join(","));
  const url=URL.createObjectURL(new Blob(["\uFEFF",columns.join(","),"\r\n",lines.join("\r\n")],{type:"text/csv;charset=utf-8"}));
  const a=el("a");a.href=url;a.download="FraudLib-measurements.csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function clear(){
  for(const id of ["query","quantity","stat","decision"]) $(id).value="";
}
async function init(){
  const response=await fetch("semantics.json");
  if(!response.ok) throw Error("Could not retrieve evidence");
  all=(await response.json()).rows;
  if(!all.length) throw Error("Empty collection");
  for(const r of all){
    if(r.route!==decisions(r.quantity,r.stat,r.unitVerified,r.conflict)) throw Error("Decision mismatch");
    r.search=[r.doi,r.pmc,r.table,r.id,r.label,r.mean,r.spread,...r.cues,...r.reasons].join(" ").toLowerCase();
  }
  setup();
  $("filters").onsubmit=e=>e.preventDefault();
  $("filters").oninput=()=>{if(location.hash.startsWith("#entry="))history.replaceState(null,"",location.pathname+location.search);filter()};
  $("filters").onreset=e=>{e.preventDefault();clear();$("filters").oninput()};
  for(const [id,delta] of [["back",-size],["next",size]]) $(id).onclick=()=>{
    start+=delta;render(matches[start],false);
    $("entries").firstElementChild.focus();
    $("entries").scrollIntoView({block:"start"});
  };
  for(const [id,find] of [["factor",r=>r.doi===BMG&&+r.mean===1.85&&+r.spread===.30],
    ["molecule",r=>r.pmc==="PMC7399191"&&+r.mean===39.4&&+r.spread===.45]]){
    const item=all.find(find);
    $(id).hidden=!item;
    if(item) $(id).onclick=()=>{clear();filter(item.id,true)};
  }
  $("restore").onclick=restore;
  $("try").oninput=scenario;
  $("csv").onclick=exportCsv;
  $("copy").onclick=async()=>{
    const url=new URL(location.href);url.hash="entry="+encodeURIComponent(selected.id);
    try{await navigator.clipboard.writeText(url.href);$("copy").textContent="Copied"}
    catch{window.prompt("Copy this entry link",url.href)}
  };
  const direct=()=>{clear();const id=new URLSearchParams(location.hash.slice(1)).get("entry");filter(id,Boolean(id))};
  window.addEventListener("hashchange",()=>{if(location.hash.startsWith("#entry="))direct()});
  direct();
}
init().catch(error=>{
  console.error(error);
  $("loading").hidden=false;
  $("loading").textContent="The evidence could not be loaded or validated. Reload the page, or open the related audits above.";
  $("desk").hidden=true;
});

async function inventory(){
  const response=await fetch('table-cues.json');
  if(!response.ok) throw Error("Missing table inventory");
  const tables=await response.json();
  const fields=['pmc','doi','index','table','pairs','caption','note','headers','replicates','sourceHash','version'];
  let rows=[];
  function refresh(){
    const key=$("cue").value, pairs=$("paired").value;
    rows=tables.filter(r=>(!key||r.caption.includes(key)||r.note.includes(key)||r.headers.includes(key)) &&
      (pairs==="all"||(pairs==="none"?r.pairs===0:r.pairs>0)));
    $("saveTables").disabled=!rows.length;
    $("coverageTotal").textContent=count(rows.length)+" tables in "+count(new Set(rows.map(r=>r.pmc)).size)+" articles. "+
      (rows.length>5?"Showing the first five. Export for all matching rows.":"");
    const list=$("tablePreview");
    list.replaceChildren();
    for(const r of rows.slice(0,5)){
      const li=el("li");
      li.append(link("https://pmc.ncbi.nlm.nih.gov/articles/"+encodeURIComponent(r.pmc)+"/",r.pmc+" · "+(r.table||"body index "+r.index)),
        " · "+([...new Set([...r.caption,...r.note,...r.headers])].join(", ")||"No cue recognized"));
      if(r.replicates.length) li.append(" · replication numbers "+r.replicates.join(", "));
      list.append(li);
    }
  }
  $("cue").onchange=$("paired").onchange=refresh;
  $("saveTables").onclick=()=>{
    const data=[fields,...rows.map(r=>fields.map(k=>r[k]))].map(line=>line.map(csvCell).join(",")).join("\r\n");
    const url=URL.createObjectURL(new Blob(["\uFEFF",data],{type:"text/csv;charset=utf-8"}));
    const a=el("a");a.href=url;a.download="FraudLib-table-cues.csv";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  };
  refresh();
}
inventory().catch(()=>{$("coverageTotal").textContent="Table inventory unavailable."});
