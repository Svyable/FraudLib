// SPDX-License-Identifier: 0BSD
'use strict'
const fs = require('node:fs')
const {gzipSync,gunzipSync} = require('node:zlib')
const {createHash} = require('node:crypto')
const {execFileSync} = require('node:child_process')
const {join} = require('node:path')
const root = join(__dirname,'../../docs')
const base = 'https://svyable.github.io/FraudLib/'
const load = name => {
  const buf = fs.readFileSync(join(root,name))
  return JSON.parse(name.endsWith('.gz') ? gunzipSync(buf) : buf)
}
const hash = x => createHash('sha256').update(JSON.stringify(x)).digest('hex')
const subject = /^(?:0[a-z0-9]{6}\d{2}|grant-(?:nih|cihr|ukri|eu|nhmrc|snsf|kaken))$/
const canonical = x => String(x||'').trim().toLowerCase().replace(/^https?:\/\/(?:dx\.)?doi\.org\//,'')
const article = d => 'https://doi.org/'+d.split('/').map(encodeURIComponent).join('/')
const pub = id => 'https://pubmed.ncbi.nlm.nih.gov/'+id+'/'
const roles = ['retracted article','retraction notice','article with erratum','erratum notice','article with concern','concern notice','republished original','replacement']
function state(n) {
  return n===null ? 'absent' : roles.filter((_,i)=>n&(1<<i)).join(', ') || 'no selected labels'
}
function eligible(row,held) {
  const [id,d,p,n,q,t] = row
  return !held.has(String(id)) && /^10\.\d{4,9}\/[^\s|,]+$/.test(d) &&
    /^10\.\d{4,9}\/\S+$/.test(n) && d!==n && !(p && String(p)===String(q)) &&
    ['Correction','Reinstatement','Retraction','Expression of concern'].includes(t)
}
// Refuse ambiguous DOIs, conflicting available identifiers and indirect affiliations.
function exact(workList,doi,pmids,known) {
  const found = workList.filter(w=>canonical(w.doi)===doi)
  if(found.length!==1 || pmids.size>1) return
  const w=found[0], pmid=String(w.ids?.pmid||'').replace(/\/$/,'').split('/').pop()
  if(!/^https:\/\/openalex\.org\/W\d+$/.test(w.id) || (pmid && pmids.size && !pmids.has(pmid))) return
  const ids = new Set()
  for(const a of w.authorships||[]) for(const i of a.institutions||[]) {
    const k=String(i.ror||'').replace(/^https:\/\/ror\.org\//,'')
    if(known.has(k)) ids.add(k)
  }
  if(ids.size) return [doi,w.id.split('/').pop(),[...ids].sort(),[],pmid]
}
function restore(warnings) {
  if(process.env.GITHUB_REF!=='refs/heads/main' || process.env.GITHUB_EVENT_NAME==='pull_request') return
  try {
    const raw = execFileSync('curl',['--fail','--silent','--retry','2','--max-time','40','--max-filesize','48000000',base+'monitor.gz'],{maxBuffer:49000000})
    const x = JSON.parse(gunzipSync(raw,{maxOutputLength:280000000}))
    if(x.schema!==1 || !Array.isArray(x.events) || !Array.isArray(x.records) || !x.checked ||
       !x.records.every(r=>subject.test(r.key)) || !x.events.every(e=>subject.test(e.key))) throw Error('format')
    return x
  } catch {
    warnings.push('No previous public snapshot available. This release establishes a baseline and cannot report intervening changes.')
  }
}
// Resolve only newly indexed originals outside the fixed release. Retain receipts and retry missing works.
function extend(rows,seed,known,prev,warnings) {
  const feed=new Map(), receipts=[], links=[]
  for(const [,d,p] of rows) {
    if(seed.has(d)) continue
    if(!feed.has(d)) feed.set(d,new Set())
    if(p) feed.get(d).add(String(p))
  }
  for(const r of prev?.extra||[]) {
    const [d,work,ids,,pmid] = r, ps=feed.get(d)
    if(!ps||ps.size>1||!ids.every(x=>known.has(x))||!/^W\d+$/.test(work)|| (ps.size&&pmid&&!ps.has(pmid))) continue
    links.push(r)
    feed.delete(d)
  }
  const pending=[...feed.keys()].sort().reverse()
  if(process.env.GITHUB_REF==='refs/heads/main' && process.env.GITHUB_EVENT_NAME!=='pull_request'){
    const shift = pending.length ? (Math.floor(Date.now()/86400000)*300)%pending.length : 0
    const queue=pending.slice(shift).concat(pending.slice(0,shift)).slice(0,300)
    for(let i=0;i<queue.length;i+=30) {
      const keys=queue.slice(i,i+30)
      const url='https://api.openalex.org/works?'+new URLSearchParams({filter:'doi:'+keys.join('|'),include_pulled:'true',per_page:'100',select:'id,doi,ids,authorships'})
      try {
        const data=execFileSync('curl',['--fail','--silent','--max-time','15',url],{maxBuffer:40000000})
        const {results,meta}=JSON.parse(data)
        if(results.length!==meta.count) throw Error('incomplete')
        const receipt={url,sha256:createHash('sha256').update(data).digest('hex'),at:new Date().toISOString()}
        receipts.push(receipt)
        for(const d of keys){
          const r=exact(results,d,feed.get(d),known)
          if(r){links.push([...r,receipt]);feed.delete(d)}
        }
      } catch { warnings.push('An OpenAlex lookup failed. New article coverage is incomplete.');break }
    }
  }
  if(feed.size) warnings.push(feed.size+' rolling original DOIs await an unambiguous affiliation or further lookup.')
  return {extra:links,receipts}
}
function compare(prev,records,checked,paused=new Set()){
  const cutoff=Date.parse(checked)-90*86400000
  const changes=(prev?.events||[]).filter(e=>Date.parse(e.at)>=cutoff)
  if(!prev) return changes
  const key=r=>JSON.stringify([r.key,r.id])
  const left=new Map(prev.records.map(r=>[key(r),r]))
  const right=new Map(records.map(r=>[key(r),r]))
  if(right.size!==records.length||left.size!==prev.records.length) throw Error('duplicate monitoring key')
  for(const [id,r] of new Map([...left,...right])){
    if(paused.has(r.key)) continue
    const a=left.get(id), b=right.get(id)
    if(hash(a||null)===hash(b||null)) continue
    changes.push({key:r.key,id:r.id,at:checked,from:prev.checked,
      type:!a?'Added to index':!b?'No longer indexed':'Record updated',before:a||null,after:b||null})
  }
  return changes
}
const xml=x=>String(x).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
function atom(key,events,checked) {
  if(key!=='all'&&!subject.test(key)) throw Error('invalid topic')
  const url=base+'feeds/'+key+'.atom'
  const title=key==='all'?'All monitored changes':key
  return '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><id>'+url+'</id><link rel="self" href="'+url+'"/><title>FraudLib · '+title+'</title><author><name>FraudLib</name></author><updated>'+checked+'</updated>'+
    events.slice(-100).reverse().map(e=>{
      const r=e.after||e.before
      const target=base+'monitor.html#watch/'+e.key
      const summary=[e.before?.label,e.after?.label].filter(Boolean).join(' → ')+
        '. Index change only. Verify scope at the source. No finding of institutional responsibility. '+r.url+' '+(r.source||'')
      return '<entry><id>urn:sha256:'+hash(e)+'</id><updated>'+xml(e.at)+'</updated><title>'+xml(e.type+' · '+e.key+' · '+r.id)+'</title><link href="'+xml(target)+'"/>'+
        (/^https:\/\/[^\s]+$/.test(r.url)?'<link rel="related" href="'+xml(r.url)+'"/>':'')+
        '<summary>'+xml(summary)+'</summary></entry>'
    }).join('')+'</feed>'
}

function build() {
  const registry=load('organizations.gz'), catalog=load('world-links.gz'), db=load('network.gz')
  const indexed=load('indexed-roles.gz'), additions=load('article-changes.gz')
  const known=new Set(registry.records.map(r=>r[0]))
  const held=new Set(load('portfolio-references.json').excluded.map(String))
  const warnings=[], records=[], historical=[], paused=new Set(), meta={}
  const prev=restore(warnings), checked=new Date().toISOString()
  const rows=db.feeds.rw.rows.filter(r=>eligible(r,held))
  const seed=new Set(load('monitor-seed.gz'))
  const {extra,receipts}=extend(rows,seed,known,prev,warnings)
  for(const [key,f] of Object.entries(db.feeds)){
    meta[key]={checked:f.checked,revision:f.revision,retained:!!f.failure}
    if(f.failure) warnings.push(key.toUpperCase()+' refresh unavailable. Earlier data retained.')
  }
  if(catalog.failed||additions.failed) warnings.push('Some affiliation lookups failed. Coverage is incomplete.')
  const rolesAt=indexed.frames.at(-1)
  const stale=prev && rolesAt.date<prev.rolesAt.date
  if(stale) warnings.push('PubMed refresh is older than the prior snapshot. Previous labels retained.')
  const byDoi=new Map(), keys=new Set(), seen=new Set()
  for(const r of rows){
    if(!byDoi.has(r[1])) byDoi.set(r[1],[])
    byDoi.get(r[1]).push(r)
  }
  function add(key,id,label,url,source){
    if(!subject.test(key)||!/^https:\/\//.test(url)) throw Error('invalid monitor record '+key)
    const pair=JSON.stringify([key,id])
    if(seen.has(pair)) return
    seen.add(pair)
    keys.add(key)
    records.push({key,id,label,url,source})
  }
  for(const [d,work,ids,events,pmid] of [...catalog.rows,...extra]){
    const current=byDoi.get(d)||[]
    const identifiers=new Set([pmid,...events.map(e=>e[5]),...current.map(r=>r[2])].filter(Boolean).map(String))
    for(const key of ids){
      if(!known.has(key)) throw Error('unregistered ROR')
      if(identifiers.size<=1) for(const [rw,,,nd,,kind,date,,,reasons] of current){
        const when=reasons.some(x=>/date.*unknown/i.test(x))?'unknown date':date
        add(key,'RW '+rw+' · '+d,kind+' · '+when+' · '+nd,article(nd),'https://openalex.org/'+work)
      }
      for(const e of events) for(const id of e.slice(5).filter(Boolean)){
        const values=indexed.samples[id]
        if(!values||values.length!==indexed.frames.length) throw Error('missing PubMed frame')
        if(!stale) add(key,'PMID '+id,state(values.at(-1)),pub(id),'https://openalex.org/'+work)
        for(let i=1;i<values.length;i++) if(values[i]!==values[i-1]){
          historical.push({key,id:'PMID '+id,from:indexed.frames[i-1].date,at:indexed.frames[i].date,
            label:state(values[i-1])+' → '+state(values[i]),url:pub(id),source:'https://openalex.org/'+work})
        }
      }
    }
  }
  for(const [id,,work,ids,b,a] of additions.rows) for(const key of ids){
    keys.add(key)
    historical.push({key,id:'PMID '+id,from:indexed.frames[0].date,at:indexed.frames[1].date,
      label:state(b)+' → '+state(a),url:pub(id),source:'https://openalex.org/'+work})
  }
  const profiles=require('../../docs/accountability.js').monitor({registry,catalog,dates:load('accountability.json')})
  for(const x of profiles) for(const r of x.records) if(r.text) add(x.key,r.id,r.label,r.url,'https://ror.org/'+x.key)
  const refs=load('grant-references.gz')
  if(refs.revision!==catalog.revision) throw Error('mixed publication releases')
  const processed=refs.batches.reduce((n,b)=>n+b.ids.length,0)
  meta.pubmed={checked:refs.checked,retained:false,processed,eligible:refs.eligible}
  if(refs.failures) warnings.push('Some grant reference requests failed. Prior references retained where available.')
  if(processed<refs.eligible) warnings.push('Grant reference sample · '+processed+' of '+refs.eligible+' eligible articles screened.')
  const checkedIds=new Set(refs.batches.flatMap(b=>b.ids))
  for(const b of refs.batches) for(const r of b.rows) {
    for(const key of r.places) {
      if(!known.has(key)) throw Error('unknown grant article ROR')
      add(key,'Grant references · PMID '+r.pmid+' · RW '+r.rw,
        r.kind+' · '+(r.date||'unknown date')+' · Funding listed on the article · '+
        r.grants.map(([,agency,code])=>agency+' '+code).join(' / '),pub(r.pmid),pub(r.noticePMID))
    }
  }
  if(prev && processed<refs.eligible){
    for(const r of prev.records){
      const id=/^Grant references · PMID (\d+) · RW /.exec(r.id)
      if(id && !checkedIds.has(id[1]) && known.has(r.key)) add(r.key,r.id,r.label,r.url,r.source)
    }
  }
  const awards=require('../../docs/exposure.js').rows(db)
  for(const x of awards){
    if(held.has(String(x.eventId))||x.tier==='conflict') continue
    const key='grant-'+x.feed
    const url=x.noticeDOI?article(x.noticeDOI):x.noticePMID?pub(x.noticePMID):article(x.doi)
    add(key,String(x.grant)+' · '+x.doi+' · RW '+x.eventId,
      [x.recipient,x.type,x.date,x.tier].filter(Boolean).join(' · '),url,x.grantURL)
  }
  for(const f of ['nih','ukri','cihr','eu','snsf','kaken','nhmrc']) keys.add('grant-'+f)
  if(prev){
    for(const r of prev.records) {
      if(stale&&r.id.startsWith('PMID ')) add(r.key,r.id,r.label,r.url,r.source)
      if(catalog.failed && !r.key.startsWith('grant-') && !seen.has(JSON.stringify([r.key,r.id]))){
        paused.add(r.key)
        add(r.key,r.id,r.label,r.url,r.source)
      }
    }
  }
  const events=compare(prev,records,checked,paused)
  const history=[...new Map(historical.map(e=>[[e.key,e.id,e.at].join('/'),e])).values()]
  const output={schema:1,checked,rolesAt:stale?prev.rolesAt:rolesAt,meta,warnings,extra,receipts,
    since:prev?.since||checked,revision:process.env.GITHUB_SHA||'local',registry:registry.version,
    fixed:catalog.checked,events,history,records,paused:[...paused]}
  const dir=join(root,'feeds')
  fs.mkdirSync(dir,{recursive:true})
  const topics=new Map()
  for(const e of events){
    keys.add(e.key)
    if(!topics.has(e.key)) topics.set(e.key,[])
    topics.get(e.key).push(e)
  }
  output.topics=[...keys].sort()
  for(const key of keys) fs.writeFileSync(join(dir,key+'.atom'),atom(key,topics.get(key)||[],checked))
  fs.writeFileSync(join(dir,'all.atom'),atom('all',events,checked))
  fs.writeFileSync(join(root,'monitor.gz'),gzipSync(JSON.stringify(output)))
  fs.writeFileSync(join(root,'monitor-version.json'),JSON.stringify({checked}))
  fs.rmSync(join(root,'monitor-seed.gz'))
  console.log('Subscriptions',keys.size,'index rows',records.length,'historical deltas',history.length,
    'changes',events.length,'funding links',awards.length,'warnings',warnings)
}
if(require.main===module) build()
module.exports={compare,atom,exact,eligible,state}
