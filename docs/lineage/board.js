'use strict';
const $ = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');
const ratio = x => x.toFixed(3);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function table(node, headings, rows) {
  const head = node.createTHead().insertRow();
  for (const name of headings) {
    const h = el('th',name);
    h.scope = 'col';
    head.append(h);
  }
  const body = node.createTBody();
  for (const items of rows) {
    const row = body.insertRow();
    items.forEach((value,i) => {
      const cell = el(i===0 ? 'th':'td');
      if (!i) cell.scope = 'row';
      cell.append(value);
      row.append(cell);
    });
  }
  return body;
}

function capacity({outcomes}) {
  const input = $('capacity');
  const presets = document.querySelectorAll('[data-u]');
  function render() {
    const u = input.valueAsNumber;
    $('people').value = u;
    for (const b of presets) b.setAttribute('aria-pressed',Number(b.dataset.u)===u);
    $('bars').replaceChildren();
    let short = 0, largest = 0;
    for (const {label,n,other} of outcomes) {
      const gap = Math.max(0,n-other-u);
      if (gap) short++;
      largest = Math.max(largest,gap);
      const row = el('div',null,'barrow');
      const bar = el('div',null,'bar');
      const fill = el('i');
      fill.style.width = 100*(1-gap/n)+'%';
      bar.append(fill);
      row.append(el('span',label),bar,el('b',gap ? gap+' short':'Fits',gap?'short':''),el('span',fmt(n)));
      $('bars').append(row);
    }
    $('headline').textContent = short ? short+' of 5 exceed capacity. Largest shortfall of '+largest+' people.' :
      'All 5 fit within this capacity. Actual overlap is unknown.';
    $('headline').classList.toggle('warn',!!short);
  }
  const matrix = el('table');
  table(matrix,['Endpoint','Reported','Other arms ≤','Pair needed ≥'],outcomes.map(
    r => [r.label,fmt(r.n),fmt(r.other),fmt(r.required)]));
  $('equations').className = 'scroll';
  $('equations').append(matrix);
  for (const b of presets) b.onclick = () => {input.value = b.dataset.u; render();};
  input.oninput = render;
  render();
}

function scores({baseline,events,tests,checks,groups,anova}) {
  const pformat = v => String(Number(v.toPrecision(4)));
  const offset = v => 100 + Math.log10(v)*100/6;
  for (const {name,p,printed} of anova) {
    const row = el('div',null,'prow');
    const label = el('div',name);
    label.append(el('span',pformat(p[0])+'–'+pformat(p[2])));
    const track = el('div',null,'ptrack');
    const range = el('i');
    range.style.left = offset(p[0])+'%';
    range.style.width = offset(p[2])-offset(p[0])+'%';
    const dot = el('b',null,'dot');
    dot.style.left = offset(Number(printed))+'%';
    track.append(range,dot);
    row.append(label,track,el('strong',printed));
    $('pplot').append(row);
  }
  const labels = el('div',null,'pscale');
  for (const tick of ['0.000001','0.0001','0.01','1']) labels.append(el('span',tick));
  $('pplot').append(labels);
  const days = [0,1,3,7];
  const order = ['S','M','L','Control'];
  const fields = ['Age (years)','Sex (M/F)','Weight (kg)','Height (m)','ASA grade','Operative time (h)'];
  table($('matching'),['Measure',...order],
    fields.map((t,i) => [t,...baseline.slice(i*4,i*4+4)])
      .concat([1,3,7].map((d,i) => ['Events · day '+d,...order.map(g=>events[g][i])])));
  function render() {
    const key = $('restriction').checked ? 'restricted':'compatible';
    const conflicts = checks.filter(c => !c[key]);
    $('summary').textContent = conflicts.length+' of '+checks.length+' summaries incompatible with these assumptions';
    const grid = el('table');
    const rows = groups.map(g => [g,...days.map((day,i) => {
      const entries = el('div');
      for (const report of ['25','26']) {
        const bad = conflicts.some(c=>c.report===report && c.day===day && c.group===g);
        const cell = el('span', tests[report][g][i].join(' ± ')+(bad?' !':''),bad?'flag':'');
        cell.title = 'Reference '+report+' · '+(bad?'Incompatible':'Feasible');
        entries.append(cell);
      }
      return entries;
    })]);
    table(grid,['Group','Baseline','Day 1','Day 3','Day 7'],rows);
    $('cells').replaceChildren(grid);
  }
  $('restriction').onchange = render;
  render();
}

function forest({scenarios,leave_one_out}) {
  const notes = {
    omit29:'Omitting the 366-person row gives 4,304 and reproduces all three rounded numbers in the text.',
    omit_both:'Removing both retracted reports gives 4,324 entries, still 20 above the narrative count.',
    omit16:'This removes 106 entries. The rounded risk ratio stays at 0.55.',
    omit35:'This removes 240 entries. The upper limit increases to 0.65 after rounding.',
    subgroup:'Pooling the 18 rows in Figure 8 gives 4,385. Its subset differs from the one that fits the text.',
    total35:'Substituting three-day totals for the apparent day-one counts changes the events but leaves the denominator unchanged.'
  };
  function render() {
    const choice = $('variant').value;
    const plot = $('forest');
    plot.replaceChildren();
    for (const key of ['all',choice]) {
      const {n,k,rr,lo,hi} = scenarios[key];
      const line = el('div',null,'estimate');
      const track = el('div',null,'track');
      const interval = el('i'), point = el('b');
      const pos = x => (x-0.4)*100/0.30+'%';
      interval.style.left = pos(lo);
      interval.style.right = 100-(hi-0.4)*100/0.30+'%';
      point.style.left = pos(rr);
      track.append(interval,point);
      line.append(el('span',k+' rows · '+fmt(n)),track,el('strong',ratio(rr)+' ('+ratio(lo)+'–'+ratio(hi)+')'));
      plot.append(line);
    }
    const axis = el('div',null,'axis');
    for (const x of ['0.40','0.50','0.60','0.70']) axis.append(el('span',x));
    plot.append(axis);
    $('variantnote').textContent = notes[choice];
  }
  $('variant').onchange = render;
  render();
  const body = table($('omissions'),['Omit row','Ref.','Remaining N','RR','95% CI'],
    leave_one_out.map(r=>[r.row,r.ref,fmt(r.n),ratio(r.rr),ratio(r.lo)+'–'+ratio(r.hi)]));
  leave_one_out.forEach((r,i)=>{if(r.n===4304) body.rows[i].classList.add('match');});
}

function contexts({parent,regional,trail}) {
  forest(parent);
  table($('shared'),['PMID','Parent ref.','Regional ref.','Arm','Control'],
    regional.shared.map(([,j,a,b,pmid])=>{
      const link = el('a',pmid);
      link.href = 'https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/';
      const [x,n,y,m]=regional.rows[j-1];
      return [link,a,b,x+'/'+n,y+'/'+m];
    }));
  const select = $('role');
  for (const key of new Set(trail.map(r=>r.role))) select.add(new Option(key,key));
  function render() {
    const papers = trail.filter(r=>!select.value || r.role===select.value);
    $('shown').value = papers.length+' of '+trail.length+' records';
    $('trail').replaceChildren();
    for (const paper of papers) {
      const d = el('details');
      const summary = el('summary');
      summary.append(el('span',paper.role),el('b',paper.source+' · '+paper.year));
      const link = el('a',paper.pmcid+' ↗');
      link.href = paper.url;
      d.append(summary,el('p',paper.observation),el('p',paper.limit,'note'),link,' · '+paper.locator);
      $('trail').append(d);
    }
  }
  select.onchange = render;
  render();
}

function network(net) {
  const {tables,estimates} = net;
  for (const [num,desc] of [[net.articles,'articles'],[net.references,'references'],[net.paths,'two-step paths'],[net.targets,'retracted originals on paths']]) {
    const stat = el('div');
    stat.append(el('b',fmt(num)),desc);
    $('stats').append(stat);
  }
  function render() {
    const n = $('threshold').valueAsNumber;
    const count = Object.entries(tables.histogram).reduce((total,[k,v])=>total+(Number(k)>=n?v:0),0);
    $('pairs').value = fmt(count)+' of '+fmt(tables.possible)+' pairs share ≥ '+n;
  }
  $('threshold').oninput = render;
  render();
  $('repeats').textContent = 'Across '+fmt(estimates.hits)+' extracted ratios with intervals, '+fmt(estimates.one.pairs)+
    ' article pairs share a printed estimate. Only '+estimates.ordered.pairs+' pairs share two distinct estimates in the same sequence.';
}

function calculator() {
  const names = ['Eligible A','Eligible B','Shared','Used A','Used B'];
  const boxes = names.map((name,i)=>{
    const label = el('label',name);
    const box = el('input');
    box.type = 'number';
    box.min = '0';
    box.max = '1000000000';
    box.value = [10,12,6,9,10][i];
    label.append(box);
    $('inputs').append(label);
    return box;
  });
  function render() {
    const [a,b,k,x,y] = boxes.map(e=>e.valueAsNumber);
    if (boxes.some(e=>e.value==='' || !e.validity.valid) || k>Math.min(a,b) || x>a || y>b) {
      $('bounds').textContent = 'Enter whole counts from 0 to 1 billion. Shared and used counts cannot exceed their eligible sets.';
      return;
    }
    const lo = Math.max(0,x+y-(a+b-k)), hi = Math.min(k,x,y);
    $('bounds').textContent = 'Shared contributors '+fmt(lo)+'–'+fmt(hi)+' · Distinct reports '+fmt(x+y-hi)+'–'+fmt(x+y-lo);
  }
  $('inputs').oninput = render;
  render();
}

Promise.all(['reach','scores','results','network'].map(async name=>{
  const response = await fetch(name+'.json');
  if (!response.ok) throw new Error(name);
  return response.json();
})).then(([reach,summaries,results,net])=>{
  capacity(reach);
  scores(summaries);
  contexts(results);
  network(net);
  calculator();
}).catch(error=>{
  $('error').textContent = 'The interactive data could not be loaded. Reload the page or use the Source link for tables and methods.';
  console.error(error);
});
