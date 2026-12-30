// SPDX-License-Identifier: 0BSD
// Public exposure is a join of source references. Each award carries one budget.
;(function () {
  'use strict'
  const feeds = {
    cihr: ['CAD','CIHR · Canada','Full award, indexed grant reference'],
    ukri: ['GBP','UKRI · United Kingdom','MRC award, reported output'],
    nhmrc: ['AUD','NHMRC · Australia','Award amount in the research extract'],
    eu: ['EUR','Horizon Europe','Maximum project contribution, coordinator shown'],
    snsf: ['CHF','SNSF · Switzerland','Approved funding, reported output'],
    kaken: ['JPY','KAKENHI · Japan','Direct and indirect project budget'],
    nih: ['USD','NIH · United States','Application amount, direct RePORTER publication pointer']
  }
  // Keyed to the dated source reviews in network.js. A changed tuple requires new review.
  const controls = [
    ['ukri','MR/L012618/1','10.1073/pnas.1518634113',8073,'Correction','10.1073/pnas.1704696114'],
    ['nhmrc','1194713','10.1016/j.drugalcdep.2024.112428',56862,'Reinstatement','10.1016/j.drugalcdep.2024.112428'],
    ['eu','101069213','10.1038/s41467-022-34704-9',70927,'Retraction','10.1038/s41467-026-73429-x']
  ]
  const labels = {
    reviewed:'Source review · 29 Dec 2026',
    concordant:'Article DOI and PMID agree',
    index:'Article DOI only',
    conflict:'Article PMIDs disagree'
  }
  const scope = 'An indexed publication link cannot identify the amount spent on a paper or establish misconduct or loss. Check current notices and the award file before acting.'
  const check = (ok,msg) => { if(!ok) throw new Error(msg) }
  const id = x => String(x || '')
  const norm = s => String(s).trim().toLowerCase()
  const unique = xs => [...new Set(xs)]
  const groupBy = (xs,key)=>{
    const groups = new Map()
    for(const x of xs){
      const k = key(x)
      if(!groups.has(k)) groups.set(k,[])
      groups.get(k).push(x)
    }
    return groups
  }
  const awardKey = r => JSON.stringify([r.feed,r.grant])
  function rows(db) {
    check(db.version === 2 && db.edition === 'public','Expected public funding release v2')
    const index = new Map(), events = new Set(), out = []
    for(const e of db.feeds.rw.rows){
      check(!events.has(e[0]),'Duplicate notice ID')
      events.add(e[0])
      if(!e[1]) continue
      const key = norm(e[1])
      if(!index.has(key)) index.set(key,[])
      index.get(key).push(e)
    }
    for(const [feed,[currency]] of Object.entries(feeds)){
      const seen = new Set()
      for(const g of db.feeds[feed].grants){
        const grant = id(g.id)
        check(grant && !seen.has(grant),'Duplicate or missing grant ID')
        seen.add(grant)
        check(g.currency===currency && /^\d+\.\d{2}$/.test(g.amount),'Invalid budget')
        const dois = new Set()
        for(const p of g.papers){
          const doi = norm(p.doi)
          check(/^10\.\d{4,9}\/\S+$/.test(doi) && !dois.has(doi),'Invalid or duplicate grant DOI')
          dois.add(doi)
          for(const e of index.get(doi)||[]){
            const [eventId,,articlePMID,noticeDOI,noticePMID,type,date] = e
            const conflict = p.pmid && articlePMID && id(p.pmid)!==id(articlePMID)
            const reviewed = controls.some(([f,a,d,i,t,n])=>f===feed && grant===a && d===doi &&
              eventId===i && type===t && n===noticeDOI)
            const tier = conflict?'conflict':reviewed?'reviewed':p.pmid && articlePMID?'concordant':'index'
            out.push({
              feed,grant,recipient:g.org,recipientId:id(g.orgId),amount:g.amount,currency,
              core:g.core || '',grantURL:g.url,paperURL:p.url,doi,journal:p.journal || e[10] || '',
              year:p.year || null, paperPMID:id(p.pmid), articlePMID:id(articlePMID),
              eventId,type,date:e[9].some(x=>/date.*unknown/i.test(x)) ? null : date,
              noticeDOI,noticePMID,tier
            })
          }
        }
      }
    }
    return out.sort((a,b)=>(b.date||'').localeCompare(a.date||'') || b.eventId-a.eventId)
  }
  // Apply the filter to award-paper pairs. Keep simultaneous and later events visible.
  function select(all,feed='',kind='',tier='',query=''){
    const q = norm(query).normalize('NFKD').replace(/\p{M}/gu,'')
    const matches = all.filter(r=>(!feed || r.feed===feed) && (!kind || r.type===kind) &&
      (!tier || r.tier===tier) && (!q || norm([r.recipient,r.recipientId,r.grant,r.core,r.doi,
        r.journal,r.eventId,r.noticeDOI,r.paperPMID,r.articlePMID,r.noticePMID].join(' '))
        .normalize('NFKD').replace(/\p{M}/gu,'').includes(q)))
    const key = r => JSON.stringify([r.feed,r.grant,r.doi])
    const pairs = new Set(matches.map(key))
    return all.filter(r=>pairs.has(key(r)))
  }
  function summarize(items){
    const accepted = items.filter(r=>r.tier!=='conflict')
    const awards = new Map(), totals = {}
    for(const r of accepted){
      const key = awardKey(r)
      const old = awards.get(key)
      if(old){
        check(old.amount===r.amount && old.currency===r.currency,'Conflicting award values')
        continue
      }
      awards.set(key,r)
      const t = totals[r.feed] ||= {currency:r.currency,awards:0,minor:0n}
      t.awards++
      t.minor += BigInt(r.amount.replace('.',''))
    }
    for(const t of Object.values(totals)){
      t.amount = String(t.minor/100n)+'.'+String(t.minor%100n).padStart(2,'0')
      delete t.minor
    }
    return {awards:awards.size,papers:unique(accepted.map(r=>r.doi)).length,
      notices:unique(accepted.map(r=>r.eventId)).length,conflicts:items.length-accepted.length,totals}
  }
  async function read(){
    const res = await fetch('network.gz',{cache:'no-cache'})
    check(res.ok,'Cannot load funding data')
    const bytes = new Uint8Array(await res.arrayBuffer())
    const raw = new Blob([bytes]).stream()
    return new Response(bytes[0]===31?raw.pipeThrough(new DecompressionStream('gzip')):raw).json()
  }
  const doiURL = d=>'https://doi.org/'+d.split('/').map(encodeURIComponent).join('/')
  const add = (parent,tag,value='',cls='')=>{
    const el = document.createElement(tag)
    el.textContent = value
    if(cls) el.className = cls
    parent.append(el)
    return el
  }
  function link(el,url,label){
    if(!/^https:\/\/\S+$/i.test(url)) return
    const a = add(el,'a',label+' ↗')
    a.href = url
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
    el.append('  ')
  }
  function money(t){
    const [whole,part] = t.amount.split('.')
    return t.currency+' '+BigInt(whole).toLocaleString('en-US')+(part==='00'?'':'.'+part)
  }
  async function mount(root,network){
    const db = network || await read()
    const all = rows(db)
    const checked = Object.fromEntries([...Object.keys(feeds),'rw'].map(k=>{
      const f = db.feeds[k]
      return [k,{checked:f.checked,retained:Boolean(f.retained),revision:f.revision}]
    }))
    root.replaceChildren()
    add(root,'h2','Grants and publication notices')
    const retained = Object.keys(checked).filter(k=>checked[k].retained)
    add(root,'small','Network built '+db.built+(retained.length?' · retained previous '+retained.join(', ').toUpperCase():''))
    add(root,'p','Follow the award to the article and its editorial history. Each budget counts once per funder and award, even across multiple papers. '+scope)
    const controlsEl = add(root,'div','','ex-controls')
    controlsEl.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:12px'
    const field = (label,cls,values)=>{
      const el = add(add(controlsEl,'label',label),values?'select':'input','',cls)
      el.style.cssText='width:100%;display:block;min-width:0'
      if(values) for(const [key,name] of values) add(el,'option',name).value=key
      else el.type='search'
      return el
    }
    const q = field('Recipient, grant, DOI, PMID or journal','ex-search')
    const feed = field('Funder','ex-feed',[['','All sources'],...Object.entries(feeds).map(([k,v])=>[k,v[1]])])
    const kind = field('Any event in history','ex-kind',[['','All events'],...unique(all.map(r=>r.type)).sort().map(t=>[t,t])])
    const tier = field('Evidence in history','ex-tier',[['','All evidence'],...Object.entries(labels)])
    add(root,'p','A match selects the entire award–article history, including reinstatements. Conflicting article PMIDs are set aside. Missing notices and missing awards are inconclusive.')
    const follow=add(root,'p')
    const sources = add(root,'details')
    add(sources,'summary','Sampling dates, award definitions and source credits')
    for(const [k,r] of Object.entries(checked)){
      const f = feeds[k]
      add(sources,'p',(f?f[1]+' · '+f[2]+' · '+db.feeds[k].grants.length+' awards sampled':'Crossref / Retraction Watch')+
        ' · checked '+r.checked+(r.retained?' · previous snapshot retained':''))
    }
    link(sources,new URL('network.html#methods',location.href).href,'Source receipts and licences')
    const status = add(root,'p','','ex-status')
    status.setAttribute('role','status')
    const totals = add(root,'div','','ex-totals')
    const save = add(root,'button','Export histories (JSON)','ex-export')
    save.type='button'
    const list = add(root,'div','','ex-list')
    list.style.overflowWrap='anywhere'
    const more = add(root,'button','Show more awards')
    more.type='button'
    let limit = 10
    function render(){
      follow.replaceChildren()
      link(follow,new URL('monitor.html#'+(feed.value?'watch/grant-'+feed.value:'watch'),location.href).href,feed.value?'Watch this funder':'Open subscriptions')
      link(follow,new URL('monitor.html#references',location.href).href,'Explore PubMed grant references')
      const records = select(all,feed.value,kind.value,tier.value,q.value)
      const s = summarize(records)
      status.textContent = s.awards+' awards · '+s.papers+' article DOIs · '+s.notices+' notices · '+s.conflicts+' conflicting links excluded'
      totals.replaceChildren()
      for(const [key,t] of Object.entries(s.totals)){
        add(totals,'p',feeds[key][1]+' · '+t.awards+' awards · '+money(t)+' in whole budgets')
      }
      save.disabled = !records.length
      save.onclick=()=>{
        const a = document.createElement('a')
        a.href=URL.createObjectURL(new Blob([JSON.stringify({scope,checked,labels,summary:s,records},null,2)],{type:'application/json'}))
        a.download='FraudLib-exposure.json'
        a.click()
        setTimeout(()=>URL.revokeObjectURL(a.href),30000)
      }
      list.replaceChildren()
      const groups = groupBy(records,awardKey)
      more.hidden = limit>=groups.size
      if(!records.length) add(list,'p','No matching histories in this rolling sample.')
      for(const group of [...groups.values()].slice(0,limit)){
        const r = group[0], box = add(list,'section')
        add(box,'h3',r.recipient)
        link(box,r.grantURL,feeds[r.feed][1]+' · '+r.grant)
        add(box,'p',money(r)+' · '+feeds[r.feed][2])
        for(const events of groupBy(group,r=>r.doi).values()){
          const p = events[0], title=add(box,'p')
          add(title,'strong',[p.journal,p.year].filter(Boolean).join(' · ')+' ')
          link(title,doiURL(p.doi),p.doi)
          link(title,p.paperURL,'Indexed output')
          const ul = add(box,'ul')
          for(const e of events){
            const li=add(ul,'li')
            add(li,'strong',e.type+' · '+(e.date || 'Date uncertain'))
            add(li,'div',labels[e.tier]+(e.tier==='conflict'?' · '+e.paperPMID+' vs '+e.articlePMID:''))
            if(e.noticeDOI) link(li,doiURL(e.noticeDOI),e.noticeDOI===e.doi?'Same DOI as article':'Notice DOI')
            if(e.noticePMID) link(li,'https://pubmed.ncbi.nlm.nih.gov/'+e.noticePMID+'/','Notice PMID '+e.noticePMID)
            link(li,new URL('network.html#notice-'+e.eventId,location.href).href,'Trace RW '+e.eventId)
          }
        }
      }
    }
    for(const el of [feed,kind,tier,q]) el.oninput=()=>{limit=10;render()}
    more.onclick=()=>{limit+=10;render()}
    render()
    return all
  }
  const api = {rows,select,summarize,mount}
  if(typeof module!=='undefined') module.exports=api
  else window.FraudExposure=api
})()
