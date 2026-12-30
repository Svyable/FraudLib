'use strict'
const el=id=>document.getElementById(id)
let data,rows,active,serial=0
function render(){
 const field=el('order').value
 rows=data.pairs.filter(p=>p.fig.startsWith(el('paper').value)).sort((a,b)=>b[field]-a[field]||b.hp-a.hp||a.id.localeCompare(b.id))
 el('rank').replaceChildren()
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
 el('copy').href='#'+p.id
 el('source').href=data.sources[p.fig].url
 el('notice').textContent='Loading source regions…'
 for(const id of ['a','b','blend'])el(id).width=p.w
 const img=new Image()
 img.onerror=()=>{if(token===serial)el('notice').textContent='Source unavailable. See the coordinates and replay code.'}
 for(const id of ['a','b'])el('c'+id).textContent=p[id+'Label']+' · ('+p[id].join(', ')+')'
 img.onload=()=>{
  if(token!==serial)return
  if(img.naturalWidth!==data.sources[p.fig].width||img.naturalHeight!==data.sources[p.fig].height){el('notice').textContent='Source dimensions changed. Replay required.';return}
  for(const id of ['a','b']){
   const c=el(id)
   c.width=p.w;c.height=p.h
   c.getContext('2d').drawImage(img,...p[id],p.w,p.h,0,0,p.w,p.h)
  }
  el('notice').textContent=''
  blend()
 }
 img.src=data.sources[p.fig].url
}
el('paper').onchange=el('order').onchange=render
el('mix').oninput=()=>{el('diff').setAttribute('aria-pressed','false');blend()}
el('diff').onclick=()=>{el('diff').setAttribute('aria-pressed',String(el('diff').getAttribute('aria-pressed')!=='true'));blend()}
el('csv').onclick=()=>{
 const values=[['id','figure','grade','r','detail','x1','y1','x2','y2','width','height','source','sha256'],...rows.map(p=>[p.id,p.fig,p.grade,p.r,p.hp,...p.a,...p.b,p.w,p.h,data.sources[p.fig].url,data.sources[p.fig].sha256])]
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([values.map(row=>row.join(',')).join('\n')],{type:'text/csv'}))
 a.download='figure-review.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
window.onhashchange=()=>{if(data){el('paper').value='';render()}}
fetch('blood.json').then(r=>r.json()).then(d=>{data=d;table();render()}).catch(()=>{el('notice').textContent='Could not load the review ledger.'})
function table(){
 const names=['PD-L1','IDO','Galectin-9','CD200','HVEM','GAPDH']
 const t=el('matrix')
 const head=t.insertRow()
 for(const n of ['Row',...names]){const th=document.createElement('th');th.textContent=n;head.append(th)}
 names.forEach((name,i)=>{
  const row=t.insertRow()
  row.insertCell().textContent=name
  names.forEach((n,j)=>{
   const cell=row.insertCell()
   if(i===j){cell.textContent='—';return}
   const v=data.comparisons.find(x=>x[0]===Math.min(i,j)&&x[1]===Math.max(i,j))
   const r=v[2]
   cell.textContent=r.toFixed(3)
   cell.title=name+' × '+n+' · detail '+v[6].toFixed(4)+' · centered '+v[5].toFixed(4)
   cell.style.background='rgba(24,117,109,'+Math.max(0,r*.68)+')'
   if(i+j===5&&Math.min(i,j)===2)cell.style.outline='2px solid #81441e'
  })
 })
}
