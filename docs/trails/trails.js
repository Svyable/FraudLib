"use strict";
const $ = id => document.getElementById(id);
const labels = {all:"All deaths",cv:"Cardiovascular deaths",stroke:"Stroke",mi:"Myocardial infarction",
  dm:"Diabetes-related deaths",hf:"Heart failure",chf:"Congestive heart failure",kidney:"Nephropathy",
  renal:"Renal events",vision:"Visual acuity loss",screen:"Neuropathy screen",retina:"Retinopathy"};
const triple = ([x,l,h]) => x+" ("+l+"–"+h+")";
const same = (a,b) => a.every((v,i) => v === b[i]);
const fmt = x => x.toLocaleString("en-US");
const fits = (a,n,k) => {
  const diff = 200n*BigInt(a)-2n*BigInt(n)*BigInt(k);
  return -BigInt(n) <= diff && diff <= BigInt(n);
};
function replay(row) {
  const [[a,n,p],[b,m,q]]=row.arms;
  const point = a*m/(n*b);
  const z = 1.959963984540054*Math.sqrt(1/a-1/n+1/b-1/m);
  const calc = [0,-1,1].map(t => (point*Math.exp(t*z)).toFixed(2));
  const ratio = !fits(a*m,n*b,Number(row.estimate[0].replace(".","")));
  const ci = !ratio && !same(row.estimate,calc);
  return {...row,calc,ratio,ci,size:n+m>row.sample,percent:!fits(a,n,p)||!fits(b,m,q)};
}
function draw({table,prose}) {
  const claim = prose[Number($("statement").value)];
  const self = table.find(r=>r.trial===claim.trial && r.endpoint===claim.endpoint);
  const other = table.filter(r=>r.endpoint===claim.endpoint && same(claim.estimate,r.estimate));
  const mismatch=!same(claim.estimate,self.estimate);
  const entries=[["Prose",claim.trial,claim.estimate,mismatch],["Appendix",self.trial,self.estimate,false],
    ["Crude replay",self.trial,self.calc,false]];
  if(mismatch) for (const r of other) entries.push(["Appendix",r.trial,r.estimate,true],["Crude replay",r.trial,r.calc,true]);
  const plot=$("plot");
  plot.replaceChildren();
  for(const [label,trial,values,hot] of entries){
    const line=document.createElement("div");
    line.className="line"+(hot?" hot":"");
    const title=document.createElement("b");
    title.textContent=label;
    const name=document.createElement("span");
    name.textContent=trial;
    title.append(name);
    const track=document.createElement("div");
    track.className="track";
    const ci=document.createElement("i"), pt=document.createElement("b");
    ci.style.left=values[1]/1.5*100+"%";
    ci.style.width=(values[2]-values[1])/1.5*100+"%";
    pt.style.left=values[0]/1.5*100+"%";
    track.append(ci,pt);
    const value=document.createElement("strong");
    value.textContent=triple(values);
    line.append(title,track,value);
    plot.append(line);
  }
  plot.insertAdjacentHTML("beforeend",'<div class="line axis"><div></div><div class="scale"><span>0</span><span>0.5</span><span>1</span><span>1.5</span></div></div>');
  const message = $("result");
  message.className = mismatch || self.ratio ? "warn" : "";
  message.textContent = mismatch ?
    "The prose differs from the cited row. Matching rows for this outcome and both confidence limits — "+(other.map(r=>r.trial).join(", ")||"none")+"." :
    self.ratio ? "The prose and appendix agree. The crude ratio from their counts differs. Its calculation needs clarification." :
    "The prose, appendix and crude calculation agree to the displayed precision.";
}
function render(rows) {
  const q=$("query").value.trim().toLowerCase(), mode=$("scope").value;
  const hits=rows.filter(r=>(mode==="all" || r[mode]) && (r.trial+" "+labels[r.endpoint]).toLowerCase().includes(q));
  $("count").textContent=hits.length+" of "+rows.length+" comparisons · 95% confidence intervals in parentheses";
  const parent=$("table");
  parent.replaceChildren();
  parent.setAttribute("tabindex","0");
  parent.setAttribute("aria-label","Appendix Table 4, crude replay");
  parent.insertAdjacentHTML("beforeend",'<div class="entry head"><div>Trial / outcome</div><div>Events / arm (%)</div><div>Printed</div><div>Crude replay</div><div>Interpretation</div></div>');
  for(const r of hits){
    const el=document.createElement("div");
    el.className="entry";
    function cell(a,b,cls){
      const d=document.createElement("div");
      d.textContent=a;
      if(b){const tag=document.createElement("small");tag.textContent=b;d.append(tag);}
      if(cls)d.className=cls;
      el.append(d);
    }
    cell(r.trial,labels[r.endpoint]);
    cell(...r.arms.map(([a,n,p])=>fmt(a)+"/"+fmt(n)+" ("+p+"%)"));
    for(const [x,l,h] of [r.estimate,r.calc])cell(x,"("+l+"–"+h+")");
    const time=r.trial==="UKPDS 16y";
    const tag=time?"Time-to-event":r.ratio?"Check method":r.ci?"Interval differs":"Ratio and CI fit";
    const notes=[];
    if(r.percent)notes.push("Check %");
    if(r.size)notes.push("Arms exceed "+fmt(r.sample));
    cell(tag,notes.join(" · "),r.ratio&&!time?"flag":"ok");
    parent.append(el);
  }
  parent.scrollTop=0;
}
async function start(){
  const response=await fetch("appendix.json");
  if(!response.ok)throw new Error("table unavailable");
  const data=await response.json();
  data.table=data.table.map(replay);
  $("statement").addEventListener("change",()=>draw(data));
  $("query").addEventListener("input",()=>render(data.table));
  $("scope").addEventListener("change",()=>render(data.table));
  draw(data);render(data.table);
}
start().catch(()=>{$("result").textContent="The table could not load. Open the source data below to inspect the inputs.";});
