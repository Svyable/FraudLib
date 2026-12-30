// SPDX-License-Identifier: 0BSD
"use strict";
const $ = id => document.getElementById(id);
function el(tag, text, css) {
  const x = document.createElement(tag);
  if (text !== undefined) x.textContent = String(text);
  if (css) x.className = css;
  return x;
}
const modes = {
  voting: {
    title: "Voting rule",
    label: "Maximum false alarm rate",
    hint: "Enter a cap per check in each class, in units of 1/N. Separate checks with spaces. Write 5*1000 for 1,000 checks capped at five each.",
    fields: [
      ["population","Outcomes per class (N)","1000"],
      ["threshold","Votes needed (k)","2"],
      ["caps","Clean records · positive caps","100 3 2","wide"],
      ["misses","Target records · miss caps","20 30 40","wide"],
      ["prevalence","Target count per N","1"],
      ["goal","Precision goal per N","160"]
    ],
    presets: [
      ["Duplicate risk",["100","2","5 5","1 1","5","50"]],
      ["One million checks",["1000000","1000000","73*1000000","0*1000000","100","500000"]]
    ],
    limits: "The two conditional populations can vary separately. Each cap is an upper bound. Any dependence between checks is allowed. Known relationships between checks could make the worst case unattainable. The two example panels can have different column totals."
  },
  anytime: {
    title: "Adaptive screening",
    label: "Maximum chance of ever crossing",
    hint: "At a split, child capital must sum to at most parent capital. The score at a node is capital divided by its null mass. Use a positive integer threshold.",
    fields: [["mass","Null mass","103"],["capital","Initial capital","103"],["boundary","Score threshold","20","wide"]],
    presets: [["Budget exhausted",["100","0","20"]],["Saturation",["20","400","20"]]],
    limits: "The result covers any number of looks on a finite tree with a valid budget at every branch. Two separate 5% tests could flag disjoint outcomes and reach 10% overall. A p-value or similarity score alone does not certify the budget condition."
  },
  precision: {
    title: "Predictive value",
    label: "Lowest precision in the range",
    hint: "Use one common denominator. Enter a single count or low..high for prevalence and either conditional rate. The precision goal is one count.",
    fields: [["scale","Rate denominator","1000"],["goal","Precision goal","500"],
      ["prevalence","Target prevalence","1","wide"],["sensitivity","Sensitivity","990"],["falseRate","False positive rate","10"]],
    presets: [["Uncertain rates",["1000","500","10..20","950..990","1..10"]],["No flags",["1000","0","0","990","0"]]],
    limits: "A goal holds only when every allowed model has some flags and meets the target. Precision is undefined if a model produces no flags. The prevalence cutoff holds the chosen rate ranges fixed and searches the entire prevalence grid."
  },
  review: {
    title: "Review portfolio",
    label: "Maximum expected loss avoided",
    hint: "One audit per line. Enter cost, true positives, false positives, false negatives, true negatives, loss per miss and loss per unnecessary follow-up. The four counts must sum to the same positive total on every line.",
    fields: [["budget","Available budget","10","wide"],["items","Cost   TP   FP   FN   TN   Miss   Extra","4 8 1 2 9 1 1\n5 9 1 1 9 1 1\n5 9 1 1 9 1 1","multi"]],
    presets: [["Uninformative",["5","5 5 5 5 5 1 1"]],["Free review",["0","0 8 2 2 8 1 1\n3 9 1 1 9 1 1"]]],
    limits: "This is a decision about follow-up under specified losses. Gains must add across reviews. Each input row can be selected once, so remove duplicates first. The budget covers costs separately. Use at most 200 rows and 10,000 budget units."
  }
};
let mode, receipt;
const show = x => typeof x === "bigint" ? x.toLocaleString("en-US") : String(x);
const ratio = (a,b) => show(a) + " / " + show(b);
const note = s => $("details").append(el("p",s,"note"));
function headline(value, sentence) {
  $("headline").replaceChildren(el("strong",value),el("p",sentence));
}
function metrics(pairs) {
  const dl = el("dl");
  for (const [term, value] of pairs) {
    const group = el("div");
    group.append(el("dt",term),el("dd",show(value))); dl.append(group);
  }
  $("details").append(dl);
}
function panel(x) {
  const matrix = Calibration.preview(x);
  if (!matrix.length) return;
  const width = matrix[0].length;
  const heading = "Attaining panel · first " + matrix.length + " rows × " + width + " checks";
  $("details").append(el("h3",heading));
  const grid = el("div",undefined,"matrix");
  grid.style.gridTemplateColumns = "repeat("+width+",1fr)";
  grid.setAttribute("role","img");
  grid.setAttribute("aria-label",heading + ". Positive checks by row. " +
    matrix.map((row,i) => (i+1) + " → " + (row.flatMap((v,j)=>v?[j+1]:[]).join(", ")||"none")).join(". "));
  for (const row of matrix) for (const cell of row) grid.append(el("i",undefined,cell ? "on" : ""));
  const key = el("div",undefined,"key");
  key.append(el("i",undefined,"on"), "Positive",el("i"),"Negative","· Clean records");
  $("details").append(grid,key);
}
const results = {
  voting({alarms:x,misses:y,ppv:p}) {
    headline(x.percent,ratio(x.maximum,x.n)+" clean outcomes can trigger at least "+show(x.k)+" of "+show(x.checks)+" checks.");
    metrics([["Maximum missed",ratio(y.maximum,y.n)],["Sensitivity floor",ratio(p.sl,p.n)],
      ["Worst precision",p.worst],["Precision goal",!p.allDefined ? "Undefined" : p.meets ? "Guaranteed" : "Can fail"]]);
    panel(x);
    note(show(x.used)+" positives fit these rows. The rule requires "+show(x.required)+". "+
      (x.nextSupply === null ? "All rows are covered." : "One more row would require "+show(x.nextRequired)+", but the caps supply only "+show(x.nextSupply)+"."));
    note("The miss calculation counts at least "+show(y.k)+" negative votes. "+
      (p.allDefined ? "At the worst corner the true and false positive masses are "+show(p.tp)+" and "+show(p.fp)+"." : "Some allowed model has no flags."));
  },
  anytime(x) {
    headline(x.percent, ratio(x.hit,x.n)+" null outcomes can cross at least once.");
    metrics([["Crossing branch mass",x.hit],["Other branch mass",x.other],
      ["Capital required",x.needed],["Unused budget",x.unused]]);
    note("One attaining tree starts with "+show(x.needed)+" units and sends all of them to the crossing branch. "+
      (x.nextCost === null ? "All outcomes cross at the root." : "One more crossing would cost "+show(x.nextCost)+" units."));
  },
  precision(x) {
    headline(x.worst, !x.allDefined ? "An allowed model has no positive flags. No precision target is assured." :
      x.meets ? "The goal holds throughout the specified range." : "An allowed model falls below the precision goal.");
    metrics([["True positive mass¹",x.tp],["False positive mass¹",x.fp],
      ["Minimum prevalence",x.first===null ? "Unattainable" : ratio(x.first,x.n)],["Goal",ratio(x.a,x.n)]]);
    note("¹ At low prevalence, low sensitivity and high false positive rate. The common mass denominator is "+show(x.n*x.n)+".");
    note("At the two prevalence endpoints, with both conditional rates minimized, the flag masses are "+show(x.low)+" and "+show(x.high)+". Both must be positive.");
  },
  review(x) {
    headline(ratio(x.gain,x.scale),"Spend "+show(x.spend)+" of "+show(x.budget)+" budget units. "+
      (x.selected.length ? "Select rows "+x.selected.join(", ")+"." : "No review is needed to attain this value."));
    const tab = el("table"), head = el("tr");
    for (const name of ["Row","Cost","Before","After","Gain"]) head.append(el("th",name));
    tab.append(head);
    for (const a of x.audits) {
      const yes = x.selected.includes(a.id);
      const tr=el("tr",undefined,yes ? "selected" : "");
      for (const value of [(yes?"✓ ":"")+a.id,a.cost,a.before,a.after,a.gain]) tr.append(el("td",show(value)));
      tab.append(tr);
    }
    $("details").append(tab);
    note("Selected rows carry a check mark. Divide each loss or gain by "+show(x.scale)+" to get expected loss units. Equal totals favor skipping the earlier row.");
  }
};
function update() {
  receipt = null; $("save").disabled = true;
  $("details").replaceChildren();
  $("label").textContent = modes[mode].label;
  const input = Object.fromEntries(new FormData($("inputs")));
  try {
    const output = Calibration[mode](input);
    results[mode](output);
    receipt = {format:"FraudLib.calibration.v1",mode,input,output,
      assumptions:modes[mode].limits,scope:"Conditional model calculation only. No adjudication or source verification."};
    $("save").disabled = false;
  } catch (error) {
    $("label").textContent = "Check the inputs";
    $("details").replaceChildren();
    $("headline").replaceChildren(el("p",error.message));
  }
}
function render(name, values) {
  mode = name;
  const spec = modes[mode];
  document.querySelectorAll("[data-mode]").forEach(btn=>btn.setAttribute("aria-pressed",String(btn.dataset.mode===mode)));
  $("topic").textContent=spec.title; $("hint").textContent=spec.hint; $("limits").textContent=spec.limits;
  $("inputs").replaceChildren(); $("presets").replaceChildren();
  spec.fields.forEach(([id, title, value, kind], i)=>{
    const label = el("label",title,kind ? "wide" : "");
    const input = el(kind==="multi"?"textarea":"input");
    input.name=id; input.value=values ? values[i] : value;
    if (kind==="multi") input.rows=5;
    input.maxLength=kind==="multi"?50000:20000;
    input.spellcheck=false;
    label.append(input); $("inputs").append(label);
  });
  for (const [title, example] of spec.presets) {
    const button = el("button",title);
    button.type="button"; button.onclick=()=>render(name,example); $("presets").append(button);
  }
  update();
}
$("inputs").addEventListener("input",update);
$("inputs").onsubmit=event=>event.preventDefault();
$("reset").onclick=()=>render(mode);
$("save").onclick=()=>{
  if (!receipt) return;
  const data=JSON.stringify(receipt,(_,v)=>typeof v==="bigint"?v.toString():v,2);
  const url=URL.createObjectURL(new Blob([data+"\n"],{type:"application/json"}));
  const a=el("a"); a.download="FraudLib-"+mode+".json"; a.href=url; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
};
document.querySelectorAll("[data-mode]").forEach(btn=>btn.onclick=()=>render(btn.dataset.mode));
render("voting");
