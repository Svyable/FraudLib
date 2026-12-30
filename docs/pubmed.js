"use strict";
const el=id=>document.getElementById(id);
const num=x=>x.toLocaleString("en-US");
const labels={retracted:"Retracted article",corrected:"Article with erratum",concern:"Article with concern",
  retraction_notice:"Retraction notice",erratum:"Erratum notice",concern_notice:"Concern notice",
  republished:"Republished original",replacement:"Replacement"};
function add(parent,tag,text){
  const child=document.createElement(tag);
  if(text!==undefined)child.textContent=text;
  parent.append(child);
  return child;
}
function link(parent,label,url){
  const a=add(parent,"a",label);
  a.href=url;a.target="_blank";a.rel="noopener noreferrer";
}
function pub(parent,pid){
  link(parent,pid,"https://pubmed.ncbi.nlm.nih.gov/"+pid+"/");
}
function download(name,rows){
  const quote=x=>'"'+String(x).replace(/^[\s]*[=+@-]/,"'$&").replaceAll('"','""')+'"';
  const csv=rows.map(row=>row.map(quote).join(",")).join("\r\n");
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
async function load(){
  if(window.snapshot)return window.snapshot;
  const response=await fetch("pubmed.gz");
  if(!response.ok)throw Error("Missing snapshot");
  return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).json();
}
function show(d){
  el("notice").textContent="";
  const t=d.totals, f=d.flags;
  for(const [value,label] of [[t.records,"Distinct article records"],[t.abstracts,"With abstracts"],[t.tested,"With testable pairs"],[t.outside,"With a raw flag"]]){
    const card=add(el("metrics"),"div");add(card,"b",num(value));card.append(label);
  }
  el("counts").textContent=num(f.retracted)+" retracted articles · "+num(f.concern)+" articles with an expression of concern · "+num(f.corrected)+" articles with an erratum. Categories can overlap.";
  for(const k in labels)if(f[k])add(el("role"),"option",labels[k]+" ("+num(f[k])+")").value=k;
  let start=0, rows=[];
  function render(){
    el("records").replaceChildren();
    for(const [id,y,j,flags,links] of rows.slice(start,start+25)){
      const tr=add(el("records"),"tr");
      pub(add(tr,"td"),id);add(tr,"td",y||"—");add(tr,"td",j||"—");
      const roles=add(tr,"td"),refs=add(tr,"td");
      flags.forEach(k=>add(roles,"span",labels[k]).className="tag");
      if(!links.length)refs.textContent="No linked PMID";
      for(const [k,ref] of links){
        const line=add(refs,"div");
        add(line,"small",labels[k]+" → ");
        if(ref)pub(line,ref);else line.append("ID absent");
      }
    }
    el("range").textContent=rows.length?num(start+1)+"–"+num(Math.min(start+25,rows.length))+" of "+num(rows.length):"No matching records";
    el("prev").disabled=start===0;el("next").disabled=start+25>=rows.length;
    el("save").disabled=!rows.length;
  }
  function filter(){
    const q=el("query").value.toLowerCase().trim(),role=el("role").value;
    rows=d.notices.filter(([id,y,j,flags,links])=>(!role||flags.includes(role))&&
      [id,y,j,...links.map(x=>x[1])].some(x=>x.toLowerCase().includes(q)));
    start=0;render();
  }
  el("prev").onclick=()=>{start-=25;render();};
  el("next").onclick=()=>{start+=25;render();};
  el("query").oninput=el("role").onchange=filter;
  el("save").onclick=()=>download("pubmed-editorial.csv",[["PMID","issue_year","journal","roles","role_to_related_pmid"],
    ...rows.map(([id,y,j,flags,links])=>[id,y,j,flags.join("|"),links.map(x=>x.join("->")).join("|")])]);
  filter();
  el("screen").textContent=num(d.tests.within+d.tests.outside)+" pairs were tested. "+num(d.tests.outside)+" fell outside the rounding interval across "+num(t.outside)+" records. "+t.multiple+" records had multiple flags. "+d.tests.context+" further patterns were outside the domain of a proportion.";
  const sum=k=>num(d.sources.reduce((a,r)=>a+r[k],0));
  el("account").textContent=sum("articles")+" article rows − "+sum("replaced")+" repeated IDs − "+sum("removed")+" removals = "+num(t.records)+" distinct records. Deletion instructions can reference older records outside the window. Each PMID retains its latest in-window version.";
  for(const s of d.sources){
    const tr=add(el("files"),"tr");
    link(add(tr,"td"),s.file,"https://ftp.ncbi.nlm.nih.gov/pubmed/updatefiles/"+s.file);
    for(const k of ["articles","replaced","deletions","removed"])add(tr,"td",num(s[k]));
    add(add(tr,"td"),"code",s.sha256);
  }
}
load().then(show).catch(()=>{el("notice").textContent="Snapshot unavailable. Serve the docs folder over HTTP in a current browser.";});
