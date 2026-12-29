'use strict'
function reviewPanel(view='papers'){
 const {papers:p,history:h,nih:g,cms:c,screen:s}=window.reviewRelease
 const repo='https://github.com/Svyable/FraudLib/tree/main/observatory/followup/'
 header('ClinicalTrials.gov · 29 December 2026','Trial follow-up',
   'We searched for original tables and corrections for 89 trials, then traced funding for the full set of 511. The separate variance check adds 88 candidates for review.')
 $('controls').innerHTML=choose('reviewView','Show evidence',[['papers','Papers and history'],['funding','Funding for 511 trials'],['variance','Two-sided variance check']],view)
 $('reviewView').onchange=e=>reviewPanel(e.target.value)
 const show=(id,t)=>'<button class="link" onclick="reviewPanel(\''+id+'\')">'+t+' →</button>'
 const grid=xs=>table(['Evidence','#Studies'],xs.map(([k,z])=>rowCells(E(k),'<b>'+n(z)+'</b>')))
 const label={reported_arm_means:'Group means',overall_only:'Overall age only',subpopulation:'Distinct subgroups',background_or_protocol:'Background or protocol',another_registry:'Conflicting registration',different_or_partial_sample:'Different or partial sample',no_comparable_ages:'No comparable age figures',no_verified_join:'No verified article match'}
 let html=''
 if(view==='papers'){
   html=tiles([['Larger gaps',p.studies,'More than one year'],['Age figures',p.age_values_recorded,'Includes partial samples'],['Full comparisons',p.complete_mean_profiles,'All group means available'],['Totals overlap',p.mean_intervals_overlap,'After rounding']])
   html+=alertBox('<b>What can explain a gap?</b> In one table, pooling only the patients reproduces the overall age and SD. The baseline count also includes clinicians. Other comparisons suggest reversed columns or displaced cells. None of these checks determines intent.')
   html+='<div class="split">'+panel('Best available publication evidence',grid(Object.entries(p.review_categories).map(([k,v])=>[label[k],v]))+
     '<p>Three subgroup records also had complete means. Of the 17 complete comparisons, 13 remain apart if all groups contribute to the same total. Differences in populations can invalidate that assumption.</p>')+
     panel('What changed over time?',grid([['Fields agree in both snapshots',h.same_age_fields],['First and latest dates coincide',h.same_dates],['Later update to the study record',h.later_update],['Update after November snapshot',h.updated_since_archive]])+
     '<p>We compared counts, means and available SD fields in the 16 November AACT and 29 December registry snapshots. The earliest posted tables were inaccessible. Changes between captures remain possible.</p><p>Five linked corrections across three studies addressed other fields. Searches can miss notices.</p>'+a(repo+'papers/','Search methods')+' · '+a(repo+'history/','Registry comparison'))+'</div>'
   html+=show('funding','Trace funding for all 511 trials')
 }else if(view==='funding'){
   html=tiles([['Trials checked',g.cohort,'Exact registry IDs'],['NIH links',g.nih,'Direct or via papers'],['CMS matches',g.cms,'Research disclosures'],['Both sources',g.both,n(g.either)+' with either link']])
   html+=alertBox('<b>Read these ledgers separately.</b> Awards can span decades and support many projects. A payment can go to an institution. These amounts cannot establish the cost of a trial, author income or financial loss. An unmatched ID leaves funding unknown.')
   const pathRows=[['Clinical project histories',g.clinicalApps,g.clinicalUSD],['Publication links',g.paperApps,g.paperUSD],['In both sets',g.sharedApps,g.sharedUSD],['Unique applications',g.applications,g.usd]]
   html+='<div class="split">'+panel('NIH award histories',grid([['Clinical project links',g.direct],['Linked through a paper',g.byPaper],['In both NIH routes',g.joint]])+
    '<p>We matched registration numbers and checked publication accessions and reviewed articles. The two routes overlap. RePORTER identifies '+g.cores+' project cores across '+g.orgLabels+' recipient organization labels, FY '+g.firstFY+'–'+g.lastFY+'.</p>'+
    table(['Route','#IDs','#Whole awards'],pathRows.map(([k,num,v])=>rowCells(k,n(num),dollars(v))))+
    '<p>'+a(repo+'nih/','Award matching')+' · '+a('https://reporter.nih.gov/','NIH RePORTER')+'</p>')+
    panel('CMS Open Payments','<p><b>'+moneyText(c.cents)+'</b> across '+n(c.rows)+' research payment records and '+c.payerCount+' reporting payer IDs. Counts cover the 2019–25 program years.</p>'+
    table(['Year','#Records','#Amount'],Object.entries(c.byYear).map(([k,x])=>rowCells(E(k),n(x.rows),moneyText(x.cents))))+
    '<p>'+a(repo+'cms/','Disclosure checks')+' · '+a('https://openpaymentsdata.cms.gov/','CMS source')+'</p>')+'</div>'
   html+=show('variance','See the additional 88 tables')
 }else{
   html=tiles([['SD tables',n(s.eligible),'Age in years'],['Outside bounds',s.total.flags,'Two-sided comparison'],['Already in review',s.original.flags,'Among the original 511'],['Additional tables',s.fresh.flags,'Separate from the 511']])
   html+=alertBox('<b>Why both directions matter.</b> An overall SD can be too large for the groups to support, or too small to include the variation between them. The two largest new upper discrepancies agree with published values after restoring a decimal point.')
   html+='<div class="split">'+panel('Allowing for rounding','<p>For each group, add the spread within that group to the squared distance from its mean to the overall mean, multiplied by its size. Sum over all groups and compare the possible ranges.</p><p>We allow either SD convention and half a unit in the last displayed place. Widening every mean and SD to ±0.5 years leaves '+s.fresh.stress+' of the additional '+s.fresh.flags+' outside the bounds.</p>')+
    panel('Which totals fall outside?',table(['Scope','#Too low','#Too high','#±0.5 still outside'],[['All',s.total],['Original 511',s.original],['Of those, 89',s.wide],['Additional',s.fresh]].map(([k,x])=>rowCells(k,x.lower,x.upper,x.stress)))+
    '<p>The combined review set contains '+s.combined+' distinct records. Funding coverage above applies only to the original 511.</p>')+'</div>'
   html+=panel('What Lean proves','<p>For disjoint groups of the same participants with rational observations and ordinary, equally weighted means, these intervals must overlap. Six concrete tables violate the condition. Separate certificates check 89 mean gaps and 88 new ratios. Input accuracy and population definitions require source review.</p>'+a(repo+'Dispersion.lean','Variance proof')+' · '+a(repo+'Margins.lean','Numeric certificates'))
   html+=show('papers','Return to publication checks')
 }
 $('out').innerHTML=html+'<p class="muted">'+a(repo,'Methods and reproducibility')+' · '+goBtn('Checks','Original checks')+'</p>'
}
