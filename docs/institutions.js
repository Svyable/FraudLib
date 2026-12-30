// SPDX-License-Identifier: 0BSD
'use strict'
const fold = x => String(x ?? '').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().trim()
const unique = xs => [...new Set(xs)]
const order = (a,b) => a.name.localeCompare(b.name)
const release = 'observatory-data.gz'
function directory(d,reviewData,inventory) {
  const schools = d.schools.map(s => {
    const records = s.works.map(i => {
      const [work,doi,,match,events] = d.works[i]
      return {work,doi,match,events:events.map(([id,type,date,notice,pmid])=>({id,type,date,notice,pmid}))}
    })
    const keys = records.flatMap(r=>[r.work,r.doi,...r.events.flatMap(e=>[e.notice,e.pmid])])
    return {key:'oa-'+s.id,name:s.name,region:s.group,ror:s.ror,total:s.total,records,
      search:fold([s.name,s.group,s.id,s.ror,...keys.filter(Boolean)].join(' '))}
  }).sort(order)
  const refs = new Map(), recipients = new Map()
  for (const [pmid,id] of d.nih.links) {
    if (!refs.has(id)) refs.set(id,[])
    refs.get(id).push(pmid)
  }
  for (const a of d.nih.applications) {
    if (!recipients.has(a.ipf)) recipients.set(a.ipf,[])
    recipients.get(a.ipf).push({recipient:a.org,fy:a.fy,application:a.id,number:a.number,core:a.core,pmids:refs.get(a.id)||[]})
  }
  const awards = Array.from(recipients,([id,records])=>{
    records.sort((a,b)=>b.fy-a.fy)
    const names = unique(records.map(r=>r.recipient))
    return {key:'nih-'+id,name:names[0],names,records,
      search:fold([id,...names,...records.flatMap(r=>[r.application,r.number,r.core,...r.pmids])].join(' '))}
  }).sort(order)
  const offices = Object.entries(reviewData?.groups||{}).map(([core,group])=>{
    const records=reviewData.rows.filter(r=>r.core===core).map(r=>{
      const p=inventory.papers.find(x=>x.pmid===r.pmid)
      return {...r,doi:p.doi,original:p.raw,prior:p.prior,sources:p.sources.map(i=>inventory.cases[i-1].source)}
    })
    return {key:'ori-'+core,...group,asOf:reviewData.date,records,
      search:fold([group.name,core,...records.flatMap(r=>[r.topic,r.journal,r.doi,r.pmid,r.original,...r.cores])].join(' '))}
  }).sort(order)
  return [schools,awards,offices]
}
function findRows(rows,q) {
  const query = fold(q).replace(/^https?:\/\/(?:dx\.)?(doi.org|openalex.org|ror.org)\//,'')
  return rows.filter(x=>x.search.includes(query))
}
const plans = [
  ['Confirm the campus, unit and affiliation dates against local records.','Assign an independent reviewer and document the response, amendments and closure date.'],
  ['Verify the contribution and version you plan to rely on.','Ask for data provenance, replication materials and a written agreement on responsibilities.'],
  ['Verify the exact application, project period and investigator role in the official file.','Check any applicable decision and its current scope independently. Give the applicant a chance to clarify.'],
  ['Reconcile the title, DOI, version and notice direction with the publisher.','Check for later corrections or reinstatements and invite a response before editorial action.'],
  ['Check the specific program and supervisor. Historical campus totals cannot describe your lab.','Ask current students about supervision, data access, reporting channels and options to change advisers.']
]
const caution = 'Association does not establish misconduct. Verify identity, current status and any response before making a decision.'
const scope = [
  'OpenAlex Medicine · 2015–2020 · selected education institutions. A work can appear at several institutions. Retraction Watch matches are by DOI and can include shared identifiers.',
  'NIH RePORTER · selected project histories. A publication pointer is an index link. It does not establish spending on a paper, misuse or a connection to any flagged work.',
  'Selected ORI follow-up records. The office is a contact for verification. Journal correspondence and final publication outcomes remain unverified in this snapshot.'
]
// Resolve the fixed projection independently of the rolling portfolio catalog.
function annotate(schools, refs) {
  const withheld = new Set(refs?.excluded)
  for (const school of schools) for (const r of school.records) {
    const held = r.events.some(e=>withheld.has(e.id))
    if (r.events.length && (!refs || held)) r.match = 'Review document roles'
    for (const e of r.events) {
      if (!refs || withheld.has(e.id)) {
        e.type = refs ? 'Article and notice roles conflict · held' : 'Role check unavailable'
        e.date = e.notice = e.pmid = ''
        e.held = true
      } else {
        const flag = refs.caution[e.id]
        if (flag?.unknown) e.date = ''
        if (flag?.shared) e.shared = true
      }
    }
  }
}
if (typeof module !== 'undefined') module.exports = {directory,findRows,release,annotate}
else start().catch(()=>{document.getElementById('status').textContent='Snapshot unavailable. Reload in a current browser or open the Observatory.'})
async function start(){
  const $ = id=>document.getElementById(id)
  const res = await fetch(release,{cache:'no-cache'})
  if(!res.ok) throw Error('snapshot')
  const bytes = new Uint8Array(await res.arrayBuffer())
  const raw = new Blob([bytes]).stream()
  const data = await new Response(bytes[0]===31 ? raw.pipeThrough(new DecompressionStream('gzip')) : raw).json()
  const sets = directory(data,review,evidence)
  const refs = await fetch('portfolio-references.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).catch(()=>null)
  annotate(sets[0], refs?.caution && refs?.excluded?.length ? refs : null)
  const profile = $('profile'), q = $('q'), mode = $('mode'), role = $('role')
  const add = (parent,tag,value,cls)=>{
    const el=document.createElement(tag)
    el.textContent=value
    if(cls) el.className=cls
    parent.append(el)
    return el
  }
  function link(parent,url,label){
    if(!/^https:\/\//i.test(url)) return
    const a=add(parent,'a',label)
    a.href=url
    a.target='_blank'
    a.rel='noopener noreferrer'
    parent.append('  ')
  }
  const doi=(el,id)=>link(el,'https://doi.org/'+id.split('/').map(encodeURIComponent).join('/'),id)
  const pub=(el,id)=>link(el,'https://pubmed.ncbi.nlm.nih.gov/'+id+'/','PMID '+id)
  let selected,limit,results
  function render(){
    profile.replaceChildren()
    profile.hidden=!selected
    if(!selected) return
    const m=mode.selectedIndex, {search,...item}=selected
    const steps=plans[role.selectedIndex]
    const id=item.key.slice(item.key.indexOf('-')+1)
    add(profile,'small',m===2?'ORI FOLLOW-UP · '+item.asOf:m?'NIH RECIPIENT · IPF '+id:'OPENALEX · '+item.region+' · '+id)
    add(profile,'h2',item.name)
    if(m===2){
      add(profile,'h3',item.records.length+' articles for follow-up')
      add(profile,'p',item.action)
      add(profile,'p',item.support)
      if(item.extraURL) link(profile,item.extraURL,'Full text')
    }else if(m){
      add(profile,'h3',item.records.length+' applications across '+unique(item.records.map(r=>r.core)).length+' projects')
      add(profile,'p','Recipient names on file · '+item.names.join(' / '))
    }else{
      add(profile,'h3',item.records.length+' flagged articles out of '+item.total.toLocaleString('en-US'))
      link(profile,'https://openalex.org/'+id,'Institution record')
      if(item.ror) {
        link(profile,item.ror,item.ror)
        add(profile,'a','Worldwide record').href='world.html#org/'+encodeURIComponent(item.ror.split('/').pop())
      }
      const api='https://api.openalex.org/works?filter=from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27,institutions.id:'+id
      link(profile,api+',is_retracted:true&include_pulled=true','Check live flags')
    }
    if (m!==2) {
      const route = m===1 ? 'recipient/nih%3A' : 'school/'
      const label = m===1 ? 'Check wider publication pointers and notices →' : 'Check journal histories and federal references →'
      add(profile,'a',label,'portfolio').href='portfolio.html#'+route+encodeURIComponent(id)
    }
    add(profile,'p',scope[m]+' '+caution,'note')
    add(profile,'h3',role.selectedOptions[0].textContent+' review')
    const ol=add(profile,'ol','')
    if(m===2 && [0,2].includes(role.selectedIndex)) add(ol,'li',role.selectedIndex===0?item.university:item.funder)
    steps.forEach(s=>add(ol,'li',s))
    const buttons=add(profile,'div','','row')
    add(buttons,'button','Print review').onclick=()=>window.print()
    add(buttons,'button','Save JSON').onclick=()=>{
      const packet={reviewAs:role.selectedOptions[0].textContent,exportedAt:new Date().toISOString(),sources:(m===2?['actions-data.js','outcomes-data.js']:[release]).map(path=>new URL(path,location.href).href),scope:scope[m],caution,steps,item}
      const a=document.createElement('a')
      a.href=URL.createObjectURL(new Blob([JSON.stringify(packet,null,2)],{type:'application/json'}))
      a.download=item.key+'.json'
      a.click()
      setTimeout(()=>URL.revokeObjectURL(a.href),30000)
    }
    if(!item.records.length) add(profile,'p','No flags in this cohort. Other years, fields or affiliations may have different records.')
    for(const r of item.records){
      const box=add(profile,'section','')
      if(m===2){
        add(box,'h3',r.topic)
        add(box,'p',r.journal+' · '+r.year)
        add(box,'p',r.check)
        if(r.original) add(box,'p','Source spelling · '+r.original)
        doi(box,r.doi)
        pub(box,r.pmid)
        link(box,r.publisher,'Publisher')
        for(const url of r.sources) link(box,url,'ORI source')
        pub(box,r.federal)
        if(r.earlier||r.prior) doi(add(box,'p','Earlier material · '),r.earlier||r.prior)
      }else if(m){
        add(box,'b','FY '+r.fy+' · '+r.number+' · '+r.recipient)
        const p=add(box,'p','')
        link(p,'https://reporter.nih.gov/project-details/'+r.application,'Application '+r.application)
        add(p,'a','Check wider index').href='portfolio.html#grant/nih%3A'+encodeURIComponent(r.application)
        p.append('  ')
        if(!r.pmids.length) p.append('No direct paper pointer in this sample.')
        r.pmids.forEach(i=>pub(p,i))
      }else{
        link(box,'https://openalex.org/'+r.work,r.work)
        if(r.doi) doi(box,r.doi)
        else box.append('DOI unavailable')
        add(box,'p','Retraction Watch · '+r.match,'tag')
        for(const e of r.events){
          const p=add(box,'p',e.type+' · '+(e.date||'Date unverified')+' · RW '+e.id+' ')
          if(e.held) continue
          if(e.shared) p.append('Shared article and notice identifier. Verify the publisher history. ')
          if(e.notice) doi(p,e.notice)
          if(e.pmid) pub(p,e.pmid)
          if(!e.notice&&!e.pmid) p.append('Notice identifier unavailable')
        }
        if(!r.events.length) add(box,'p','No matched event in this extract. Check the publisher’s history.')
      }
    }
  }
  function list(){
    $('list').replaceChildren()
    for(const row of results.slice(0,limit)){
      const b=add($('list'),'button',row.name)
      add(b,'span',[row.region,row.key].filter(Boolean).join(' · '))
      b.setAttribute('aria-current',String(row===selected))
      b.onclick=()=>{
        selected=row
        history.replaceState(null,'','#'+encodeURIComponent(row.key))
        list()
        render()
        profile.focus()
      }
    }
    $('more').hidden=limit>=results.length
  }
  function refresh(key){
    const m=mode.selectedIndex
    $('prompt').textContent=m===2?'Office, journal, grant, PMID or DOI':m?'Recipient, IPF, project, application or PMID':'Institution, ROR, OpenAlex ID or DOI'
    results=findRows(sets[m],q.value)
    selected=results.find(r=>r.key===key)
    limit=Math.max(12,results.indexOf(selected)+1)
    if(!key) history.replaceState(null,'',location.pathname+location.search)
    $('status').textContent=(key&&!selected?'Profile unavailable. ':'')+results.length+' of '+sets[m].length+(m===2?' review offices':m?' recipients':' institutions')+(results.length?' · Select a record to review.':' · Check spelling or coverage. No match is inconclusive.')
    list()
    render()
  }
  function route(){
    const key=location.hash.slice(1)
    mode.selectedIndex=key.startsWith('ori-')?2:key.startsWith('nih-')?1:0
    q.value=''
    refresh(key)
  }
  $('more').onclick=()=>{limit+=30;list()}
  q.oninput=()=>refresh()
  mode.onchange=()=>{q.value='';refresh()}
  role.onchange=render
  window.onhashchange=route
  route()
  q.disabled=false
}