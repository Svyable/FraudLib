// SPDX-License-Identifier: 0BSD
'use strict'
const el=id=>document.getElementById(id)
el('split').oninput=()=>{
  const v=el('split').valueAsNumber
  el('upper').style.clipPath='inset(0 '+(100-v)+'% 0 0)'
  el('divider').style.left=v+'%'
}
const heights=chart=>chart.map(x=>x[2]).join(' / ')
fetch('measurement.json').then(r=>r.json()).then(({rows})=>{
  for (const [i,r] of rows.entries()){
    el('gene').add(new Option(r.gene,i))
    const tr=document.querySelector('tbody').insertRow()
    for(const v of [r.gene,heights(r.fig5),heights(r.fig6),r.maxDelta])tr.insertCell().textContent=v
  }
  el('gene').onchange=()=>{
    const r=rows[+el('gene').value]
    const gap=Math.max(...r.fig5.map((v,j)=>Math.abs(v[2]-r.fig6[j][2])))
    el('detail').innerHTML='<div class="pair"><div>Figure 5<br><b>'+heights(r.fig5)+'</b></div><div>Figure 6<br><b>'+heights(r.fig6)+'</b></div></div><div class="metric">'+gap+' px</div>Largest bar height difference'
    Object.assign(el('focus').style,{left:100*r.x/1378+'%',top:100*r.y/950+'%',width:100*233/1378+'%',height:100*136/950+'%'})
  }
  el('gene').onchange()
}).catch(()=>{el('error').textContent='Measurement file unavailable. Use the linked source and replay.'})
