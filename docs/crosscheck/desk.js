'use strict';
const $ = id => document.getElementById(id);
const repo = 'https://github.com/Svyable/FraudLib/blob/main/evidence/crosscheck/';
const arxiv = (paper,page) => 'https://arxiv.org/pdf/'+paper+'#page='+page;
const fmt = n => n.toLocaleString('en-US');
const pc = (k,n) => (100*k/n).toFixed(3)+'%';
const stats = (...items) => '<div class="stats">'+items.map(([key,value,size])=>
  '<div class="stat"><small>'+key+'</small><b>'+value+'</b>'+
  (size===undefined?'':'<div class="bar" aria-hidden="true"><i style="width:'+size+'%"></i></div>')+'</div>').join('')+'</div>';
const table = (heads,rows) => '<div class="scroll" tabindex="0"><table><thead><tr>'+
  heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+
  rows.map(r=>'<tr>'+r.map(d=>'<td>'+d+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const link=(url,text)=>'<a href="'+url+'">'+text+' ↗</a>';
let data;
const cases = {
  accord:{
    nav:'ACCORD', topic:'01 / Trial report · 2010', proof:'Proportion',
    title:'One percentage reached a clinical guideline.',
    intro:'ACCORD Table 2 gives 217 of 501 participants in the intensive group reporting dizziness on standing. The table prints 44.3%. What if exactly one of those three numbers changed?',
    options:['Keep the counts','Change numerator','Change denominator'],
    render(i){
      const {k,n,p}=data.clinical.tests[i];
      return stats(['Printed','44.3%',44.3],[k+' / '+n,pc(k,n),100*k/n],['Fisher p',Number(p).toFixed(4)])+
        '<p class="note">'+[
          'The fraction rounds to 43.3%. With 188/467 in the comparison group, the crude gap is 3.06 percentage points. Subtracting the printed labels gives 4.0.',
          '222 is the only numerator that fits 44.3% at 501. This changes the count by five.',
          '490 is the only denominator that fits 44.3% at 217. This changes the denominator by eleven.'
        ][i]+'</p><p>With the printed counts, a two-sided Fisher test rounds to the reported p of 0.36. Both alternate count pairs miss it. The methods list several tests, so this supports retaining the counts without proving which field changed.</p>';
    },
    context:'The 2019 review already gives 43.3%. The source of the discrepancy and whether it was previously investigated are unresolved. This symptom row cannot establish a change in the main trial outcome or the guideline recommendation.',
    sources:[
      ['https://www.nejm.org/doi/pdf/10.1056/nejmoa1001286#page=7','2010 · NEJM, Table 2','217/501 and 44.3%'],
      ['https://extranet.who.int/ncdccs/Data/AUS_D1_National%20Evidence-based%20Guideline%20on%20Secondary%20Prevention%20of%20Cardiovascu....pdf#page=26','2015 · Australian guideline, Table 3','Reprints the same row, including p = 0.36'],
      ['https://pmc.ncbi.nlm.nih.gov/articles/PMC6784853/','2019 · Systematic review, Table 2','The review lists 43.3% and 40.3%.']
    ]
  },
  office:{
    nav:'Office-31',topic:'02 / Computer vision · 2018',proof:'Average',
    title:'How little could one task count?',
    intro:'In Generate to Adapt, six DDC accuracies average 75.0%. Table 2 prints 78.3%. Another paper gives 96.0 for DSLR → Webcam where this table gives 76.0. Try that substitution or keep the published cells and change the weights.',
    options:['Equal weights','Use 96.0','Largest feasible weight','Interior example'],
    render(i){
      const {rows,witness,interior}=data.office;
      const w=i===2?witness:i===3?interior:[1,1,1,1,1,1];
      const sum=w.reduce((a,b)=>a+b);
      const tests=rows.map((row,j)=>{
        const r=row.slice(0,6);
        if(i===1&&j===3)r[1]=960;
        const total=r.reduce((a,x,k)=>a+x*w[k],0);
        return [['ResNet','TCA','GFK','DDC','DAN','RTN','RevGrad','JAN','GTA'][j],
          (r[1]/10).toFixed(1),(total/(10*sum)).toFixed(3),(row[6]/10).toFixed(1),
          Math.abs(total-row[6]*sum)<=sum?'Fits':'Outside'];
      });
      const count=tests.filter(r=>r[4]==='Fits').length;
      return stats(['D → W weight',(w[1]*100/sum).toFixed(i===2?6:2)+'%',w[1]*100/sum],
        ['Rows that fit',count+' / 9',count*100/9],['DDC mean',tests[3][2]+'%'])+
        '<p class="note">'+[
          'Only DDC misses. Even allowing both rounding ties leaves a gap of 3.20 points between the two intervals.',
          'This one change reconciles every row and narrows the apparent D → W lead over DDC from 21.9 to 1.9 points. The winner stays the same. Values from 95.2 to 96.4 could also fit.',
          'All nine rows fit at the sharp cap of 1,339,629 / 251,569,478. Some values must land on rounding boundaries. No common nonnegative weighting can put more mass on this task.',
          'All rows fit strictly inside the rounding tolerance with these positive weights. This is a mathematical example, with no evidence that the paper used these weights.'
        ][i]+'</p><p>Task weights in the order A→W, D→W, W→D, A→D, D→A, W→A are proportional to '+w.map(fmt).join(' · ')+'.</p>'+
        table(['Method','D→W','Mean','Print','Test'],tests);
    },
    context:'Each central accuracy and each printed average can move by 0.05 points. The ± columns describe run variation. No run logs were checked. The alternative 96.0 is a corroborated possibility.',
    sources:[
      ['https://openaccess.thecvf.com/content_cvpr_2018/papers/Sankaranarayanan_Generate_to_Adapt_CVPR_2018_paper.pdf#page=6','2018 · CVPR, Table 2','DDC on Office-31 · 76.0'],
      ['https://proceedings.mlr.press/v70/long17a/long17a.pdf#page=7','2017 · ICML, Table 1','ResNet DDC · 96.0, same other five centers and displayed average']
    ]
  },
  ctw:{
    nav:'CTW1500',topic:'03 / Scene text · 2017–2024',proof:'Harmonic',
    title:'One benchmark row, six appearances.',
    intro:'The CTW1500 preprint gives SegLink 42.3% precision and 40.0% recall on the full test set. The evaluator takes their harmonic mean. It gives 41.118% at the displayed inputs. The row says 40.8%.',
    options:['Nearest tenth','Allow ±0.1','Change aggregation'],
    render(i){
      if(i===2)return '<p class="note">An average of per-image F scores can differ from the F score of averaged precision and recall. With that reporting method, this check must abstain.</p><p>For example, two images each have 19 true positives. Their predicted and actual counts are (25, 38) and (38, 25). Mean precision and recall are both 63%, but mean F is only 60.32%.</p>';
      const [lo,hi,gap]=data.harmonic[i];
      return stats(['Printed F','40.8%'],['Smallest F',Number(lo).toFixed(3)+'%'],['Separation',Number(gap).toFixed(3)+' pp'])+
        '<p class="note">The interval from '+lo+' to '+hi+' does not reach the printed band of '+(i?'40.70–40.90':'40.75–40.85')+'%. All three inputs can vary independently.</p><p>Five later papers report the same triplet. They provide one numerical trail. Repetition alone cannot identify the source of each number.</p>';
    },
    context:'The 2019 journal version omits this SegLink row. The preprint describes a reimplementation. The archived evaluator supports the pooled calculation, but the specific run is unavailable. Recomputing F leaves the winner unchanged.',
    sources:[
      [arxiv('1712.02170v1',8),'2017 · CTW1500 preprint, Table 2','Whole set, recall first'],
      ['https://github.com/Yuliang-Liu/Curve-Text-Detector/blob/09016a5b6219d26c07c8733d955926406d5eb4b6/lib/datasets/text.py#L250-L258','2017 · Evaluator','Harmonic mean from the same pair'],
      [arxiv('1807.01544v2',12),'2018 · TextSnake, Table 2','arXiv version, precision first'],
      [arxiv('1903.12473v2',7),'2019 · PSENet, Table 2','Asterisk points to the CTW preprint'],
      ['https://doi.org/10.1016/j.patcog.2019.02.002','2019 · CTW journal article','Table 3 omits SegLink'],
      [arxiv('1911.08947v2',6),'2019 · DBNet, Table 4','Preprint, starred baseline'],
      ['https://papers.neurips.cc/paper_files/paper/2021/file/03227b950778ab86436ff79fe975b596-Paper.pdf#page=8','2021 · NeurIPS, Table 3','Same precision, recall and F'],
      ['https://doi.org/10.1371/journal.pone.0302234','2024 · PLOS ONE, Table 1','The + marker points to a Dice loss paper [42]. Reference [47] is the CTW preprint.']
    ]
  },
  aspree:{
    nav:'ASPREE', topic:'04 / Trial report · 2018',proof:'Exposure',
    title:'Three rates fit a second rounding step.',
    intro:'Using 44,007 and 44,382 person-years, direct half-up rounding reproduces 33 of 36 cancer mortality rates in Table 2. Keeping one extra decimal, then rounding again, reproduces all 36.',
    options:['Round once','Round twice','Change case definition'],
    render(i){
      if(i===2)return stats(['Table 1','2.3%'],['227 / 9,589',pc(227,9589)],['222 / 9,589',pc(222,9589)])+
        '<p class="note">The first fraction rounds to 2.4%. Table S5 excludes five registry-only deaths. Its numerator gives 2.3% against the full placebo arm.</p><p>There is another way to get 2.3%. Subtract the other displayed cause percentages from the displayed total of 5.2%. Neither path establishes how Table 1 was produced.</p>';
      return stats(['Cells reproduced',i?'36 / 36':'33 / 36'],['Rate per','1,000 yr'])+
        table(['Cause','Deaths','Years','Rate',i?'Step':'Direct',i?'Final':'Printed'],data.clinical.rates.map(([c,k,t,q,d,m,y])=>[c,k,fmt(t),q,i?m:d,y]))+
        '<p class="note">No shared positive person-time can make both 295 deaths at 6.7 and 24 deaths at 0.6 fit by direct nearest-tenth rounding, even allowing ties.</p>';
    },
    context:'Double rounding is one possible explanation. The table gives rates per 1,000 person-years. The comparisons assume unadjusted rates from shared arm exposure. No survival model or hazard ratio was reconstructed.',
    sources:[
      ['https://www.nejm.org/doi/10.1056/NEJMoa1803955','2018 · NEJM, Tables 1 and 2','Arm counts, person-time and rates'],
      ['https://www.nejm.org/doi/suppl/10.1056/NEJMoa1803955/suppl_file/nejmoa1803955_appendix.pdf#page=26','Supplement, Table S5','Two aspirin and five placebo deaths excluded']
    ]
  }
};
function render(){
  const hash=location.hash.slice(1);
  const key=Object.hasOwn(cases,hash)?hash:'accord';
  if(hash==='screen'&&$('desk').querySelector('article'))return;
  const x=cases[key];
  $('cases').innerHTML=Object.entries(cases).map(([id,v])=>'<a href="#'+id+'" '+(id===key?'aria-current="page"':'')+'>'+v.nav+'</a>').join('');
  $('desk').innerHTML='<article><div class="label">'+x.topic+'</div><h2>'+x.title+'</h2><div class="split"><div><p>'+x.intro+'</p><div class="choices" role="group" aria-label="Check an alternative">'+
    x.options.map(label=>'<button type="button">'+label+'</button>').join('')+'</div><div id="calc" aria-live="polite"></div></div><aside><h3>Source trail</h3><ul>'+
    x.sources.map(([url,title,detail])=>'<li>'+link(url,title)+'<span>'+detail+'</span></li>').join('')+'</ul><h3>What stays open</h3><p>'+x.context+'</p>'+link(repo+x.proof+'.lean','Read the Lean proof')+'</aside></div></article>';
  const buttons=[...$('desk').querySelectorAll('button')];
  const pick=i=>{
    buttons.forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
    $('calc').innerHTML=x.render(i);
  };
  buttons.forEach((b,i)=>b.onclick=()=>pick(i));
  pick(0);
}
fetch('results.json').then(r=>{if(!r.ok)throw Error();return r.json();}).then(json=>{
  data=json;
  const s=data.screen;
  $('coverage').innerHTML=stats(['XML retrieved',fmt(s.available)],['Tables matched',fmt(s.tables)],['Cells parsed',fmt(s.parsed)],['Need context',fmt(s.outside)])+
    '<p>Of '+fmt(s.selected)+' records, '+fmt(s.missing)+' were unavailable in this snapshot. '+fmt(s.with_cells)+' reports contained matching cells. The '+fmt(s.outside)+' arithmetic leads span '+fmt(s.outside_reports)+' reports. Eight individual cells have review labels. '+fmt(s.review.unclassified)+' remain unclassified.</p>'+
    '<details><summary>Four reasons to withhold a finding</summary><p>In '+link('https://pmc.ncbi.nlm.nih.gov/articles/PMC3076221/','a person-time table')+' the entry 10/102 (97) describes 10 deaths, 102 person-years and 97 participants. Treating 97 as a percentage creates the largest spurious gap.</p><p>The '+link('https://pmc.ncbi.nlm.nih.gov/articles/PMC3033534/','archived AQUAMAT table')+' prints 2316/2695 alongside 11.7%. A '+link('https://pmc.ncbi.nlm.nih.gov/articles/PMC3081095/','2011 journal correction')+' gives 316/2695. The corrected fraction fits.</p><p>'+link('https://www.nejm.org/doi/pdf/10.1056/NEJMoa1612674?articleTools=true#page=9','AURA3, Table 2')+' gives 1/44 (2%) in the journal. The '+link('https://pmc.ncbi.nlm.nih.gov/articles/PMC6762027/','archived manuscript')+' gives 1/24 (2%). The published journal cell passes.</p><p>'+link('https://academicaudit.site/audits/clin-pmc9779781/','PANORAMIC, Table 3')+' includes 5/28 (15%). Academic Audit already described the discrepancy. It is a positive control.</p></details>';
  render();window.addEventListener('hashchange',render);
}).catch(()=>{$('desk').textContent='Unable to load the evidence. Serve this folder over HTTP or open the calculations below.';});
