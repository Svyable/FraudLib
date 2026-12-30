// SPDX-License-Identifier: 0BSD
'use strict'
;(()=>{
const $=id=>document.getElementById(id)
const add=(p,tag,t,cls)=>{
  const el=document.createElement(tag)
  el.textContent=t
  if(cls) el.className=cls
  p.append(el)
  return el
}
function link(p,url,t){
  if(!/^(https:\/\/[^\s]+|(?:feeds\/|monitor\.html#|world\.html#|#)[^\s]*)$/.test(url)) return
  const a=add(p,'a',t)
  a.href=url
  if(url.startsWith('https:')){a.target='_blank';a.rel='noopener noreferrer'}
  return a
}
const fmt=x=>x.toLocaleString('en-US')
const fold=s=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().trim()
const storage='FraudLib.monitor.v1'
const panels=['watch','identities','accountability','exposure']
const loaded=new Set()
const cache=new Map()
let topics,byKey,db,selected,version=0,limit=8,watched=new Map(),checking=false
const funds={ukri:'UKRI · United Kingdom',nih:'NIH · United States',cihr:'CIHR · Canada',eu:'Horizon Europe',nhmrc:'NHMRC · Australia',snsf:'SNSF · Switzerland',kaken:'KAKENHI · Japan'}
async function read(path){
  const r=await fetch(path,{cache:'no-store',credentials:'omit'})
  if(!r.ok) throw Error('Source unavailable')
  const bytes=new Uint8Array(await r.arrayBuffer())
  if(bytes[0]===31 && bytes[1]===139)
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
  return JSON.parse(new TextDecoder().decode(bytes))
}
function asset(path){
  if(!cache.has(path)) cache.set(path,read(path).catch(e=>{cache.delete(path);throw e}))
  return cache.get(path)
}
function readSaved(){
  try{
    const entries=JSON.parse(localStorage.getItem(storage)||'[]')
    watched=new Map(entries.filter(([key,date])=>byKey.has(key)&&Number.isFinite(Date.parse(date))))
  }catch{watched=new Map()}
}
function save(key,remove=false){
  readSaved()
  if(remove) watched.delete(key)
  else watched.set(key,db.checked)
  try{
    if(watched.size) localStorage.setItem(storage,JSON.stringify([...watched]))
    else localStorage.removeItem(storage)
    $('feedback').textContent=remove?'Subscription removed.':"Watching on this device. Changes after this release will appear here."
  }catch{
    readSaved()
    $('feedback').textContent='Browser storage is unavailable. Use an Atom feed instead.'
  }
  update()
}
function updates(){
  return db.events.filter(e=>watched.has(e.key)&&e.at>watched.get(e.key))
}
function coverage(){
  const box=$('coverage')
  box.replaceChildren()
  const count=updates().length
  for(const [n,t] of [[topics.length-7,'ROR records'],[db.topics.length,'Public topic feeds'],[watched.size,'Watching here'],[count,'Unread changes']]){
    const row=add(box,'div',t)
    add(row,'b',fmt(n))
  }
  document.title=(count?'('+count+') ':'')+'Institution monitor · FraudLib'
}
function list(){
  const box=$('options'), scope=$('scope').value, q=fold($('query').value).replace(/^https?:\/\/ror\.org\//,'')
  const changed=new Set([...db.history,...db.events].map(e=>e.key)), tracked=new Set(db.topics)
  const matches=topics.filter(x=>(scope==='all'||(scope==='grant'&&x.fund)||(scope==='saved'&&watched.has(x.key))||
    (scope==='tracked'&&tracked.has(x.key))||(scope==='changes'&&changed.has(x.key)))&&(!q||x.index.includes(q)))
  box.replaceChildren()
  $('hits').textContent=fmt(matches.length)+' matches'+(matches.length?'':' · Try another spelling or filter.')
  $('more').hidden=matches.length<=limit
  for(const x of matches.slice(0,limit)){
    const btn=add(box,'button',x.name)
    const watching=watched.has(x.key)
    const unread=watching?db.events.filter(e=>e.key===x.key&&e.at>watched.get(x.key)).length:0
    add(btn,'small',[x.key,x.place,watching?'Watching':'',unread?unread+' new':''].filter(Boolean).join(' · '))
    btn.setAttribute('aria-pressed',String(selected?.key===x.key))
    btn.onclick=()=>{
      location.hash='watch/'+x.key
      $('detail').focus()
    }
  }
}
function evidence(el,rows,kind){
  let offset=0
  function page(){
    for(const r of rows.slice(offset,offset+8)){
      const a=add(el,'article','')
      if(!selected) link(a,'#watch/'+r.key,byKey.get(r.key)?.name||r.key)
      add(a,'strong',r.id)
      if(r.at) add(a,'div',r.from.slice(0,10)+' → '+r.at.slice(0,10)+' · '+(r.type||'PubMed snapshot'),'sub')
      if(kind==='alert'){
        for(const [label,x] of [['Earlier',r.before],['Later',r.after]]) if(x){
          add(a,'p',label+' · '+x.label)
          link(a,x.url,'Record ↗')
          if(x.source) link(a,x.source,'Source ↗')
        }
      }else{
        add(a,'p',r.label)
        link(a,r.url,'Record ↗')
        if(r.source) link(a,r.source,'Source ↗')
      }
    }
    offset+=8
    if(offset<rows.length){
      const b=add(el,'button','Show more records')
      b.onclick=()=>{b.remove();page()}
    }
  }
  page()
}
function detail(){
  const p=$('detail')
  p.replaceChildren()
  if(!selected){
    add(p,'div','Your watchlist','eyebrow')
    const unread=updates().reverse()
    add(p,'h2',unread.length?fmt(unread.length)+' unread changes':'Choose a topic to follow')
    add(p,'p','Search by name or ROR, then confirm the campus. Watch an institution or follow a funder’s linked publication histories.')
    if(watched.size){
      const row=add(p,'div','','row')
      for(const key of watched.keys()) link(row,'#watch/'+key,byKey.get(key).name)
    }
    if(unread.length) evidence(p,unread,'alert')
    const recent=db.events.slice().reverse()
    add(p,'h3','Public changes · up to 90 days')
    if(!recent.length) add(p,'p','The baseline is in place. Future index differences will appear here.','highlight')
    else evidence(p,recent,'alert')
    add(p,'h3','Earlier PubMed comparisons')
    add(p,'p','These are changes to indexed roles between dated snapshots. A paper may have several listed affiliations.')
    evidence(p,db.history.slice().sort((a,b)=>b.at.localeCompare(a.at)),'history')
    return
  }
  const {key,name,place,fund}=selected, saved=watched.has(key)
  const rows=db.records.filter(r=>r.key===key)
  const changes=db.events.filter(e=>e.key===key).reverse()
  const history=db.history.filter(r=>r.key===key).sort((a,b)=>b.at.localeCompare(a.at))
  add(p,'div',key+' · '+place,'eyebrow')
  add(p,'h2',name)
  if(!fund){
    link(p,'world.html#org/'+key,'ROR profile')
    link(p,'#accountability/'+key,'Corrections and disclosures')
  }else link(p,'#exposure/'+key.slice(6),'Explore award records')
  const row=add(p,'div','','row')
  const b=add(row,'button',saved?'Unsubscribe':'Watch on this device','solid')
  b.id='subscribe'
  b.onclick=()=>save(key,saved)
  if(db.topics.includes(key)) link(row,'feeds/'+key+'.atom','Atom feed ↗')
  const n=changes.filter(e=>saved&&e.at>watched.get(key)).length
  if(n) add(row,'button','Mark '+n+' read').onclick=()=>save(key)
  add(p,'p',fmt(rows.length)+' current index entries · '+fmt(changes.length)+' changes'+(saved?' · '+n+' unread':''),'highlight')
  if(db.paused.includes(key)) add(p,'p','Incomplete source coverage. Some earlier entries are retained and alerts paused.')
  if(!rows.length) add(p,'p','No current entry in this sample. There may be records outside its coverage.')
  if(changes.length){
    add(p,'h3','Changes since baseline')
    evidence(p,changes,'alert')
  }
  if(history.length){
    add(p,'h3','Historical PubMed label changes')
    evidence(p,history,'history')
  }
  if(rows.length){
    add(p,'h3','Current evidence')
    add(p,'p',fund?'These grant–article links do not measure loss. Read the notice and verify the award acknowledgement.':'Article and notice labels count separately. Read both sources to confirm the document and the listed affiliation.')
    evidence(p,rows,'record')
  }
}

function update(){
  coverage()
  list()
  detail()
  const s=$('sources')
  s.replaceChildren()
  add(s,'h3','Source checks')
  for(const [feed,m] of Object.entries(db.meta)) add(s,'p',feed.toUpperCase()+' · '+m.checked+(m.retained?' · retained':''))
  add(s,'p','PubMed · '+db.rolesAt.date+' · OpenAlex sample · '+db.fixed+' · ROR v'+db.registry)
  for(const w of db.warnings) add(s,'p',w)
}
function banner(){
  $('status').textContent='Release '+db.checked.slice(0,16).replace('T',' ')+' UTC · Monitoring since '+db.since.slice(0,10)+
    (db.warnings.length?' · '+db.warnings.join(' '):'')
}
async function refresh(){
  if(!db||checking||document.hidden) return
  checking=true
  try{
    const v=await read('monitor-version.json')
    if(v.checked>db.checked){
      const fresh=await read('monitor.gz')
      if(fresh.checked!==v.checked||fresh.schema!==1||fresh.registry!==db.registry) throw Error('reload')
      db=fresh
      cache.set('monitor.gz',Promise.resolve(db))
      loaded.delete('exposure')
      readSaved()
      update()
      banner()
      if($('watch').hidden) $('status').textContent+=' · A new release is available. Reload to refresh the other panels.'
    }
  }catch{$('status').textContent='Refresh unavailable. Showing the earlier release from '+db.checked+'. Reload to retry.'}
  finally{checking=false}
}
function setup(registry){
  topics=Object.entries(funds).map(([id,name])=>({name,key:'grant-'+id,fund:true,index:fold(name+' '+id),place:'Funding source'}))
  for(const [key,name,locations,status,,aliases] of registry.records){
    topics.push({key,name,place:locations.map(x=>x[0]).join(' / ')+' · '+status,index:fold([name,key,...aliases,...locations.flat()].join(' '))})
  }
  byKey=new Map(topics.map(x=>[x.key,x]))
  readSaved()
  $('query').oninput=$('scope').onchange=()=>{limit=8;list()}
  $('more').onclick=()=>{limit+=12;list()}
  window.addEventListener('storage',()=>{readSaved();update()})
  document.addEventListener('visibilitychange',refresh)
  setInterval(refresh,900000)
}
async function route(){
  const token=++version
  const [requested,key]=location.hash.slice(1).split('/')
  const view=panels.includes(requested)?requested:'watch'
  for(const id of panels) $(id).hidden=id!==view
  for(const a of document.querySelectorAll('.modes a')){
    if(a.hash==='#'+view) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  $('status').textContent='Opening public records…'
  $('feedback').textContent=''
  const root=$(view)
  try{
    if(view==='watch'){
      const [data,registry]=await Promise.all([asset('monitor.gz'),asset('organizations.gz')])
      if(token!==version) return
      if(!topics){db=data;setup(registry)}
      selected=byKey.get(key)
      if(key&&!selected) $('feedback').textContent='Unknown topic. Choose a registry record or funding source.'
      update()
      banner()
      return
    }
    if(!loaded.has(view)){
      if(view==='identities') await FraudIdentities.mount(root)
      if(view==='accountability'){
        const [registry,catalog,dates]=await Promise.all(['organizations.gz','world-links.gz','accountability.json'].map(asset))
        FraudAccountability.render(root,{registry,catalog,dates})
      }
      if(view==='exposure') await FraudExposure.mount(root)
      loaded.add(view)
    }
    if(token!==version) return
    if(view==='accountability'&&key){
      const input=root.querySelector('input')
      input.value=key
      input.dispatchEvent(new Event('input'))
    }
    if(view==='exposure'&&key&&Object.hasOwn(funds,key)){
      const f=root.querySelector('.ex-feed')
      root.querySelector('.ex-search').value=''
      for(const x of root.querySelectorAll('select')) x.selectedIndex=0
      f.value=key
      f.dispatchEvent(new Event('input'))
    }
    $('status').textContent=''
  }catch(e){
    console.error(e)
    if(token===version) $('status').textContent='Unable to load this release. Reload in a current browser or check the source directly.'
  }
}
window.onhashchange=route
route()
})()
