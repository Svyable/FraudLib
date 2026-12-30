'use strict'
const el=id=>document.getElementById(id)
let data,rows,active,serial=0
function render(){
 const field=el('order').value
 rows=data.pairs.filter(p=>!el('paper').value||String(p.grade)===el('paper').value).sort((a,b)=>b[field]-a[field]||b.hp-a.hp||a.id.localeCompare(b.id))
 el('rank').replaceChildren()
 if(!rows.length){el('rank').textContent='No rows in this category.';document.querySelector('article').hidden=true;return}
 document.querySelector('article').hidden=false
 rows.forEach((p,i)=>{
  const b=document.createElement('button')
  b.textContent=(i+1)+'  '+p.title
  const s=document.createElement('span')
  s.textContent='Grade '+p.grade+' · r '+p.r.toFixed(3)+' · detail '+p.hp.toFixed(3)
  b.append(s)
  b.onclick=()=>{history.pushState(null,'','#'+p.id);choose(p)}
  b.dataset.key=p.id
  el('rank').append(b)
 })
 choose(rows.find(p=>p.id===location.hash.slice(1))||rows[0])
}
function blend(){
 const a=el('a'),b=el('b'),o=el('blend')
 o.width=a.width;o.height=a.height
 const c=o.getContext('2d')
 c.drawImage(a,0,0)
 if(el('diff').getAttribute('aria-pressed')==='true')c.globalCompositeOperation='difference'
 else c.globalAlpha=Number(el('mix').value)/100
 c.drawImage(b,0,0)
}
function choose(p){
 if(!p)return
 active=p
 document.querySelector('article').classList.toggle('wide',p.w>150)
 const token=++serial
 for(const b of el('rank').children)b.setAttribute('aria-pressed',String(b.dataset.key===p.id))
 el('category').textContent='Grade '+p.grade+' / '+['Explained','Open','Reproduced','Conflicting labels','Confirmed'][p.grade]
 el('title').textContent=p.title
 el('reason').textContent=p.reason
 el('next').textContent=p.next
 el('readout').textContent='Pearson r '+p.r.toFixed(4)+' · Detail r '+p.hp.toFixed(4)+' · '+p.w+' × '+p.h+' px'
 el('checks').textContent='Independent r '+p.stats[2].toFixed(4)+' · Left / right '+p.stats[3].toFixed(3)+' / '+p.stats[4].toFixed(3)+' · Best of '+p.stats[6]+' neighbors '+p.stats[5].toFixed(3)+' · Equal pixels '+(p.stats[7]*100).toFixed(1)+'%'
 el('copy').href='#'+p.id
 for(const id of ['a','b']){
  const src=data.sources[p[id+'Fig']]
  el('grants'+id).replaceChildren()
  for(const g of data.grants.filter(g=>String(g[0])===String(src.pmid))){
   const a=document.createElement('a')
   a.textContent=g[1]
   a.href='https://reporter.nih.gov/project-details/'+g[2]
   el('grants'+id).append(a,' ')
  }
  el('source'+id).href=src.url
  el('paper'+id).href='https://doi.org/'+src.doi
  el('paper'+id).textContent=src.doi
 }
 el('notice').textContent='Loading source regions…'
 for(const id of ['a','b','blend'])el(id).width=p.w
 let count=0
 for(const id of ['a','b']){
  const src=data.sources[p[id+'Fig']]
  el('c'+id).textContent=p[id+'Label']+' · ('+p[id].join(', ')+')'
  const img=new Image()
  img.onerror=()=>{if(token===serial)el('notice').textContent='Source unavailable. See coordinates and replay code.'}
  img.onload=()=>{
   if(token!==serial)return
   if(img.naturalWidth!==src.width||img.naturalHeight!==src.height){el('notice').textContent='Source dimensions changed. Replay required.';return}
   const c=el(id)
   c.width=p.w;c.height=p.h
   c.getContext('2d').drawImage(img,...p[id],p.w,p.h,0,0,p.w,p.h)
   const ctx=el('context'+id)
   ctx.width=p.w+144;ctx.height=p.h+112
   const g=ctx.getContext('2d')
   g.drawImage(img,72-p[id][0],56-p[id][1])
   g.strokeStyle='#d04621';g.lineWidth=1
   g.strokeRect(71.5,55.5,p.w+1,p.h+1)
   if(++count===2){el('notice').textContent='';blend()}
  }
  img.src=src.url
 }
}
el('paper').onchange=el('order').onchange=render
el('mix').oninput=()=>{el('diff').setAttribute('aria-pressed','false');blend()}
el('diff').onclick=()=>{el('diff').setAttribute('aria-pressed',String(el('diff').getAttribute('aria-pressed')!=='true'));blend()}
el('csv').onclick=()=>{
 const values=[['id','first','second','grade','r','detail','x1','y1','x2','y2','width','height','sourceA','sha256A','sourceB','sha256B'],...rows.map(p=>[p.id,p.aFig,p.bFig,p.grade,p.r,p.hp,...p.a,...p.b,p.w,p.h,data.sources[p.aFig].url,data.sources[p.aFig].sha256,data.sources[p.bFig].url,data.sources[p.bFig].sha256])]
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([values.map(row=>row.join(',')).join('\n')],{type:'text/csv'}))
 a.download='figure-review.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
window.onhashchange=()=>{if(data){el('paper').value='';render()}}
fetch('cross-strips.json').then(r=>r.json()).then(d=>{data=d;render()}).catch(()=>{el('notice').textContent='Could not load the review ledger.'})

;["https://pmc-oa-opendata.s3.amazonaws.com/PMC8024269.1/41598_2021_87283_Fig5_HTML.jpg","https://pmc-oa-opendata.s3.amazonaws.com/PMC5820273.1/41598_2018_21478_Fig2_HTML.jpg"].forEach((url,i)=>{
 const im=new Image()
 im.onload=()=>el('mouse'+i).getContext('2d').drawImage(im,...(i?[323,974,60,62]:[279,115,90,93]),0,0,90,93)
 im.src=url
})
