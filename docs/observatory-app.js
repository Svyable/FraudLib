
'use strict'
const D=window.observatory,$=id=>document.getElementById(id),n=v=>Number(v).toLocaleString('en-US'),f=v=>Number(v).toFixed(2),r=x=>x.count*10000/x.total
const E=x=>String(x??'').replace(/[&<>"']/g,a=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[a])),a=(url,label)=>/^https:\/\//.test(url)?'<a href="'+E(url)+'" rel="noreferrer" target="_blank">'+E(label)+' ↗</a>':E(label),doi=d=>a('https://doi.org/'+encodeURIComponent(d).replace(/%2F/gi,'/'),d),pub=p=>a('https://pubmed.ncbi.nlm.nih.gov/'+p+'/','PMID '+p)
const region={US:'United States',GB:'United Kingdom',CA:'Canada',AU:'Australia',NZ:'New Zealand',IE:'Ireland',ZA:'South Africa',SG:'Singapore',World:'Worldwide'},focus=['US','CA','AU','GB'],flag=x=>x[10].some(t=>t.startsWith('Falsification/Fabrication of ')),all=ar=>[...new Set(ar)].sort(),F=D.fields[0],P=Object.entries(D.papers),primary=P.filter(([d,x])=>x.role==='finding'),cats=['Both','PubMed only','RW only','Neither'],color=['#19786f','#ad5d27','#814669','#566b80'],ff=x=>F.fields.find(z=>z.id.endsWith('/'+x))?.name||x
const countOf=(xs,k)=>xs.filter(z=>z[1].match===k).length,goBtn=(v,t=v)=>'<button class="link" onclick="go(\''+v+'\')">'+E(t)+' →</button>',tag=(s,b=false)=>'<span class="tag '+(b?'amber':'')+'">'+E(s)+'</span>',tiles=xs=>'<div class="tiles">'+xs.map(([s,v,t])=>'<div class="tile"><div class="key">'+s+'</div><div class="big">'+v+'</div><small>'+t+'</small></div>').join('')+'</div>',alertBox=t=>'<div class="alert">'+t+'</div>',table=(heads,rows)=>'<div class="sheet"><table><thead><tr>'+heads.map(k=>'<th class="'+(k.startsWith('#')?'right':'')+'">'+E(k.replace(/^#/,''))+'</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table></div>',track=v=>'<span class="track"><i style="width:'+Math.max(0,Math.min(100,v))+'%"></i></span>'
Object.assign(region,Object.fromEntries(D.global.countries.map(x=>[x.country,x.name])))
const tabs=['Overview','Checks','Follow-up','Connections','Funding','Institutions','Subjects','Countries','Flag check','Notices',...(D.cases.length?['Findings','Paper audit','Money']:[]),'Methods']
let tab,pg=0,exportData=[],current=[],step=18
function header(k,h,d){$('intro').innerHTML='<div class="key">'+k+'</div><h1>'+h+'</h1><p class="lead">'+d+'</p>'}
function panel(h,t){return '<section class="box"><h2>'+h+'</h2>'+t+'</section>'}
function overview(){
 header('Medical research · 2015–2020 publication cohort','Medical research integrity','Explore '+D.global.countries.length+' countries and territories. Trace research funding and check retraction flags against the underlying notices.')
 const mix=cats.map(k=>countOf(primary,k)),top=[...F.fields].sort((a,b)=>r(b)-r(a)).slice(0,5)
 const coverage=primary.length?panel('Two indexes, 74 linked papers','<p class="muted">Retraction indicators for articles linked to selected official decisions. Each DOI counts once.</p><div class="stack">'+mix.map((z,i)=>'<span style="flex:'+z+';background:'+color[i]+'">'+(z>=5?z:'')+'</span>').join('')+'</div><div class="legend">'+mix.map((z,i)=>'<button onclick="go(\'Paper audit\',{match:\''+cats[i]+'\'})"><i class="dot" style="background:'+color[i]+'"></i><span class="grow">'+cats[i]+'</span><b>'+z+'</b></button>').join('')+'</div><p>For <b>'+n(mix[1]+mix[2])+' papers</b>, only one index showed a retraction. A missing label can reflect indexing lag, withdrawals or differences in coverage.</p>'+goBtn('Paper audit','Inspect the discrepancies')):fundingOverview()
 let html=tiles([['Medical articles',n(F.total),'OpenAlex worldwide'],['Retraction flags',n(F.count),f(r(F))+' per 10,000 articles'],['Institutions',n(D.schools.length),'Education · 110 country codes'],['Countries & territories',D.global.countries.length,'Across 42 medical subfields']])
 html+=alertBox('<b>Fraud prevalence is unknown.</b> Retractions include honest errors. Official findings can concern papers that were never retracted. Differences in detection and disclosure also affect these counts.')
 html+='<div class="edge" style="margin-bottom:18px">'+goBtn('Follow-up','Review 89 leads and 511 funding searches')+goBtn('Checks','Inspect 4,257 baseline age tables')+goBtn('Connections','Trace trial payments and NIH awards')+'</div>'
 html+='<div class="split">'+coverage+panel('Retractions per 10,000 articles','<p class="muted">Five highest rates among the 42 primary medical subfields, worldwide.</p>'+top.map(x=>'<div class="rank"><b>'+E(x.name)+'</b>'+track(100*r(x)/r(top[0]))+'<b class="right">'+f(r(x))+'</b></div>').join('')+goBtn('Subjects','Compare all subjects'))+'</div>'
 html+='<div class="edge"><h2>Four-country comparison</h2>'+goBtn('Institutions','Change the cutoff')+'</div><p class="muted">Highest observed share per country in the selected panel at a minimum of 5,000 articles. Small changes in counts can alter this order.</p>'
 const leaders=focus.map(g=>D.schools.filter(x=>x.group===g&&x.total>=5000).sort((a,b)=>r(b)-r(a))[0])
 html+=table(['Country','Affiliation','#Flagged','#Articles','#Per 10,000'],leaders.map(x=>'<tr><td>'+region[x.group]+'</td><td><button class="link" onclick="school(\''+x.id+'\')">'+E(x.name)+'</button></td><td class="right">'+n(x.count)+'</td><td class="right">'+n(x.total)+'</td><td class="right"><b>'+f(r(x))+'</b></td></tr>'))
 html+=alertBox('<b>When the retraction is itself withdrawn.</b> Two OpenAlex flags match reinstatements in Retraction Watch. Both require checking the exact document. '+goBtn('Flag check','Read the notices'))
 if(D.cases.length)html+=fundingOverview()+'<div class="split">'+panel('Official findings','<p>19 records across four countries include 17 named respondents. Two authorities did not name the person. Three separate civil settlements appear in the financial records.</p>'+goBtn('Findings','Review decisions'))+panel('A test of the source trail','<p>One finding covers two articles with opposite indexing gaps. Read the decision alongside each article and the relevant notice.</p><button class="link" onclick="caseFile(D.cases.find(x=>x.dois.includes(\'10.2217/nnm.12.200\')).id)">Inspect the two-paper case →</button>')+'</div>'
 $('out').innerHTML=html
}

const choose=(id,label,options,val)=>'<label>'+E(label)+'<select id="'+id+'">'+options.map(o=>{let [k,t]=Array.isArray(o)?o:[o,o];return '<option value="'+E(k)+'" '+(String(k)===String(val)?'selected':'')+'>'+E(t)+'</option>'}).join('')+'</select></label>'
const search=hint=>'<label class="grow">Search<input type="search" id="q" placeholder="'+E(hint)+'"></label>',val=k=>$(k)?.value||'',has=(...xs)=>xs.join(' ').toLowerCase().includes(val('q').trim().toLowerCase()),pick=(k,v)=>!val(k)||val(k)===v,geo=keys=>keys.map(k=>[k,region[k]||k])
function go(which,preset={}){
 if($('drawer').open)$('drawer').close()
 tab=which;pg=0;$('nav').innerHTML=tabs.map((v,i)=>'<button '+(v===tab?'class="on" aria-current="page"':'')+' onclick="go(tabs['+i+'])">'+v+'</button>').join('')
 $('nav').querySelector('.on').scrollIntoView({block:'nearest',inline:'nearest'});window.scrollTo(0,0)
 let h='',c=$('controls');c.innerHTML=''
 const min=choose('min','Minimum articles',[[0,'Any'],[1000,'1,000'],[5000,'5,000'],[10000,'10,000'],[20000,'20,000']],tab==='Institutions'?5000:0),sort=choose('sort','Sort by',[['rate','Per 10,000'],['count','Retractions'],['total','Articles'],['name','Name']],'rate')
 if(which==='Overview')return overview()
 if(which==='Follow-up')return reviewPanel(preset.view)
 if(which==='Checks')return checkRecords()
 if(which==='Connections')return connections()
 if(which==='Methods')return methods()
 if(which==='Funding')return funding()
 if(tab==='Institutions'){
 header('2015–2020 · two independent cohorts','Institutional affiliations','Select an institution to inspect its flagged works. A paper can have multiple affiliations. Compare rates only within one source and check small counts.')
 h=choose('src','Source',[['oa','OpenAlex · IDs'],['med','Europe PMC · phrases']])+choose('country','Region',[['focus','First four countries'],['','All available'],...geo([...focus,...all(D.schools.map(x=>x.group)).filter(x=>!focus.includes(x))])])+min+sort+search('University or ID')
 }else if(tab==='Subjects'){
 header('2015–2020 · medical articles','Subjects and title phrases','OpenAlex assigns one primary subfield per article. Europe PMC provides a separate worldwide search of selected title phrases that can overlap.')
 h=choose('src','Source',[['oa','OpenAlex · subfields'],['med','Europe PMC · titles']])+choose('country','Geography',geo(['World',...D.global.countries.map(x=>x.country).sort((a,b)=>region[a].localeCompare(region[b]))]))+min+sort+search('Subject')
 }else if(tab==='Countries'){
 header('Geographic coverage','Countries and territories','Compare 220 geographic groups by publication year. Each country receives one count per linked work. The historical comparison uses a separate definition and 100 high-output groups.')
 h=choose('src','Dataset',[['oa','2015–20 · OpenAlex medicine'],['medicine','1996–2023 · Sebo medicine'],['all','1996–2023 · Sebo all fields']])+choose('yr','Published',[['','All six years'],...D.global.years])+min+sort+search('Country')
 }else if(tab==='Flag check'){
 header('All 4,987 OpenAlex flags · 2015–2020','Which records match?','Every flagged work in the global medical cohort was checked against the full Retraction Watch snapshot by original DOI. Shared identifiers and differing scope can create mismatches. These indexes may share sources.')
 h=choose('kind','Retraction Watch match',['Reinstatement','Retraction','Other notice','Unmatched DOI','No DOI',['','Every flag']])+choose('field','Primary subject',[['','All subjects'],...all(F.fields.map(x=>x.name))])+search('OpenAlex work ID or DOI')
 }else if(tab==='Notices'){
 header('Retraction Watch · all publication years','Health-science notices','Search all 24,890 health-science records in the pinned snapshot. Each row is a Retraction Watch record. The same publication can appear multiple times, including after reinstatement.')
 h=choose('kind','Event',[['','Every event'],'Retraction','Correction','Expression of concern','Reinstatement'],'Retraction')+choose('country','Affiliation',[['','Worldwide'],['focus','First four countries'],...all(D.rows.flatMap(x=>x[8]))])+choose('field','Subject',[['','All health sciences'],...all(D.rows.flatMap(x=>x[9]))])+choose('reason','Reason',[['','All reasons'],['ff','Fabrication or falsification tags'],...all(D.rows.flatMap(x=>x[10]))])+search('DOI, PMID, record ID')
 }else if(tab==='Findings'){
 header('Selected official records · four countries','Findings and decisions','Names come from the cited authority. Each record includes the scope, any exclusions and sources. Institutions and research groups are listed for context. Civil settlements are kept separately.')
 h=choose('country','Country',[['','All four'],...geo(focus)])+choose('kind','Decision',[['','All findings'],...all(D.cases.filter(c=>c.role==='finding').map(c=>c.status))])+search('Name, university, unit, field or DOI')
 }else if(tab==='Paper audit'){
 header('Article-level cross-check · distinct DOIs','Do the indexes agree?','PubMed requires an article label and reciprocal notice link here. Retraction Watch uses an exact original DOI or PMID match across all disciplines. An absent label leaves the editorial history open.')
 h=choose('scope','Article links',[['finding','Findings and decisions'],['settlement','Settlement attachment']])+choose('match','Retraction indicator',[['diff','Discrepancies'],['','All combinations'],...cats])+search('DOI, PMID, title or journal')
 }else if(tab==='Money'){
 header('Documented amounts · original currencies','Follow the money','Grants, refunds, costs, restitution and agreed civil settlements measure different things. Inspect each payer and recipient. There is no combined loss figure or estimate of personal gain.')
 h=choose('country','Country',[['','All four'],...geo(focus)])+choose('kind','Flow',[['','All types'],...all(D.cases.flatMap(c=>c.money.map(m=>m.kind)))])+search('Payer or recipient')
 }
 c.innerHTML=h+'<button id="csv" onclick="download()">Export CSV ↓</button>'
 for(let el of c.querySelectorAll('select,input')){if(el.id in preset)el.value=preset[el.id];el.addEventListener(el.tagName==='INPUT'?'input':'change',()=>{pg=0;render()})}
 render()
}
function listing(items,heads,fn,exportRows){
 current=items;exportData=exportRows
 let s=pg*step,b=Math.min(s+step,items.length)
 $('csv').disabled=!items.length
 if(!items.length)return '<div class="box">No matching records. Try a broader filter or lower the publication cutoff.</div>'
 let controls='<div class="pager"><small>'+n(s+1)+'–'+n(b)+' of '+n(items.length)+'</small><button '+(!pg?'disabled':'')+' onclick="move(-1)">Previous</button><button '+(b>=items.length?'disabled':'')+' onclick="move(1)">Next</button></div>'
 return controls+table(heads,items.slice(s,b).map((x,i)=>fn(x,i+s)))+(items.length>step?controls:'')
}
function move(d){pg+=d;render();$('controls').scrollIntoView({block:'start'})}
function download(){
 const quote=v=>{let s=String(v??'');if(/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'}
 const file=new Blob(['\ufeff'+exportData.map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'})
 const t=document.createElement('a');t.href=URL.createObjectURL(file);t.download='FraudLib-'+tab.replace(' ','-')+'.csv';t.click();setTimeout(()=>URL.revokeObjectURL(t.href),2000)
}
function render(){
 if(tab==='Funding')return fundRender()
 let out='',src=val('src'),g=val('country'),k=val('kind')
 if(['Countries','Subjects','Institutions'].includes(tab)){
 let list=[],note='',where=''
 if(tab==='Institutions'){
 const med=src==='med'
 if(med&&g&&!['focus',...D.cohorts.map(x=>x.group)].includes(g)){$('country').value='focus';g='focus'}
 for(let opt of $('country').options)opt.disabled=med&&!['','focus',...D.cohorts.map(x=>x.group)].includes(opt.value)
 list=(med?D.cohorts.filter(x=>x.group!=='TITLE'):D.schools).filter(s=>g==='focus'?focus.includes(s.group):!g||s.group===g)
 note=med?'72 selected affiliation phrases in PubMed-indexed journal articles. Phrases can include hospitals or multiple campuses and omit variants.':''+n(D.schools.length)+' education entities in '+new Set(D.schools.map(z=>z.group)).size+' country codes. We sample up to 200 institution groups per geographic query. The expanded panel requires at least 500 articles for new entities. Coverage is partial.'
 where=med?'Europe PMC MED 2015–20 AFF':'OpenAlex Medicine 2015–20 institution'
 }else if(tab==='Subjects'){
 $('country').disabled=src==='med';if(src==='med'){$('country').value='World';g='World'}
 let t=g==='World'?F:D.global.countries.find(x=>x.country===g)
 list=src==='med'?D.cohorts.filter(x=>x.group==='TITLE'):t.fields
 note=src==='med'?'32 selected title queries across MED journal articles. Terms use Europe PMC search semantics. Each row links to its exact search.':n(t.fields.length)+' medical subfields with articles before filtering. '+n(t.count)+' retraction flags among '+n(t.total)+' articles. '+(g==='World'?refs(F):a('https://api.openalex.org/works?filter=from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27,institutions.country_code:'+g+'&group_by=primary_topic.subfield.id&per_page=100&include_pulled=true','Live subfield query'))
 where=src==='med'?'Europe PMC MED 2015–20 TITLE':'OpenAlex Medicine 2015–20 '+g
 }else{
 $('yr').disabled=src!=='oa'
 let j=val('yr')?D.global.years.indexOf(+val('yr')):-1
 list=src==='oa'?D.global.countries.map(x=>({...x,total:j<0?x.total:x.years[j][0],count:j<0?x.count:x.years[j][1]})).filter(x=>x.total>0):D.geo[src].map(x=>({name:x.country,count:x.retractions,total:x.publications}))
 where=src==='oa'?'OpenAlex Medicine '+(val('yr')||'2015–20'):'Sebo 1996–2023 '+src
 note=src==='oa'?'Any listed institutional affiliation in that country earns full credit. Country totals overlap. Groups with zero output in a selected year are omitted. Worldwide reference rate for this window is '+f(j<0?r(F):10000*D.global.world.years[j][1]/D.global.world.years[j][0])+' per 10,000.':E(D.geo.scope)+' '+a(D.geo.url,'Sebo & Sebo, JMIR')+' · '+a(D.geo.license,'CC BY 4.0')+' · '+E(D.geo.copyright)
 }
 list=list.filter(x=>x.total>=Number(val('min'))&&has(x.name,x.id,x.ror)).sort((a,b)=>val('sort')==='name'?a.name.localeCompare(b.name):val('sort')==='rate'?r(b)-r(a):b[val('sort')]-a[val('sort')])
 const max=Math.max(0.01,...list.map(r))
 out+=alertBox(note)
 out+=listing(list,[tab==='Institutions'?'Affiliation':tab==='Subjects'?'Subject':'Country or territory','#Flagged','#Articles / output','#Per 10,000'],(x,i)=>'<tr><td><button class="link" onclick="row('+i+')">'+E(x.name)+'</button> '+(tab==='Institutions'?tag(x.group):'')+(x.count<5?' <small>Fewer than 5</small>':'')+'</td><td class="right">'+n(x.count)+'</td><td class="right">'+n(x.total)+'</td><td class="right"><div class="rate">'+track(100*r(x)/max)+'<b>'+f(r(x))+'</b></div></td></tr>',[['Source and cohort','Name','Group','ID','Retraction indicators','Denominator','Per 10k','Query or ROR'],...list.map(x=>[where,x.name,x.group,x.id,x.count,x.total,r(x),x.ror||x.query||x.receipts?.[0]?.url])])
 }else if(tab==='Flag check'){
 const list=D.works.filter(x=>pick('kind',x[3])&&pick('field',ff(x[2]))&&has(x[0],x[1]))
 out+=tiles([['Retraction',n(D.works.filter(x=>x[3]==='Retraction').length),'Exact DOI match'],['Reinstatement','2','Check document history'],['Other events','10','Corrections or concerns'],['Unresolved','1,282','1,150 unmatched + 132 no DOI']])
 out+=alertBox('Counts above cover the full cohort. The table reflects your filters. The source flags stay unchanged so you can reproduce the comparison.')
 out+=listing(list,['OpenAlex ID','Original DOI','Primary subject','RW record'],(x,i)=>'<tr><td><button class="link" onclick="workDetail('+i+')">'+E(x[0])+'</button></td><td class="title">'+(x[1]?doi(x[1]):'Unavailable')+'</td><td>'+E(ff(x[2]))+'</td><td>'+tag(x[3],x[3]==='Reinstatement')+'</td></tr>',[['OpenAlex','DOI','Subject','RW match','RW event IDs'],...list.map(x=>[x[0],x[1],ff(x[2]),x[3],x[4].map(e=>e[0]).join(';')])])
 if(k==='Reinstatement')out+=panel('Why article status requires context','<p>Cambridge withdrew the retraction of a letter after reviewing its disclosure history. '+doi('10.1017/cem.2018.48')+'</p><p>In the second case, the publisher identifies the withdrawn document as a corrigendum. '+doi('10.1016/j.ejogrb.2018.10.050')+'</p>')
 }else if(tab==='Notices'){
 const list=D.rows.filter(x=>pick('kind',x[6])&&(!g||(g==='focus'?focus.some(c=>x[8].includes(region[c])):x[8].includes(g)))&&(!val('field')||x[9].includes(val('field')))&&(!val('reason')||(val('reason')==='ff'?flag(x):x[10].includes(val('reason'))))&&has(...x.slice(0,6))).sort((x,y)=>y[7].localeCompare(x[7]))
 out+=alertBox('<b>'+n(list.length)+' matching records</b> · '+n(list.filter(flag).length)+' carry a fabrication or falsification reason. Tags can overlap and carry no finding about any particular person. '+a('https://retractionwatch.com/retraction-watch-database-user-guide/retraction-watch-database-user-guide-appendix-b-reasons/','Definitions'))
 out+=listing(list,['Notice date','Article','Affiliation countries','Event'],(x,i)=>'<tr><td>'+x[7]+'<br><small>RW '+x[0]+'</small></td><td class="title"><button class="link" onclick="notice('+i+')">'+E(x[1]||x[2]||(x[3]?'PMID '+x[3]:'Record '+x[0]))+'</button><br><small>'+E(x[3]?'PMID '+x[3]:'')+'</small></td><td>'+E(x[8].join(', '))+'</td><td>'+tag(x[6])+'</td></tr>',[['Record ID','Title','DOI','PMID','Notice DOI','Notice PMID','Type','Notice date','Countries','HSC fields','Reasons'],...list.map(x=>x.map(t=>Array.isArray(t)?t.join('; '):t))])
 }else if(tab==='Findings'){
 const list=D.cases.filter(c=>c.role==='finding'&&pick('country',c.country)&&pick('kind',c.status)&&has(c.person,c.unit,c.field,c.institution,c.authority,...c.dois)).sort((a,b)=>b.date.localeCompare(a.date))
 out+=tiles([['Decision records',list.length,'Selected official sources'],['Named people',new Set(list.map(c=>c.person).filter(Boolean)).size,'No inferred identities'],['Linked articles',new Set(list.flatMap(c=>c.dois)).size,'Distinct original DOIs'],['Countries',new Set(list.map(c=>c.country)).size,'Jurisdictions represented']])
 out+=listing(list,['Respondent','Institutional context','Field','Record','#DOIs'],(x,i)=>'<tr><td><button class="link" onclick="caseFile(\''+x.id+'\')">'+E(x.person||'Unnamed in source')+'</button><br><small>'+x.date+' · '+x.country+'</small></td><td>'+E(x.institution)+'<br><small>'+E(x.unit)+'</small></td><td>'+E(x.field)+'</td><td>'+tag(x.status)+'</td><td class="right">'+x.dois.length+'</td></tr>',[['ID','Authority','Date','Decision','Person','Country','Institution','Unit','Field','Summary','Scope','Linked DOIs','Sources'],...list.map(c=>[c.id,c.authority,c.date,c.status,c.person,c.country,c.institution,c.unit,c.field,c.summary,c.scope,c.dois.join('; '),c.sources.map(x=>x.url).join('; ')])])
 }else if(tab==='Paper audit'){
 let xs=P.filter(([d,x])=>x.role===val('scope')),list=xs.filter(([d,x])=>(val('match')==='diff'?x.match.endsWith('only'):pick('match',x.match))&&has(d,x.pmid,x.title,x.journal,...x.notices))
 out+=tiles(cats.map(k=>[k,countOf(xs,k),'Of '+xs.length+' linked DOIs']))+alertBox('Cards show the entire selected source set. The table applies your search and indicator filters. Select a title to open its decision and notice links. RW means Retraction Watch.')
 out+=listing(list,['Article','Journal','Retraction indicator'],([d,x],i)=>'<tr><td class="title"><button class="link" onclick="paper('+i+')">'+E(x.title)+'</button><br><small>'+E(d)+'</small></td><td>'+E(x.journal)+'</td><td>'+tag(x.match,x.match.endsWith('only'))+'</td></tr>',[['DOI','PMID','Title','Scope','Retraction indicator','PubMed retraction links','RW record IDs','Decision IDs'],...list.map(([d,x])=>[d,x.pmid,x.title,x.role,x.match,x.notices.join(';'),x.events.map(y=>y[0]).join(';'),D.cases.filter(c=>c.dois.includes(d)).map(c=>c.id).join(';')])])
 }else if(tab==='Money'){
 const list=D.cases.filter(c=>pick('country',c.country)).flatMap(c=>c.money.map(m=>({...m,id:c.id,date:c.date}))).filter(x=>pick('kind',x.kind)&&has(x.payer,x.recipient))
 let map=new Map;for(let x of list){let key=x.kind+' · '+x.currency;map.set(key,(map.get(key)||0)+x.amount)}
 out+='<div class="moneybox">'+[...map].map(([k,v])=>'<div class="box"><small>'+E(k)+'</small><b>'+n(v)+'</b></div>').join('')+'</div>'+alertBox('The AUD 20,000 restitution reimbursed one of the Australian grant refunds. Counting both as losses duplicates that amount. An agreed settlement or costs order alone does not demonstrate payment.')
 out+=listing(list,['Source date','Type','Payer','Recipient','#Amount'],x=>'<tr><td>'+x.date+'</td><td><button class="link" onclick="caseFile(\''+x.id+'\')">'+E(x.kind)+'</button></td><td>'+E(x.payer)+'</td><td>'+E(x.recipient)+'</td><td class="money">'+x.currency+' '+n(x.amount)+'</td></tr>',[['ID','Source date','Type','Payer','Recipient','Currency','Amount','Source'],...list.map(x=>[x.id,x.date,x.kind,x.payer,x.recipient,x.currency,x.amount,D.cases.find(c=>c.id===x.id).sources[0].url])])
 }
 $('out').innerHTML=out
}

function drawer(s){$('detail').innerHTML=s;let d=$('drawer');if(!d.open)d.showModal();d.scrollTop=0}
const sourceRow=x=>'<div class="item"><b>'+E(x[6])+'</b> · '+E(x[7])+' · RW '+x[0]+'<br>'+(x[4]?doi(x[4]):'')+' '+(x[5]?pub(x[5]):'')+(!x[4]&&!x[5]?'Notice ID unavailable':'')+'</div>'
function workDetail(i){
 const w=current[i],ex=w[1]==='10.1017/cem.2017.354'?'The journal withdrew its retraction in 2018. Read '+doi('10.1017/cem.2018.48'):w[1]==='10.1016/j.ejogrb.2015.07.009'?'The linked withdrawal concerns a corrigendum. Check the original separately.':'An index entry does not decide intent. Review the publisher’s notice.'
 drawer('<h2>'+E(ff(w[2]))+'</h2>'+workRows([w])+alertBox(ex)+'<h3>Exact DOI matches</h3>'+(w[4].map(x=>'<div class="item">'+E(x[1])+' · RW '+x[0]+' · '+E(x[2])+'<br>'+(x[3]?doi(x[3]):'')+' '+(x[4]?pub(x[4]):'')+'</div>').join('')||'No exact DOI match in this extract.'))
}
function notice(i){
 let x=current[i]
 const related=D.rows.filter(q=>q[0]===x[0]||(x[2]&&x[2]===q[2])||(x[3]&&x[3]===q[3]))
 drawer('<p>'+tag(x[6])+' · RW '+x[0]+'</p><h2>'+E(x[1]||x[2]||'Record '+x[0])+'</h2><p>'+(x[2]?doi(x[2]):'')+' '+(x[3]?pub(x[3]):'')+'</p><h4>Affiliation countries</h4><p>'+E(x[8].join(', '))+'</p><h4>Health subjects</h4><p>'+E(x[9].join(' · '))+'</p><h4>Retraction Watch reasons</h4><p>'+E(x[10].join(' · '))+'</p><h4>Health records sharing this identifier</h4>'+alertBox('Identifiers may be shared by abstracts in one collection. Check titles before equating these records. A reinstatement may change the article’s status.')+related.map(q=>sourceRow(q)+(q[0]!==x[0]?'<small>'+E(q[1])+'</small>':'')).join(''))
}
function refs(x){return x.receipts.map((z,i)=>a(z.url,i?'Retraction query '+i:'Denominator query')).join(' · ')}
function stats(x){return '<h2>'+E(x.name)+'</h2><p><b>'+n(x.count)+'</b> flagged among '+n(x.total)+' publications · '+f(r(x))+' per 10,000</p>'}
function workRows(works){return works.map(w=>'<div class="item">'+E(ff(w[2]))+' · '+tag('RW · '+w[3],w[3]==='Reinstatement')+' · '+a('https://openalex.org/'+w[0],w[0])+'<br>'+(w[1]?doi(w[1]):'DOI unavailable')+'</div>').join('')}
function school(id){
 let x=D.schools.find(v=>v.id===id)
 const base='https://api.openalex.org/works?filter=from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27,institutions.id:'+id
 drawer(stats(x)+'<p>'+a('https://openalex.org/'+id,id)+' · '+(x.ror?a(x.ror,'ROR'):'No ROR')+' · '+E(x.group)+'</p>'+alertBox('An article counts once for each listed institutional ID. The numbers cannot identify the responsible party, estimate undetected cases or establish that differences are statistically meaningful.')+'<p>'+a(base+'&include_pulled=true&per_page=1','Live total')+' · '+a(base+',is_retracted:true&include_pulled=true&per_page=100','Live flags')+'</p><h3>Flagged work IDs</h3>'+workRows(x.works.map(j=>D.works[j])))
}
function row(i){
 let x=current[i],html=stats(x)
 if(x.works)return school(x.id)
 if(x.pmids)html+='<p>'+refs(x)+'</p><p><code>'+E(x.subset)+'</code></p><h3>Flagged articles</h3><div class="pair">'+x.pmids.map(pub).join(' ')+'</div>'
 else if(tab==='Countries')html+=x.years?countryDetails(x):E(D.geo.scope)+' '+a(D.geo.sourceDocx,'Appendix 1')
 else{
 let geo=val('country')==='World'?F:D.global.countries.find(v=>v.country===val('country'))
 html+='<p>'+E(region[geo.country])+' · '+a(x.id,'Classification')+'</p><p>'+(geo.receipts?refs(geo):'')+'</p>'
 if(geo.country==='World')html+='<h3>Flagged work IDs</h3>'+workRows(D.works.filter(w=>x.id.endsWith('/'+w[2])))
 else html+=a('https://api.openalex.org/works?filter=from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.subfield.id:'+x.id.split('/').pop()+',institutions.country_code:'+geo.country+',is_retracted:true&include_pulled=true&per_page=100','Live flagged works')
 }
 drawer(html)
}
function countryDetails(x){
 let yp=x.years.map(([t,c])=>t?10000*c/t:0),mx=Math.max(...yp,.01)
 return '<p>Rates by publication year for all six years. Labels show flags per 10,000. See counts for small groups.</p>'+x.years.map(([t,c],j)=>'<div class="rank"><b>'+D.global.years[j]+' · '+n(c)+' / '+n(t)+'</b>'+track(100*yp[j]/mx)+'<b>'+(t?f(yp[j]):'—')+'</b></div>').join('')+'<button class="link" onclick="go(&quot;Subjects&quot;,{country:&quot;'+x.country+'&quot;})">View all subfields for '+E(x.name)+' →</button><h4>Primary subfields · 2015–2020</h4>'+[...x.fields].sort((a,b)=>b.total-a.total).map(s=>'<div class="edge item">'+E(s.name)+' <b>'+n(s.count)+' / '+n(s.total)+'</b></div>').join('')
}
function evidence(d){
 const x=D.papers[d]
 return '<div class="item"><p>'+tag(x.match,x.match.endsWith('only'))+' · '+E(x.journal)+' · '+E(x.date)+'</p><b>'+E(x.title)+'</b><p>'+doi(d)+' · '+pub(x.pmid)+'</p><p><b>PubMed links</b></p>'+(x.links.map(l=>'<p>'+E(l.relation)+' · '+(l.pmid?pub(l.pmid):E(l.citation))+'</p>').join('')||'<p>No selected editorial links in the snapshot.</p>')+(x.events.map(sourceRow).join('')||'<p>No exact RW event match.</p>')+'</div>'
}
function paper(i){
 let [d,x]=current[i],cs=D.cases.filter(t=>t.dois.includes(d))
 drawer('<h2>Publication history</h2>'+cs.map(c=>'<p><button class="link" onclick="caseFile(\''+c.id+'\')">'+E(c.person||c.institution)+' · '+E(c.status)+' →</button></p>').join('')+evidence(d)+alertBox('Both and neither describe retraction labels in these two extracts only. Check the publisher’s record before relying on a publication.'))
}
function caseFile(id){
 const c=D.cases.find(x=>x.id===id)
 let s='<p>'+tag(c.status)+' · '+E(c.country)+'</p><h2>'+E(c.person|| (c.role==='settlement'?c.institution:'Unnamed in source'))+'</h2><p class="muted">'+E(c.authority)+' · '+E(c.date)+(c.dateBasis?' · '+E(c.dateBasis):'')+'</p><h4>Institutional context</h4><p>'+E([c.institution,c.unit].filter(Boolean).join(' · '))+'</p><h4>What the source records</h4><p>'+E(c.summary)+'</p>'+alertBox(E(c.scope))+'<h4>Source documents</h4>'+c.sources.map(t=>'<p>'+a(t.url,t.label)+'</p>').join('')
 if(c.money.length)s+='<h4>Documented amounts</h4>'+c.money.map(m=>'<div class="item"><b>'+m.currency+' '+n(m.amount)+'</b> · '+E(m.kind)+'<br>'+E(m.payer)+' → '+E(m.recipient)+'</div>').join('')
 if(c.contextOnly)s+='<h4>Context only</h4>'+c.contextOnly.map(doi).join(' ')
 if(c.grantApplicationsArticle)s+='<h4>Separate grant reference</h4><p>'+doi(c.grantApplicationsArticle.doi)+' · '+E(c.grantApplicationsArticle.locator)+'</p>'
 s+='<h4>'+c.dois.length+' individually linked article DOIs</h4><p class="muted">Badges show where a retraction was indexed. Links may cover only part of the source’s scope.</p>'+c.dois.map(evidence).join('')
 drawer(s)
}
function calc(){
 const v=Array.from($('uncertain').querySelectorAll('input')).map(i=>Number(i.value))
 const [na,nb,aa,bb,u,w,s]=v
 if(v.some(x=>!Number.isSafeInteger(x)||x<0||x>1e7)||!na||!nb||aa+u+s>na||bb+w+s>nb||Array.from($('uncertain').querySelectorAll('input')).some(x=>x.value===''))return $('result').textContent='Enter whole numbers up to 10 million, with positive cohort sizes and all counts fitting within each cohort.'
 const H=(x,y,z)=>(aa+x+z)*nb>(bb+y+z)*na
 const robust=H(0,w,0)&&H(0,w,s), possible=H(u,0,0)||H(u,0,s)
 $('result').innerHTML='<b>'+ (robust?'A has a higher rate in every completion.':possible?'A can have a higher rate, but the order is uncertain.':'A cannot have a strictly higher rate.')+'</b><br>With no unresolved positives, A is '+f(100*aa/na)+'% and B is '+f(100*bb/nb)+'%. With only the shared unknowns positive, A is '+f(100*(aa+s)/na)+'% and B is '+f(100*(bb+s)/nb)+'%.'
}
function fundingNotes(){return panel('Funding sources and boundaries',
'<p>'+a('https://api.reporter.nih.gov/','NIH RePORTER')+' · 594 distinct papers screened, 590 PMIDs queried, 75 papers with matched projects. We combine archive identifiers, PubMed grants and RePORTER links, then match exact project numbers. Of 195 publication pointers, 190 resolve to 157 included applications for 71 papers. Whole awards include shared centers, renewals and supplements. Subprojects are excluded. Grant recipients and article affiliations can differ. The separate 12,108-PMID index expands 70 projects.</p><p>'+a('https://openpaymentsdata.cms.gov/about/api','CMS Open Payments')+' · Targeted US records. Six clinician matches were checked against 12 candidate byline identities. No inference is made from a missing profile. General transfers can include noncash benefits. A research payment associated with a study investigator can go to another recipient. We count each annual dataset and record ID once. A separate trial search uses the exact registry ID over 2019–25. The two extracts overlap.</p><p>'+a('https://github.com/Svyable/FraudLib/tree/main/observatory','Methods and source code')+' · '+a('https://github.com/Svyable/FraudLib/tree/main/bridge/payments','Lean overlap theorem')+'. The public edition uses numbered investigator roles and aggregate CMS figures. Author identity checks, decisions and individual disclosures stay in the private review edition.</p>')}
function methods(){
 header('Definitions, provenance and limits','What the evidence can establish','The calculations distinguish a published signal from an authority’s decision. A finding applies only to the conduct and people specified by the source.')
 $('out').innerHTML=panel('Can the order reverse?','<p>Use one binary criterion and two fixed paper cohorts. Shared unresolved papers must have the same outcome in both. The synthetic example begins at 6/200 versus 2/100. Change the inputs to test the sharp comparison proved in Lean.</p><div class="inputs" id="uncertain">'+['Articles in A','Articles in B','A positives','B positives','Unresolved A only','Unresolved B only','Unresolved in both'].map((l,i)=>'<label>'+l+'<input type="number" min="0" max="10000000" value="'+[200,100,6,2,0,0,10][i]+'" oninput="calc()"></label>').join('')+'</div><br><div class="alert" id="result"></div><small>All distinct unresolved papers vary independently. The browser compares exact integer products within the input bounds. It is not a running Lean kernel.</small>')+
 fundingNotes()+panel('Coverage and denominators','<p><b>OpenAlex.</b> Works classified as articles first included by publication date from 2015 through 2020 in primary field 27, Medicine. Both queries explicitly include pulled works. The numerator adds is_retracted=true. The years allow time for notices, with unequal follow-up. '+refs(F)+'.</p><p>For education institutions, take the first 200 institutional groups in the global query and each of eight original country queries. For 132 additional country and territory queries, apply the same rule and keep local education IDs with at least 500 articles. These 140 country codes each had at least 500 medical articles. For country groups require an institution in that country. Keep exact education IDs, deduplicate and join to the 4,987 flagged works by affiliation. Each work counts once per ID. Hospital and parent IDs remain separate. No language test was applied. The 5,000 minimum is an adjustable presentation choice. Look at both counts and rates. A single investigation can produce many notices.</p><p><b>Europe PMC.</b> The alternate panel queries 72 affiliation phrases and 32 title phrases in MED journal articles by first publication date, 2015–2020, adding the Retracted Publication type to the identical base query. Phrases can overlap. These results are separate from OpenAlex. '+a('https://www.nlm.nih.gov/bsd/policy/errata.html','NLM guidance')+'.</p><p><b>Historical comparisons.</b> '+E(D.geo.source)+' '+E(D.geo.copyright)+' '+a(D.geo.license,'License')+' · '+a(D.geo.url,'Study')+'. '+E(D.geo.scope)+'</p>')+
 panel('Events, decisions and corrections','<p>'+a('https://gitlab.com/crossref/retraction-watch-data/-/tree/8dba7893f97ff393b4920bb56395bc2cc54d3306','Crossref / Retraction Watch, 28 December 2026')+' contains 75,022 records. The notice view retains all 24,890 records with an HSC subject tag. Its fabrication filter uses the data, image and results falsification/fabrication codes. A code is a source label. An investigation may conclude without a finding. Records for reinstatements, concerns and corrections are less complete. '+a('https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/','Field definitions')+'.</p><p>The optional private review includes 11 decisions under 2024–26 in the '+a('https://ori.hhs.gov/content/case_summary','ORI active action index')+', one older US case and seven Canadian, UK and Australian records. The index omits expired actions. This purposive sample cannot measure prevalence. A related paper in a funding case is marked context only. The three DOJ agreements are separate.</p><p>For each linked DOI, the audit checks PubMed article types, follows RetractionIn to the notice and verifies the reverse RetractionOf link. The second indicator uses a Retraction Watch retraction row with the same original DOI or PMID in any field. Identifiers can be shared by collections. An absent match is inconclusive. Recheck source decisions, appeals and publisher updates before reuse.</p><p>For corrections, preserve the original revision and record the authority, source date, decision and affected paper. Withdraw the exact old key. Publish a replacement under a new revision. The Lean bridge uses LibLib to deduplicate surviving paper keys. It cannot certify identity, intent or truth of source data.</p>')+
 panel('Five studies on reproducibility','<p>These publications investigate statistical reliability, replication and scientific practice. They do not estimate the share of fraudulent papers or establish how peer reviewers received those concerns.</p>'+[
 ['10.1371/journal.pmed.0020124','Ioannidis · PLOS Medicine, 2005','A model of false findings under different power, bias and prior assumptions. The publisher links a 2022 correction.'],
 ['10.1001/jama.294.2.218','Ioannidis · JAMA, 2005','Of 45 highly cited studies reporting effective interventions, later evidence contradicted seven and found smaller effects for seven.'],
 ['10.1038/483531a','Begley & Ellis · Nature, 2012','Six of 53 selected cancer studies were confirmed. The selection limits generalization.'],
 ['10.1038/533452a','Baker · Nature, 2016','More than 70% of 1,576 survey respondents reported at least one unsuccessful attempt to reproduce another team’s work. The denominator is researchers.'],
 ['10.7554/eLife.71601','Errington and colleagues · eLife, 2021','The team completed 50 experiments from 23 papers covering 158 effects. Results differed across replication criteria.']].map(([d,l,t])=>'<div class="item"><b>'+E(l)+'</b><p>'+E(t)+'</p>'+doi(d)+'</div>').join(''))
 calc()
}
const H=D.nih,C=D.cms,HS=H.stats,T=C.caseStudy,isPrivate=!!C.rows
const bills={general:'General transfers',research_direct:'Direct research',research_associated:'Associated research'}
const dollars=x=>'$'+n(x),moneyText=z=>'$'+(z/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
const sumMoney=(arr,k='cents')=>arr.reduce((s,x)=>s+x[k],0),distinct=(xs,key)=>new Set(xs.map(x=>x[key])).size
const nihLink=id=>a('https://reporter.nih.gov/project-details/'+id,'Application '+id)
const paperById=new Map(H.papers.map(x=>[x.pmid,x])),appById=new Map(H.applications.map(x=>[x.id,x]))
const namedPI=x=>x.name||'Role '+x.id
function groupRows(rows,by){
 const m=new Map()
 for(const x of rows){const key=by(x);if(!m.has(key))m.set(key,[]);m.get(key).push(x)}
 return [...m].map(([id,rs])=>({id,rs,usd:sumMoney(rs,'usd')})).sort((a,b)=>b.usd-a.usd)
}
const projects=groupRows(H.applications,x=>x.core),institutes=groupRows(H.applications,x=>x.ipf)
const people=groupRows(H.applications.flatMap(x=>x.pis.map(p=>({...x,pi:p}))),x=>x.pi.id)
const pointed=new Set(H.links.map(x=>x[1]))
function action(fn,...args){
 const label=args.pop()
 return '<button class="link" onclick="'+E(fn+'('+args.map(x=>JSON.stringify(x)).join(',')+')')+'">'+E(label)+'</button>'
}
const projectButton=x=>action('showProject',x,x),paperButton=x=>action('showPaper',x,'PMID '+x),orgButton=x=>action('showOrg',x.ipf,x.org),piButton=p=>action('showPI',p.id,namedPI(p))
const fundModes=[['map','Funding overview'],['org','NIH · institutions'],['core','NIH · projects'],['awards','NIH · awards'],['papers','Papers & bylines'],['labs','Lab affiliations'],['pi','NIH · investigators'],['wide','RePORTER · wider index'],['cms','CMS · payers'],['trials','CMS · trials'],...(isPrivate?[['profiles','CMS · profiles'],['transfers','CMS · transfers'],['trialRows','Trial · 966 records']]:[])]
const fundButton=(mode,label,q='')=>action('funding',mode,q,label)
function fundingOverview(){return panel('Trace a funding record','<p>Start with a paper, follow its NIH project to a university, or check which clinical trial a manufacturer disclosed to CMS.</p><div class="legend"><button onclick="go(\'Funding\')">NIH projects <b>'+HS.cores+'</b></button><button onclick="go(\'Funding\')">CMS records <b>1,029</b></button></div>'+goBtn('Funding','Explore the sources'))}
function funding(mode='map',q=''){
 if($('drawer').open)$('drawer').close()
 pg=0
 header('US funding · selected records · USD','Follow the money','Follow a reported relationship from a paper to its source. Funding, affiliations and bylines do not establish misconduct or the amount spent on an article.')
 $('controls').innerHTML=choose('fmode','Explore',fundModes,mode)+(mode==='map'?'':(['cms','transfers'].includes(mode)?choose('flow','Payment class',[['','All classes'],...Object.entries(bills)]):mode==='awards'?choose('scope','Award scope',[['','Full histories'],['ptr','Linked application IDs']]):'')+search(mode==='wide'?'PMID, application or project':mode==='labs'?'Lab, PMID or grant':'Identifier, institution or keyword')+'<button id="csv" onclick="download()">Export CSV ↓</button>')
 $('fmode').onchange=()=>funding(val('fmode'))
 if($('q'))$('q').value=q
 for(let e of $('controls').querySelectorAll('input,select:not(#fmode)'))e.addEventListener(e.tagName==='INPUT'?'input':'change',()=>{pg=0;fundRender()})
 fundRender();window.scrollTo(0,0)
}
function pathNode(k,v,t){return '<div class="node"><small>'+E(k)+'</small><div>'+v+'</div><small>'+E(t)+'</small></div>'}
function moneySummary(rows){
 return '<div class="moneybox">'+Object.entries(bills).map(([k,v])=>{let xs=rows.filter(x=>x.kind===k);return '<div class="box"><small>'+v+'</small><b>'+moneyText(sumMoney(xs))+'</b>'+n(xs.reduce((s,x)=>s+(x.rows||1),0))+' records</div>'}).join('')+'</div>'
}
function fundMap(){
 let ca=appById.get(10411880)
 let intro=tiles([['Selected papers',HS.papers,HS.SSRI+' SSRI corpus + 3 other articles'],['Project numbers',HS.cores,n(HS.applications)+' award IDs'],['PI profiles',HS.investigators,HS.institutions+' organization IDs'],['CMS records','1,029','6 selected profiles · 2021–25']])
 let flow='<div class="nodes">'+pathNode('01 · Paper',paperButton('38840027'),'Escitalopram · 2024')+pathNode('02 · Project',projectButton(ca.core),'PubMed and RePORTER')+pathNode('03 · Award',nihLink(ca.id),'FY '+ca.fy+' · '+dollars(ca.usd))+pathNode('04 · Institution',orgButton(ca),'Psychiatry')+'</div>'
 let overview=panel('From an article to an award',flow+'<p>RePORTER points to this application. The project has nine award records totaling <b>$16,840,572</b>. Both figures describe awards to the institution.</p><div class="pair">'+fundButton('papers','Search papers')+fundButton('labs','Find a lab')+fundButton('pi','Explore PI roles')+(isPrivate?fundButton('profiles','Review CMS identity links'):'')+'</div>')
 let nih=panel('NIH award histories','<div class="big">$1.92 billion</div><p>Across '+dollars(HS.awardUSD)+' in project histories, 157 award IDs totaling <b>$117,326,213</b> have a RePORTER pointer from this paper set. The full history spans FY 1985–2026, including awards after publication.</p>'+track(100*117326213/HS.awardUSD)+'<p class="muted">6.12% of the full history by award value has a pointer. A pointer does not allocate costs.</p><div class="pair">'+fundButton('org','Institutions')+fundButton('awards','Awards')+fundButton('wide','12,108 indexed PMIDs')+'</div>')
 let ct=panel('A separate trial population','<div class="big">'+moneyText(T.cents)+'</div><p>CMS disclosures carrying '+action('showTrial',T.nct,T.nct)+' · 2019–25. Two records totaling $13,167 also occur in the six-profile panel. The combined set has <b>1,993</b> distinct CMS records.</p><p>'+pub(T.pmid)+' · <b>966</b> CMS records · 1 payer</p><div class="pair">'+fundButton('trials','Open trial index')+(isPrivate?fundButton('trialRows','Read all 966 records'):'')+'</div>')
 return intro+overview+panel('New study-wide query', '<p>Explore public CMS research transfers for A4, with separate links to institutions and NIH applications.</p>'+action('openRecord','37458272','Open A4 · NCT02008357'))+'<div class="split">'+nih+ct+'</div><h2>CMS Open Payments</h2><p class="muted">Six selected clinician profiles, 2021–25. Associated research lists an investigator and a separate recipient.</p>'+moneySummary(C.sums)+alertBox('<b>Avoiding $834,137.75 of double counting.</b> Two university payments each list two selected investigators. Each record counts once. '+fundButton('cms','Compare payers')+' · '+action('showTrial','NCT03622905','See the trial')+(isPrivate?' · '+fundButton('transfers','Inspect disclosures','NCT03622905'):''))
}
const rowCells=(...cells)=>'<tr>'+cells.map(c=>'<td>'+c+'</td>').join('')+'</tr>'
function fundRender(){
 let mode=val('fmode'),out='',items=[],cols=[],csv=[],fmt
 if(mode==='map')return $('out').innerHTML=fundMap()
 const matches=x=>has(x.id,x.number,x.core,x.org,x.dept,x.ipf,x.title,x.fy,...x.pis.map(namedPI))
 if(['core','org','pi'].includes(mode)){
  let org=mode==='org',pi=mode==='pi'
  items=(org?institutes:pi?people:projects).filter(z=>has(z.id)||(pi?z.rs.some(x=>has(namedPI(x.pi),x.core,x.org)):z.rs.some(matches)))
  const label=org?'Recipient name':pi?'Investigator role':'NIH core',title=z=>org?z.rs.at(-1).org:pi?namedPI(z.rs[0].pi):z.id
  cols=[label,'Projects','Award IDs','Linked IDs','Award value (USD)']
  csv=[['ID',...cols],...items.map(z=>[z.id,title(z),distinct(z.rs,'core'),z.rs.length,z.rs.filter(x=>pointed.has(x.id)).length,z.usd])]
  fmt=(z,i)=>rowCells(action(org?'showOrg':pi?'showPI':'showProject',z.id,title(z)),...csv[i+1].slice(2,5),'<b>'+dollars(z.usd)+'</b>')
  out=alertBox('FY 1985–2026 · '+(pi?'Multiple principal investigators can share an award. Never sum these rows. PI roles refer to projects and confer no claim to the award as personal income.':'Each award ID counts once per group. Search returns the complete history of matching groups.')+' Linked IDs have a RePORTER pointer from at least one of the 75 papers.')
 }else if(mode==='awards'){
  items=H.applications.filter(x=>(!val('scope')||pointed.has(x.id))&&matches(x)).sort((x,y)=>y.fy-x.fy||y.usd-x.usd)
  cols=['Award','FY','Project','Recipient','Award value (USD)']
  csv=[['Application ID','Award number','FY','Project','IPF','Recipient','Department','Notice date','USD','RePORTER pointer'],...items.map(x=>[x.id,x.number,x.fy,x.core,x.ipf,x.org,x.dept,x.notice,x.usd,pointed.has(x.id)])]
  fmt=x=>rowCells(nihLink(x.id)+'<br><small>'+E(x.number)+'</small>',x.fy,projectButton(x.core),orgButton(x),dollars(x.usd))
  out=alertBox('<b>'+dollars(sumMoney(items,'usd'))+'</b> in '+n(items.length)+' distinct awards, including any supplements. Subprojects are excluded.')
 }else if(mode==='papers'){
  items=H.papers.filter(x=>has(x.pmid,x.id,x.doi,x.title,...x.cores,...(x.affiliations||[]),...(x.authors||[]).map(s=>s[0])))
  cols=['Paper','Date','Bylines','Linked projects']
  csv=[['PMID','PMCID','DOI','Date','Bylines','Project numbers','Matched application IDs'],...items.map(x=>[x.pmid,x.id,x.doi,x.date,x.slots??x.authors.length,x.cores.join(' '),H.links.filter(z=>z[0]===x.pmid).map(z=>z[1]).join(' ')])]
  fmt=x=>rowCells(paperButton(x.pmid)+'<br><small>'+E(x.title||x.doi||x.id)+'</small>',E(x.date),x.slots??x.authors.length,x.cores.map(projectButton).join(' '))
  out=alertBox('75 of 594 selected papers have a matched project. A paper can link to several projects. Select its PMID to distinguish the source of each connection.')
 }else if(mode==='labs'){
  items=H.labs.filter(x=>has(x.label,x.pmid,...paperById.get(x.pmid).cores))
  cols=['Published lab label','Paper','Byline positions','Article projects']
  csv=[cols,...items.map(x=>[x.label,x.pmid,x.slots.join(' '),paperById.get(x.pmid).cores.join(' ')])]
  fmt=x=>rowCells(E(x.label),paperButton(x.pmid),x.slots.join(', '),paperById.get(x.pmid).cores.map(projectButton).join(' '))
  out=alertBox('Explicit lab labels in article affiliations only. A lab label describes a byline affiliation. The article’s projects do not establish that the lab received funding.')
 }else if(mode==='wide'){
  items=H.wider.filter(z=>has(...z,appById.get(z[2]).org))
  cols=['Project','Publication','RePORTER pointer','Award recipient']
  csv=[cols,...items.map(z=>[...z,appById.get(z[2]).org])]
  fmt=([g,p,i])=>rowCells(projectButton(g),pub(p),nihLink(i),orgButton(appById.get(i)))
  out=alertBox('Separate expansion of 70 project numbers to 12,108 distinct PMIDs. The 12,547 records are publication links. A pointer may recur across papers. This index overlaps the 75 reviewed articles.')
 }else if(mode==='cms'){
  items=C.sums.filter(z=>pick('flow',z.kind)&&has(z.payer,z.year,z.payerId)).sort((x,y)=>y.cents-x.cents)
  cols=['Payer','Year','Class','Records','Disclosed (USD)']
  csv=[['Payer ID',...cols.slice(0,-1),'USD cents'],...items.map(z=>[z.payerId,z.payer,z.year,bills[z.kind],z.rows,z.cents])]
  fmt=x=>rowCells(isPrivate?fundButton('transfers',x.payer,x.payerId):E(x.payer),x.year,bills[x.kind],x.rows,moneyText(x.cents))
  out=moneySummary(items)+alertBox('CMS Open Payments · selected six-profile panel. A payer can have several names over time. Associated research goes to a separate recipient. '+a('https://openpaymentsdata.cms.gov/','CMS records'))
 }else if(mode==='trials'){
  items=C.studies.filter(z=>has(z.title,z.id,z.sponsor,...z.references.map(x=>x.pmid)))
  cols=['Study','Sponsor','Panel records','Panel amount','PMIDs']
  csv=[['NCT','Sponsor','Records','USD cents','PMIDs'],...items.map(z=>[z.id,z.sponsor,sumMoney(Object.values(z.panel),'rows'),sumMoney(Object.values(z.panel)),z.references.map(v=>v.pmid).join(' ')])]
  fmt=(z,i)=>rowCells(action('showTrial',z.id,z.id)+'<br><small>'+E(z.title)+'</small>',E(z.sponsor),csv[i+1][2],moneyText(csv[i+1][3]),z.references.length)
  out=alertBox('74 of the 1,029 disclosures include a registry ID. The panel covers selected profiles only. See the separate study-wide search for '+action('showTrial',T.nct,T.nct)+'.')
 }else if(mode==='profiles'){
  items=C.profiles.filter(z=>has(z.name,z.npi,z.profile,clinician(z.npi).unit))
  cols=['Profile','Affiliation','Bylines linked','CMS records']
  csv=[['NPI','CMS profile',...cols],...items.map(x=>[x.npi,x.profile,x.name,clinician(x.npi).unit,clinician(x.npi).bylines.length,C.rows.filter(z=>z.npis.includes(x.npi)).length])]
  fmt=(x,i)=>rowCells(action('showProfile',x.npi,x.name),...csv[i+1].slice(3).map(E))
  out=alertBox('Private identity review · Six CMS matches among twelve candidate clinicians. Two of these six have a reviewed NIH PI link. Profile counts overlap. Unmatched records are unknown.')
 }else{
  let wide=mode==='trialRows'
  items=(wide?C.trialRows:C.rows).filter(x=>pick('flow',x.kind)&&has(x.id,x.payer,x.payerId,x.recipient,x.ccn,x.nct,x.date,x.study,...(x.npis||[]),...(x.npis||[]).map(k=>clinician(k).person))).sort((x,y)=>y.cents-x.cents)
  cols=['Record','Payer','Recipient','Class','Amount']
  csv=[['Record ID','Date','Payer','Recipient','Class','USD cents','NCT','Panel NPIs','Source'],...items.map(x=>[x.id,x.date,x.payer,x.recipient,x.kind||'study disclosure',x.cents,x.nct|| (wide?T.nct:''),(x.npis||[]).join(' '),x.url])]
  fmt=(x,i)=>rowCells(action('showTransfer',i,x.id)+'<br>'+E(x.date),E(x.payer),E(x.recipient),bills[x.kind]||'Trial research',moneyText(x.cents))
  out=wide?alertBox(moneyText(sumMoney(items))+' disclosed in matching records for '+action('showTrial',T.nct,T.nct)+'. Two trial records also appear in the six-profile panel.'):moneySummary(items)+alertBox('Associated research identifies study investigators. Read the recipient field to see who received the funds.')
 }
 $('out').innerHTML=out+listing(items,cols,fmt,csv)
}
const clinician=id=>H.clinicians.find(c=>c.npi===id)
function showOrg(id){
 let z=institutes.find(o=>o.id===id)
 drawer('<h2>'+E(z.rs.at(-1).org)+'</h2><p>IPF '+E(z.id)+' · '+n(z.rs.length)+' award IDs · '+dollars(z.usd)+'</p>'+alertBox('NIH recipient names may change over time. Selecting a project opens all its recipients.')+groupRows(z.rs,x=>x.core).map(g=>'<div class="item">'+projectButton(g.id)+' · '+dollars(g.usd)+'<br>'+E(all(g.rs.map(x=>x.dept).filter(Boolean)).join(' · '))+'<br>'+all(g.rs.flatMap(x=>x.pis.map(piButton))).join(' · ')+'</div>').join(''))
}
function showPI(id){
 let z=people.find(o=>o.id===id),c=H.clinicians?.find(x=>x.pi===id)
 drawer('<h2>'+E(namedPI(z.rs[0].pi))+'</h2><p>'+(isPrivate?'NIH investigator ID '+id:'Stable role number within this release')+' · '+z.rs.length+' award IDs</p>'+alertBox('This role identifies a principal investigator. The award goes to the listed institution. PI portfolios overlap.')+(c?'<p>'+action('showProfile',c.npi,'Byline and clinician evidence')+'</p>':'')+groupRows(z.rs,x=>x.core).map(g=>'<div class="item">'+projectButton(g.id)+' · '+g.rs.length+' awards · '+dollars(g.usd)+'<br>'+all(g.rs.map(orgButton)).join(' · ')+'</div>').join(''))
}
function showProject(id){
 let z=projects.find(o=>o.id===id),papers=H.papers.filter(p=>p.cores.includes(id)),more=H.wider.filter(v=>v[0]===id)
 drawer('<h2>'+E(id)+'</h2><p>'+E(z.rs.at(-1).title)+'</p><p>'+z.rs.length+' award IDs · <b>'+dollars(z.usd)+'</b></p>'+alertBox('Award histories may include renewals and supplements after publication. No amount is allocated to a paper.')+'<h3>Selected papers</h3>'+papers.map(p=>paperButton(p.pmid)).join(' · ')+(more.length?'<p>'+fundButton('wide','All '+n(more.length)+' indexed links',id)+'</p>':'')+'<h4>Institutional awards</h4>'+z.rs.map(x=>'<div class="item"><b>FY '+x.fy+' · '+dollars(x.usd)+'</b> · '+nihLink(x.id)+'<br>'+orgButton(x)+' · '+E(x.dept)+'<br>'+E(x.number)+' · '+E(x.notice||'Notice date unknown')+'<br>'+x.pis.map(pi=>piButton(pi)+(pi.contact?' (contact PI)':' (PI)')).join(' · ')+'</div>').join(''))
}
function showPaper(id){
 let x=paperById.get(id),labs=H.labs.filter(l=>l.pmid===id)
 let content='<p>'+pub(id)+' · '+E(x.date)+'</p><h2>'+E(x.title||x.id)+'</h2><p>'+(x.doi?doi(x.doi):'')+' · '+a('https://pmc.ncbi.nlm.nih.gov/articles/'+x.id+'/','Full text')+'</p>'+alertBox('Project identifiers can appear in several sources. RePORTER links publications at project level. A pointer cannot establish which installment funded this article.')+'<h3>Source by project</h3>'
 for(const g of x.cores){
  let ev=[['acknowledged','Archive'],['indexed','PubMed'],['reported','RePORTER']].filter(([k])=>x[k].includes(g)).map(([,s])=>tag(s))
  content+='<div class="item">'+projectButton(g)+' · '+ev.join(' ')+H.links.filter(([p,i])=>p===id&&appById.get(i).core===g).map(([,i])=>'<br>'+nihLink(i)+' · '+orgButton(appById.get(i))).join('')+'</div>'
 }
 if(labs.length)content+='<h3>Lab affiliations</h3>'+labs.map(l=>'<p>'+E(l.label)+' · slots '+l.slots.join(', ')+'</p>').join('')
 if(x.authors)content+='<h3>Bylines and affiliations</h3>'+x.authors.map(([nm,aff],i)=>{
  let r=H.clinicians.find(c=>c.bylines.some(l=>l.pmcid===x.id&&l.slot===i+1))
  return '<div class="item"><b>'+(i+1)+' · '+E(nm)+'</b> '+(r?action('showProfile',r.npi,'Review identity'):'')+'<br>'+aff.map(j=>E(x.affiliations[j])).join('<br>')+'</div>'
 }).join('')
 else content+='<p>'+x.slots+' byline positions. Check affiliations in the original paper.</p>'
 drawer(content)
}
function showProfile(id){
 let c=clinician(id),p=C.profiles.find(z=>z.npi===id),xs=C.rows.filter(z=>z.npis.includes(id))
 let trail=c.bylines.map(b=>{let art=H.papers.find(s=>s.id===b.pmcid);return paperButton(art.pmid)+' · slot '+b.slot}).join('<br>')
 drawer('<h2>'+E(c.person)+'</h2><p>'+E(c.unit)+'</p>'+alertBox('Private candidate match based on byline, name, specialty and location. Neither agency certifies the crosswalk. No CMS transfer is presumed to fund a linked paper.')+'<p>'+a(c.faculty,'Faculty source')+' · '+a(c.nppes,'NPPES query')+' · NPI '+E(id)+'</p><p>'+trail+'</p><p>'+(c.pi?action('showPI',c.pi,'NIH PI '+c.pi):'No reviewed PI link here')+'</p>'+(p?'<h3>'+a(p.url,'CMS profile '+p.profile)+'</h3><p>2021–25 · shared disclosures also appear on other profiles. Associated research goes to a separate recipient.</p>'+moneySummary(xs)+fundButton('transfers','Review '+xs.length+' disclosures',id):'<p>No matched CMS profile in this panel. Payments are unknown.</p>'))
}
function showTrial(id){
 let z=C.studies.find(x=>x.id===id),ct=id===T.nct
 let parts=Object.entries(T.byRecipientType)
 let chart=Object.entries(T.byYear).map(([y,v])=>'<div class="rank charges"><b>'+y+' · '+v.rows+'</b>'+track(100*v.cents/Math.max(...Object.values(T.byYear).map(r=>r.cents)))+'<b class="right">'+moneyText(v.cents)+'</b></div>').join('')
 drawer('<p>'+a(z.url,id)+'</p><h2>'+E(z.title)+'</h2><p>Sponsor · '+E(z.sponsor)+'</p>'+alertBox('A registry reference connects a publication to a study. It cannot establish a payment to an author for that publication.')+'<h3>Six-profile panel</h3>'+Object.entries(z.panel).map(([k,v])=>'<p>'+bills[k]+' · '+v.rows+' records · '+moneyText(v.cents)+'</p>').join('')+(isPrivate?fundButton('transfers','Check panel records',id):'')+(ct?'<h4>Separate study-wide query · 2019–25</h4><p>'+moneyText(T.cents)+' across 966 records, including the two panel records. Payer · '+E(C.payer)+'</p>'+chart+'<small>No 2025 matches.</small>'+parts.map(([k,v])=>'<div class="item">'+E(k)+' · '+v.rows+' · <b>'+moneyText(v.cents)+'</b></div>').join('')+(isPrivate?fundButton('trialRows','Inspect 966 records'):''):'')+'<h4>Registry references with explicit NCT identifiers</h4>'+z.references.map(x=>'<div class="item">'+pub(x.pmid)+' · '+E(x.type)+'</div>').join(''))
}
function showTransfer(i){
 let x=current[i],id=x.nct||(val('fmode')==='trialRows'?T.nct:'')
 drawer('<p>'+a(x.url,'CMS record '+x.id)+' · '+E(x.date)+'</p><h2>'+moneyText(x.cents)+'</h2><p>'+E(bills[x.kind]||'Trial research')+' · '+E(x.category)+' · '+E(x.form)+'</p><h4>Payer</h4><p>'+E(x.payer)+'</p><h4>Reported recipient</h4><p>'+E(x.recipient)+' · '+E(x.recipientType)+(x.ccn?' · CCN '+E(x.ccn):'')+'</p><p>Disputed · '+E(x.disputed)+'</p>'+(x.thirdParty?'<p>Third party · '+E(x.thirdParty)+'</p>':'')+(x.npis||[]).map(k=>'<p>'+action('showProfile',k,clinician(k).person)+(x.recipientNpi===k?' · recipient':' · associated investigator')+'</p>').join('')+'<p>'+E(x.study)+'</p>'+(id?action('showTrial',id,id):'No exact trial identifier here.'))
}

const landing={'#review':'Follow-up','#review-funding':'Follow-up','#variance':'Follow-up','#checks':'Checks','#connections':'Connections','#a4':'Connections','#funding':'Funding','#countries':'Countries','#subjects':'Subjects','#institutions':'Institutions','#trials':'Funding'}
go(landing[location.hash]||'Overview',{view:({'#review-funding':'funding','#variance':'variance'})[location.hash]})
if(location.hash==='#a4')recordPanel('37458272')
if(location.hash==='#trials')funding('trials')
