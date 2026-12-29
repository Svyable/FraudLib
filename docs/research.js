'use strict'
// Loaded before observatory-app.js. Read only the verified public projection.
function checkRecords(){
 const {registry:r,variance:v,sensitivity:s,checks:cases}=window.researchRelease
 header('ClinicalTrials.gov · results first posted 2023–25','Do the reported numbers agree?',
 'Compare the average age in each trial arm with the overall mean. Check separately whether the arms contain more variation than the entire cohort could have.')
 const notes='https://github.com/Svyable/FraudLib/tree/main/observatory/'
 const card=(id,name,explain)=>{
   const t=cases[id]
   return panel(name,'<p class="key">'+E(t.locator)+'</p>'+explain+
     '<p class="pair">'+a('https://pmc.ncbi.nlm.nih.gov/articles/'+id+'/','Source table')+
     action('openRecord',String(t.pmid),'Check funding links')+'</p>')
 }
 const td=cases.PMC10553200
 const armRows=Object.entries(td.input.arms).map(([name,b])=>rowCells(E(name),b.n,b.remission,b.response,'<b>'+td.result[name].excess_remissions+'</b>'))
 const primary=card('PMC10553200','Remission and response',
   '<p>For a starting score of at least 20, a final score of 6 or less means a decrease of at least 70%. Everyone in remission should also meet the 50% response rule if both counts use the same visit and participants.</p>'+
   table(['Arm','Size','Remission','Response','Excess'],armRows)+
   '<p><b>At least 101 count units would have to change</b> to reconcile the two pairs under those definitions. This does not identify 101 participants. The text mentions both 8 and 16 weeks. Verify the time points, populations and labels.</p>'+
   '<details><summary>Could swapping the row labels explain it?</summary><div>For paired, equally weighted scores and ordinary SDs, the rounded summaries imply at least '+td.result.sertraline.responses_at_least+' responses in the first arm and at most '+td.result.escitalopram.remissions_at_most+' remissions in the second. Even a swap leaves too few responses in the first arm. Model-based summaries or different visits could invalidate these assumptions. '+a(notes+'tables','Exact derivation')+'</div></details>')
 const cut=cases.PMC5495528
 $('out').innerHTML=tiles([['Studies retrieved',n(r.trials),r.sites+' location labels'],['Eligible means',n(r.eligible),r.eligible_sites+' location labels'],['Eligible SDs',n(v.sd_eligible),'Subset with positive SDs'],['For review',v.unique_review,'Distinct baseline tables']])+
 alertBox('<b>A mismatch is a question about reporting.</b> The checks assume ordinary, unweighted summaries for disjoint groups of the same participants. Missing data, different analysis sets, transcription and display precision can matter. These counts cannot measure misconduct.')+
 '<div class="split">'+panel('How rounding changes the result','<p>Give the difference between the pooled and printed means a minimum allowance. Keep the original rounding allowance whenever it is larger.</p>'+
 '<div class="tools">'+choose('tol','Minimum allowance in years',s.map(([k])=>[k,k==='0'?'As printed':k+' year'+(k==='1'?'':'s')]),'0')+'</div>'+
 '<div id="tally" aria-live="polite"></div><small>At one year, each mean can vary by half a year. Intervals touching at a boundary pass.</small>')+
 panel('Where the checks overlap','<p>Within-arm variation cannot exceed variation in the full group. Even allowing rounding and either SD convention, '+v.single_arm+' tables fail with just one arm.</p>'+
 table(['Reason for review','Tables'],[rowCells('Mean only, including untested SD',r.incompatible-v.summed_arms_and_mean),rowCells('SD only',v.additional),rowCells('Both',v.summed_arms_and_mean),rowCells('<b>Distinct total</b>','<b>'+v.unique_review+'</b>')])+
 '<small>The overlap uses printed precision throughout. It stays fixed as you adjust the mean check.</small>')+'</div>'+
 '<p class="muted">ClinicalTrials.gov processed the snapshot on '+E(r.dataTimestamp.replace('T',' at '))+'. We selected completed interventional trials and computed exact rounding intervals and variance bounds. The registry changes daily. '+a(notes+'registry','Methods and exclusions')+' · '+a(notes+'registry/VARIANCE.md','SD calculation')+' · '+a(notes+'registry/Pooling.lean','Lean proof')+'</p>'+
 '<h2 style="margin-top:30px">Three published tables</h2><p>These papers were selected separately. They are outside the registry counts above. No clinical conclusion follows from these checks.</p>'+
 primary+'<div class="split">'+card('PMC9647561','Which patients completed the protocol?',
 '<p>The escitalopram column lists 106. The site counts sum to 107, as do the severity and sex counts. The comparison arm agrees at 102.</p><p>One missed endpoint could separate the treatment and analysis groups. This is a single denominator question.</p>')+
 card('PMC5495528','Can one denominator fit?',
 '<p>Month eight shows '+cut.input.counts.join(', ')+' participants and '+cut.input.percents.join('%, ')+'%. The first pair requires a denominator of 162–178, the last 156–157. No integer fits both.</p><p>Check for a transcription error or different denominators before drawing conclusions.</p>')+'</div>'+
 '<p>'+a(notes+'tables','Source versions and prior-report searches')+' · '+a('https://github.com/Svyable/FraudLib/issues','Submit a source correction')+'</p>'
 const refresh=()=>{
   const k=s.find(z=>z[0]===val('tol'))[1]
   $('tally').innerHTML='<div class="big">'+n(k)+' <small>of '+n(r.eligible)+' tables</small></div>'+track(100*k/r.eligible)+'<p>'+f(100*k/r.eligible)+'% have disjoint mean intervals at this allowance.</p>'
 }
 $('tol').onchange=refresh
 refresh()
}
function openRecord(pmid){
 if(tab!=='Connections')go('Connections')
 recordPanel(pmid)
}
function connections(){
 const {paths:x,a4:b}=window.researchRelease
 header('PubMed · NIH RePORTER · CMS Open Payments','Trace a paper through the records',
 'Choose a paper to inspect byline positions, research units and awards. A trial ID connects papers to research transfers at study level. It does not assign a payment to an author.')
 $('controls').innerHTML=search('PMID, NCT, lab, university, grant, role or application')+
 choose('links','Show',[['all','All papers'],['both','NIH and CMS trial'],['unit','Affiliation checked'],['author','Repeated ORCID'],['notice','Linked publication note']],'all')+
 '<button id="clear">Reset</button>'
 const rows=x.papers.map(p=>{
   const refs=x.links.filter(z=>z[0]===p.pmid).map(z=>x.awards.find(a=>a.id===z[2]))
   const orgs=x.units.filter(z=>z[0]===p.pmid)
   const groups=x.groups.flatMap((g,i)=>g.some(z=>z[0]===p.pmid)?['Byline '+(i+1)]:[])
   const existing=paperById.get(p.pmid)
   const original=H.links.filter(z=>z[0]===p.pmid).map(z=>appById.get(z[1]))
   const terms=[p.pmid,...p.trial,...groups,...orgs.flatMap(z=>z.slice(1,3)),...(existing?.cores||[]),
     ...original.flatMap(r=>[r.id,r.org]),...refs.flatMap(r=>[r.id,r.org,r.core,...r.pi.map(i=>'PI '+i)])]
   return {p,refs,orgs,groups,terms}
 })
 const renderRows=()=>{
   const k=val('links')
   const hits=rows.filter(({p,refs,orgs,groups,terms})=>has(...terms)&&
      (k==='all'||(k==='both'&&p.trial.length&&refs.length)||(k==='unit'&&orgs.length)||(k==='author'&&groups.length)||(k==='notice'&&p.notes.length)))
   $('out').innerHTML='<div class="pair" style="margin-bottom:16px">'+action('recordPanel',b.pmid,'A4 funding')+action('recordPanel','41537338','Swedish lab')+action('recordPanel','28759400','Iowa award')+action('recordPanel','41533472','Repeated bylines')+'</div>'+
     tiles([['Papers in view',hits.length,'125 in the crosswalk'],['Study identifiers',new Set(hits.flatMap(y=>y.p.trial)).size,'With CMS panel records'],['NIH + trial',hits.filter(y=>y.p.trial.length&&y.refs.length).length,'Both paths available'],['Byline groups',new Set(hits.flatMap(y=>y.groups)).size,'Repeated ORCID in release']])+
     alertBox('Each row represents one paper. Several papers can point to the same award or trial. A byline, an NIH investigator and a CMS recipient are separate roles. '+a('https://github.com/Svyable/FraudLib/tree/main/observatory/paths','How the joins work'))+
     (hits.length?table(['PubMed','Trial','NIH projects','Selected affiliation','Byline links'],hits.map(({p,refs,orgs,groups})=>
      rowCells(action('recordPanel',p.pmid,p.pmid),p.trial.join('<br>')||'—',refs.length||paperById.get(p.pmid)?.cores.length||'—',
       orgs.map(y=>E(y[2])).join('<br>')||'—',groups.join(', ')||'—'))):'<p>No papers match these filters.</p>')+
     '<small>Empty cells indicate no matching link in this release. They cannot establish absence of funding or affiliations.</small>'
 }
 $('q').oninput=renderRows
 $('links').onchange=renderRows
 $('clear').onclick=()=>connections()
 renderRows()
}
function recordPanel(id){
 const {paths:x,a4:b}=window.researchRelease
 const p=x.papers.find(u=>u.pmid===id)
 const role=(k,i)=>action('recordPanel',k,'PMID '+k+' · slot '+i)
 const groups=x.groups.map((g,i)=>g.some(z=>z[0]===id)?
   '<div class="item"><b>Byline '+(i+1)+'</b> · '+g.map(z=>role(...z)).join(' / ')+'</div>':'').join('')
 const units=x.units.filter(z=>z[0]===id)
 let s='<h2>'+pub(id)+'</h2><p>'+p.roles+' indexed byline positions, including group entries where present.</p>'
 s+=p.notes.map(([k,i])=>'<p>'+E(k)+' · '+pub(i)+'</p>').join('')
 if(units.length)s+='<h3>Selected co-affiliations</h3>'+units.map(([,u,o,r])=>'<div class="item"><b>'+E(u)+'</b><br>'+E(o)+' · slots '+r.join(', ')+'</div>').join('')+'<p class="muted">Both labels appear for the indicated positions. This does not establish ownership or receipt of funds.</p>'
 if(groups)s+='<h3>Shared byline identifiers</h3>'+groups+'<p class="muted">Repeated, checksum-valid ORCID in PubMed. Byline numbers are local to this view. They do not identify a grant PI or a payee.</p>'
 if(p.trial.length){
  s+='<h3>ClinicalTrials.gov and CMS</h3>'
  for(const key of p.trial){
   const z=C.studies.find(t=>t.id===key)
   s+='<p>'+a(z.url,key)+' · '+action('showTrial',key,'Original profile sample')+'</p>'
   if(key===b.nct){
    const split=Object.entries(b.byRecipientType).map(([k,v])=>rowCells(E(k),v.rows,moneyText(v.cents)))
    s+='<div class="big">'+moneyText(b.cents)+'</div><p>'+b.count+' CMS research records from '+E(b.payer)+' · 2019–25</p>'+
      table(['Recipient class','Records','USD'],split)+
      '<details><summary>Annual transfers and query receipts</summary><div>'+
      Object.entries(b.byYear).map(([k,v])=>'<p>'+k+' · '+v.rows+' records · '+moneyText(v.cents)+'</p>').join('')+
      a('https://github.com/Svyable/FraudLib/tree/main/observatory/a4','CMS replay')+'</div></details>'+
      alertBox('The 33 original sample records overlap this trial view. Do not add the totals. These disclosures cannot measure the full trial budget or the compensation of any author.')
   }else{
     s+='<p>Selected profile sample · '+Object.entries(z.panel).map(([type,v])=>E(bills[type])+' '+moneyText(v.cents)+' ('+v.rows+')').join(' · ')+'</p>'
   }
  }
 }
 const links=x.links.filter(z=>z[0]===id)
 if(paperById.has(id))s+='<h3>Original award index</h3><p>'+action('showPaper',id,'View NIH projects, lab labels and award history')+'</p>'
 else{
  s+='<h3>NIH RePORTER publication pointers</h3>'
  if(p.grants.length){
   const norm=new Set(p.grants.map(t=>t.replace(/\s+/g,'')))
   s+='<details><summary>'+p.grants.length+' PubMed NIH entries · '+norm.size+' distinct after removing spaces</summary><div>'+p.grants.map(E).join(' · ')+'<p>Activity codes remain distinct. Use the award ID to count dollars.</p></div></details>'
  }
  if(links.length){
   s+=alertBox('These are individual award years linked by RePORTER. An award can cover other publications, renewals or shared facilities. It is not a cost per paper. PI numbers are local to Connections.')
   for(const [,core,i]of links){
    const z=x.awards.find(t=>t.id===i)
    s+='<div class="item"><b>'+E(core)+'</b> · '+nihLink(i)+'<br>'+E(z.org)+' · FY '+z.fy+' · <b>'+dollars(z.usd)+'</b><br>'+
      z.pi.map(k=>action('piConnections',k,'PI '+k)).join(' · ')+'</div>'
   }
  }else s+='<p>No resolved NIH pointer in this snapshot. Other sources of support may exist.</p>'
 }
 drawer(s)
}
function piConnections(k){
 const x=window.researchRelease.paths
 const items=x.awards.filter(z=>z.pi.includes(k))
 drawer('<h2>PI '+k+'</h2><p>Shared NIH investigator identifier in this release. A project role does not establish authorship or personal payment.</p>'+
   items.map(z=>'<div class="item">'+nihLink(z.id)+' · '+E(z.core)+'<br>'+E(z.org)+'<br>'+
      x.links.filter(j=>j[2]===z.id).map(([p])=>action('recordPanel',p,'PMID '+p)).join(' · ')+'</div>').join(''))
}
