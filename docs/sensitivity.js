"use strict";
const el = id => document.getElementById(id);
const number = x => x.toLocaleString("en-US");
function value(f) {
  const [a,b=1] = f.split("/");
  return Number(a)/Number(b);
}
const signed = x => (x>0?"+":"") + (x && Math.abs(x)<0.005 ? x.toPrecision(2) : x.toFixed(2));
function append(parent, tag, text="", cls="") {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  parent.append(node);
  return node;
}
function bar(parent, label, x, max) {
  const line = append(parent,"div","","bar");
  if (label) append(line,"span",label);
  const fill = append(append(line,"div","","track"),"div");
  const width = 50*Math.abs(x)/(max||1);
  fill.style.width = width+"%";
  fill.style.marginLeft = (x<0?50-width:50)+"%";
  fill.style.background = x<0?"#08796e":"#aa582b";
  append(line,"b",signed(x));
}
function start(data) {
  const query = new URLSearchParams(location.search);
  const code = el("code"), axis = el("axis");
  for (const [id,r] of Object.entries(data.groups).sort((a,b)=>a[1].name.localeCompare(b[1].name))) {
    code.add(new Option(r.name+" ("+id+")",id));
  }
  code.value = Object.hasOwn(data.groups,query.get("code")) ? query.get("code") : "NG";
  axis.value = query.get("axis")==="year" ? "year" : "field";
  function draw() {
    const group = data.groups[code.value], r = group[axis.value];
    history.replaceState(null,"","?code="+code.value+"&axis="+axis.value);
    const rate = f => value(f)*10000/r.n;
    const gaps = [r.raw,r.mix,r.residual].map(rate);
    const max = Math.max(...gaps.map(Math.abs));
    el("status").textContent = group.name+" · "+number(r.k)+" flags / "+number(r.n)+" articles ("+
      (10000*r.k/r.n).toFixed(2)+" per 10,000). Reference · "+number(r.h)+" / "+number(r.m)+
      " ("+(10000*r.h/r.m).toFixed(2)+" per 10,000).";
    el("status").style.marginBottom="16px";
    el("headline").textContent = gaps[0]*gaps[2]<0 ? "Matching reverses the sign" :
      gaps[2]===0 ? "No matched gap" : "Matched gap of "+signed(gaps[2]);
    el("bars").replaceChildren();
    ["Raw gap","Mix contribution","Matched gap"].forEach((label,i)=>bar(el("bars"),label,gaps[i],max));
    const edits = r.witness.reduce((s,p)=>s+p[1],0);
    el("threshold").textContent = number(edits)+(edits===1?" flag change":" flag changes");
    const label = key => data.labels[key]||key;
    el("explain").textContent = edits ? "One scenario follows. "+r.witness.map(([key,count])=>{
      const local = key==="local";
      return ((gaps[2]>0)===local?"Remove ":"Add ")+number(count)+(count===1?" flag":" flags")+
        (local?" in the selected cohort.":" in the reference group for "+label(key)+".");
    }).join(" ") : "The matched comparison is tied.";
    const rows = [...r.rows].sort((a,b)=>Math.abs(value(b.gap))-Math.abs(value(a.gap)));
    el("heading").textContent = rows.length+(axis.value==="field"?" subfields":" years")+" with selected articles";
    const terms = el("terms");
    terms.replaceChildren();
    for (const row of rows) {
      const box = append(terms,"div","","term");
      append(box,"strong",label(row.key));
      bar(box,"",rate(row.gap),Math.abs(rate(rows[0].gap)));
      append(box,"small","Selected "+number(row.k)+" / "+number(row.n)+" · Reference "+number(row.h)+" / "+number(row.m));
    }
    terms.scrollTop=0;
    el("results").hidden=false;
    el("save").disabled=false;
    el("save").onclick=()=>{
      const payload = {source:"OpenAlex Medicine 2015–2020, snapshot 2026-12-29",sha256:data.sha256,
        code:code.value,name:group.name,axis:axis.value,
        units:"Exact flag counts. Multiply gaps by 10000/n for rates. k/n selected, h/m reference. Indexed flags do not establish misconduct.",
        ...r, rows:r.rows.map(row=>({...row,label:label(row.key)}))};
      const link=document.createElement("a");
      link.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));
      link.download="FraudLib-"+code.value+"-"+axis.value+".json";
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    };
  }
  code.onchange=axis.onchange=draw;
  draw();
}
fetch("sensitivity.json",{cache:"no-cache"}).then(r=>r.json()).then(start).catch(()=>{
  el("status").textContent="Snapshot unavailable. Reload the hosted desk or serve docs over HTTP.";
});
