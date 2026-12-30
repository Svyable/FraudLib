'use strict';
const $ = id => document.getElementById(id);
const num = n => (n || 0).toLocaleString('en-US');
const dec = n => n.toFixed(3);
const ci = x => dec(x.rr)+' ('+dec(x.lo)+'–'+dec(x.hi)+')';
const pval = x => x < .001 ? '<0.001' : '= '+dec(x);
const includes = x => x.lo <= 1 && x.hi >= 1;

function forest(id,rows,ticks) {
  const scale = x => 100*Math.log(x/ticks[0])/Math.log(ticks.at(-1)/ticks[0]);
  $(id).innerHTML = rows.map(([label,x],i) =>
    '<div class="series '+(i?'alt':'')+'"><div class="readout"><b>'+label+'</b><span>RR '+ci(x)+' · p '+pval(x.p)+'</span></div>'+
    '<div aria-hidden="true" class="track" style="--null:'+scale(1)+'%">'+
    '<i class="bar" style="left:'+scale(x.lo)+'%;width:'+(scale(x.hi)-scale(x.lo))+'%"></i>'+
    '<i class="dot" style="left:'+scale(x.rr)+'%"></i></div></div>'
  ).join('')+'<div class="axis" aria-hidden="true">'+ticks.map(t =>
    '<span style="left:'+scale(t)+'%">'+(t===1?'<b>1</b>':t)+'</span>').join('')+'</div>';
}

function paired(points) {
  let active=0;
  function render() {
    const m=$('pairmodel').value;
    const highs=points.map(t=>t.without16[m].hi);
    const included=highs.filter(t=>t>=1).length;
    $('gridnote').textContent='With reference 16 all 18 intervals exclude 1. After omission, '+included+
      ' of 18 include 1. Upper limits range from '+dec(Math.min(...highs))+' to '+dec(Math.max(...highs))+'.';
    const box=$('grid');
    box.innerHTML='<span></span>'+[10,11,12,13,14,15].map(n=>'<b>'+n+'</b>').join('');
    function select(i) {
      active=i;
      box.querySelectorAll('button').forEach((btn,j)=>btn.setAttribute('aria-pressed',String(i===j)));
      const p=points[i];
      $('pairinfo').innerHTML='<b>Study '+p.arm+'/25 · Control '+p.control+'/25</b>'+
        '<p>Counts meeting both criteria are '+p.arm_cells[0]+' and '+p.control_cells[0]+', respectively.</p>'+
        '<p>With reference 16 · RR '+ci(p.with16[m])+'<br>Without reference 16 · RR '+ci(p.without16[m])+'</p>';
    }
    points.forEach((point,i)=>{
      if(i%6===0) {
        const label=document.createElement('b');
        label.textContent=point.arm;
        box.append(label);
      }
      const btn=document.createElement('button');
      btn.textContent=dec(highs[i]);
      btn.className=highs[i]>=1?'cross':'';
      btn.setAttribute('aria-label','Study '+point.arm+', control '+point.control+', upper limit '+dec(highs[i]));
      btn.onclick=()=>select(i);
      box.append(btn);
    });
    select(active);
  }
  $('pairmodel').onchange=render;
  render();
}

function study(data) {
  paired(data.paired);
  const {cases,rows,regional} = data.current;
  const lookup = (ids,model) => cases.find(x=>x.drop.join(',')===ids)[model];
  function show() {
    const m=$('model').value, ids=$('assess').value;
    const a=lookup(ids,m), b=lookup(ids ? ids+',5':'5',m);
    forest('plot',[['With reference 16',a],['Without reference 16',b]],[.25,.4,.6,.8,1,1.4]);
    const result = includes(a)===includes(b) ?
      (includes(a)?'Both intervals include 1.':'Both intervals exclude 1.') :
      (includes(b)?'After omission, the interval includes 1.':'After omission, the interval excludes 1.');
    $('verdict').textContent = result+' '+(a.rr<1 && b.rr<1 ? 'Both estimates stay below 1.' : 'Check the direction separately.');
    $('rowdata').innerHTML = rows.map(row => {
      const x=lookup(String(row.row),m);
      return '<tr class="'+(row.row===5?'mark':'')+'"><td>'+row.row+' · ref. '+row.ref+'</td><td>'+
        row.arm_events+'/'+row.arm_n+'</td><td>'+row.control_events+'/'+row.control_n+'</td><td>'+
        ci(x)+'</td><td>'+dec(x.p)+'</td></tr>';
    }).join('');
  }
  $('model').onchange=show;
  $('assess').onchange=show;
  $('reset').onclick=()=>{ $('assess').selectedIndex=0; $('model').selectedIndex=0; show(); };
  show();
  $('tests').innerHTML='<span>Effect<b>p = '+dec(regional.fixed.p)+'</b></span>'+
    '<span>Heterogeneity<b>p = '+dec(regional.heterogeneity_p)+'</b></span>';
  const d=cases[0].direction;
  let balance=d.total;
  $('direction').innerHTML='<div class="margins">'+[0,...d.witness].map((id,i)=>{
    if(i) balance-=d.scores[i-1];
    return '<span>'+(i?'− row '+id:'Start')+'<b>'+num(balance)+'</b></span>';
  }).join('')+'</div>';
  const h=data.history.scenarios;
  forest('history',[['All 35 rows',h.all],['28 retained rows',h.retained]],[.98,1,1.05,1.1,1.18]);
}

function distribution(id,counts,labels,total) {
  $(id).innerHTML=Object.entries(labels).map(([key,title])=>{
    const v=counts[key]||0;
    return '<div class="metric"><b>'+num(v)+'</b>'+title+'<i><u style="width:'+100*v/(total||1)+'%"></u></i></div>';
  }).join('');
}

function coverage(report) {
  function show() {
    const name=$('frame').value, {totals:c,dates,locations}=report[name];
    $('scope').textContent=(name==='synthesis' ?
      'Europe PMC meta-analyses with “randomized” in the title, 2020–2025.' :
      'The earlier survey measurement sample from Europe PMC.')+
      ' '+num(c.missing)+' unavailable XML files. These samples cannot estimate prevalence.';
    $('counts').innerHTML=[['Articles checked',c.articles],['References screened',c.references],
      ['Reference matches',c.matched],['Articles with matches',c.papers]].map(([label,value])=>
        '<span>'+label+'<b>'+num(value)+'</b></span>').join('');
    const field=$('where').value;
    const selected=field?(report[name].breakdown[field]||{}):dates;
    distribution('timing',selected,{before_receipt:'Before receipt',during_review:'Between receipt and acceptance',
      after_acceptance:'After acceptance, before publication',earlier_other:'Earlier, stage unresolved',
      same_day:'Publication day',later:'After publication',unknown:'Uncertain timing'},field?locations[field]:c.matched);
    distribution('locations',locations,{table:'Table link present',body:'Other body link only',unlinked:'No resolved body link'},c.matched);
    $('cue').textContent=num(c.local_cue)+' matches have a nearby status word. '+num(c.dual)+
      ' matched both identifiers. Confirm the meaning in context before counting any use of the data.';
    distribution('ledger',c,{matched:'Matched retracted originals',notice:'Reference to a notice',other_status:'Other editorial status',
      ambiguous:'Ambiguous identifiers or records',unmatched:'No exact match',no_id:'No usable structured identifier'},c.references);
  }
  $('frame').onchange=show;
  $('where').onchange=show;
  show();
}

function methods(list) {
  const fields=[...new Set(list.map(r=>r.field))].sort();
  for(const name of fields) $('field').add(new Option(name,name));
  function show() {
    const q=$('search').value.toLowerCase().trim();
    $('cards').replaceChildren();
    list.forEach((r,i)=>{
      if(($('field').value && $('field').value!==r.field) ||
        !Object.values(r).join(' ').toLowerCase().includes(q)) return;
      const card=document.createElement('article');
      card.className='card';
      function line(tag,text,cls='') {
        const node=document.createElement(tag);
        node.className=cls;
        node.textContent=text;
        card.append(node);
        return node;
      }
      line('span',r.field+(i<5?' · Applied here':' · Further work'),'pill');
      const link=document.createElement('a');
      link.href=r.url;
      link.textContent=r.project+' ↗';
      line('h3','').append(link);
      line('p',r.team,'credit');
      line('p',r.method);
      for(const [label,text] of [['Check the context  ',r.check],[i<5?'Applied here  ':'Possible extension  ',r.use]]) {
        const b=document.createElement('b');
        b.textContent=label;
        b.style.display='block';
        line('p',text).prepend(b);
      }
      $('cards').append(card);
    });
    const count=$('cards').childElementCount;
    $('n').textContent=count?count+' of '+list.length:'No matches. Clear a filter.';
  }
  $('search').oninput=show;
  $('field').onchange=show;
  show();
}

async function load(name,render) {
  try {
    const response=await fetch(name+'.json');
    if(!response.ok) throw new Error('File unavailable');
    render(await response.json());
  } catch(e) {
    $('error').textContent+=' Failed to load '+name+'. See the source link for offline checks.';
    console.error(e);
  }
}
load('results',study);
load('coverage',coverage);
load('methods',methods);
