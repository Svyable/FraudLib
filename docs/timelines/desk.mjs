// SPDX-License-Identifier: 0BSD
const el=id=>document.getElementById(id)
const format=n=>n.toLocaleString('en-US')
function put(parent,tag,text='',cls=''){
  const node=document.createElement(tag)
  node.textContent=text
  node.className=cls
  parent.append(node)
  return node
}
function link(parent,label,url){
  const node=put(parent,'a',label)
  node.href=url
  node.target='_blank'
  node.rel='noreferrer'
  parent.append('  ')
}
function download(name,object){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(object,null,2)],{type:'application/json'}))
  a.download=name+'.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function setup({histories,applications,snapshot,sources}){
  const direct=new Set(), dates=new Map()
  const index=new Map()
  for(const h of histories){
    index.set(h,h.events.flatMap(r=>[r.id,r.doi,r.pmid,r.noticeDOI,r.noticePMID,...r.countries,...r.works,...r.pointers.flatMap(p=>[p.core,p.application])]).join(' ').toLowerCase())
    for(const e of h.events)for(const p of e.pointers){
      direct.add(p.application)
      if(!dates.has(p.core))dates.set(p.core,[])
      dates.get(p.core).push(e.date)
    }
  }
  for(const core of [...dates.keys()].sort()){
    dates.get(core).sort()
    el('core').add(new Option(core,core))
  }
  let page=0,filtered=[]
  function display(){
    const list=el('list')
    list.replaceChildren()
    for(const h of filtered.slice(page*10,page*10+10)){
      const node=put(list,'details')
      const order=h.events.map(r=>r.type).join(h.reason?' · ':' → ')
      put(node,'summary',order+'  /  '+(h.reason||(h.days===null?h.events[0].date:h.days+' days'))+'  /  '+h.key)
      for(const e of h.events){
        const box=put(node,'div','','event')
        put(box,'b',e.date+' · '+e.type+' · RW '+e.id)
        put(box,'small',e.countries.join(', ')+' · '+e.fields.join(', '))
        if(e.uncertain)put(box,'small','Source flags an uncertain date','warn')
        if(e.doi)link(box,'Original DOI ↗','https://doi.org/'+encodeURI(e.doi))
        if(e.pmid)link(box,'PMID '+e.pmid,'https://pubmed.ncbi.nlm.nih.gov/'+e.pmid+'/')
        if(e.noticeDOI)link(box,'Notice DOI ↗','https://doi.org/'+encodeURI(e.noticeDOI))
        if(e.noticePMID)link(box,'Notice PMID '+e.noticePMID,'https://pubmed.ncbi.nlm.nih.gov/'+e.noticePMID+'/')
        for(const id of e.works)link(box,id,'https://openalex.org/'+id)
        for(const p of e.pointers)link(box,p.core+' · '+p.application,'https://reporter.nih.gov/project-details/'+p.application)
        if(e.hold)put(box,'small','Roles unverified. Do not infer an article history.','warn')
      }
    }
    el('prev').disabled=page===0
    el('next').disabled=(page+1)*10>=filtered.length
    el('page').textContent=filtered.length?'Page '+(page+1)+' of '+Math.ceil(filtered.length/10):'No records'
  }
  function refresh(){
    const view=el('view').value,min=Number(el('min').value),q=el('query').value.trim().toLowerCase()
    filtered=histories.filter(h=>{
      if((min&&!(h.days>=min))||(q&&!index.get(h).includes(q)))return false
      const a=h.events
      switch(view){
        case 'all':return true
        case 'held':return !!a[0].hold
        case 'multi':return a.length>1
        case 'restored':return a.some(e=>e.type==='Reinstatement')
        case 'funded':return a.some(e=>e.pointers.length)
        default:return a.length===2&&h.days!==null&&a[1].type==='Retraction'&&
          a[0].type===(view==='concern'?'Expression of concern':'Correction')
      }
    }).sort((a,b)=>(b.days??-1)-(a.days??-1)||b.events[0].id-a.events[0].id)
    const days=filtered.map(h=>h.days).filter(x=>x!==null)
    const n=days.length,year=days.filter(x=>x>=365).length
    const records=filtered.reduce((sum,h)=>sum+h.events.length,0)
    el('summary').textContent=format(filtered.length)+' groups · '+format(records)+' records'
    const div=el('duration')
    div.replaceChildren()
    if(n){
      const median=(days[Math.floor(n/2)]+days[Math.floor((n-1)/2)])/2
      put(div,'b',format(median)+' days median · '+format(n)+' measurable histories')
      const track=put(div,'div','','track')
      for(const count of [n-year,year])put(track,'span').style.width=(100*count/n)+'%'
      put(div,'p',format(n-year)+' under 365 days · '+format(year)+' at least 365 days')
    }else put(div,'p','No measurable intervals in this selection.')
    page=0
    display()
    el('save').onclick=()=>download('notice-selection',{snapshot,sources,view,min,q,histories:filtered})
  }
  function finance(){
    const core=el('core').value,scope=el('scope').value,period=el('period').value
    const selected=applications.filter(a=>{
      if(core&&a.core!==core)return false
      if(scope==='direct'&&!direct.has(a.id))return false
      const events=dates.get(a.core)
      const bin=!a.notice?'missing':a.notice<=events[0]?'before':a.notice>events.at(-1)?'after':'between'
      return !period||bin===period
    }).sort((a,b)=>a.fy-b.fy||a.id-b.id)
    const total=selected.reduce((s,a)=>s+a.usd,0)
    el('sum').textContent=selected.length+' applications · $'+format(total)+' in application records · no paper allocation'
    const body=el('awards')
    body.replaceChildren()
    for(const a of selected){
      const row=put(body,'tr')
      link(put(row,'td'),a.id,'https://reporter.nih.gov/project-details/'+a.id)
      for(const value of [a.core,a.fy,a.notice||'Unknown',format(a.usd),dates.get(a.core).join(' / ')])put(row,'td',value)
    }
    el('download').onclick=()=>download('award-selection',{snapshot,sources,core,scope,period,total,
      interpretation:'Project records only. No paper allocation or loss is established.',
      applications:selected.map(a=>({...a,linkedDates:dates.get(a.core),pointer:direct.has(a.id)}))})
  }
  el('prev').onclick=()=>{page--;display()}
  el('next').onclick=()=>{page++;display()}
  for(const id of ['view','min'])el(id).onchange=refresh
  el('query').oninput=refresh
  for(const id of ['core','scope','period'])el(id).onchange=finance
  refresh()
  finance()
  el('status').textContent='Search within a history type or choose All catalog entries for a complete lookup.'
  el('app').hidden=false
}
fetch('data.json').then(r=>r.json()).then(setup).catch(()=>{
  el('status').textContent='Register unavailable. Reload or use the source and replay instructions below.'
})
