// SPDX-License-Identifier: 0BSD
// node docs/oropharynx.js
// Manual transcription of Lu et al., Molecular Carcinogenesis 57 (2018)
// doi:10.1002/mc.22760 Tables 2-4, PMC5796850 and DukeSpace journal PDF.
// Pairs = [recurrences, people]. Only the indicated side of each split is used.
// Order: whole, rs10900598 GT/TT, rs1380576 CC, rs11801299 GG, combined high.
const all = [[181,1008],[147,704],[92,459],[146,656],[95,224]]
const hpv = [[45,324],[37,233],[18,149],[36,210],[35,99]]
const check = (x,msg) => { if(!x) throw Error(msg) }
const sub = (a,b) => a.map((x,i)=>x-b[i])
const strata = []
for(const rows of [hpv, all.map((pair,i)=>sub(pair,hpv[i]))]) {
  const events = rows.map(r=>r[0])
  strata.push(events,sub(rows.map(r=>r[1]),events))
}
// HPV16-positive recurrence, HPV16-positive nonrecurrence,
// remainder recurrence, remainder nonrecurrence. Remainder includes unknown status.
console.log('Strata',strata)
const sum = a=>a.reduce((x,y)=>x+y,0)
const bits = [0,1,2,3,4,5,6,7]
const axes = [1,2,4]
const bit = (mask,i)=>(mask>>i)&1
// Independent count-threshold test. Enumerate every possible overlap of
// the first two sets. The third set matters only at score k-1.
// Filling inside/outside that bin attains both extremes.
function distance([n,x,y,z,h],mask,k) {
  const [a,b,c] = [x,y,z].map((u,i)=>bit(mask,i)?n-u:u)
  let gap=n
  for(let j=Math.max(0,a+b-n);j<=Math.min(a,b);j++) {
    const levels=[n-a-b+j,a+b-2*j,j]
    const base=sum(levels.slice(k)), v=levels[k-1]
    const lo=base+Math.max(0,c-(n-v)), hi=base+Math.min(c,v)
    gap=Math.min(gap,Math.max(0,lo-h,h-hi))
  }
  return gap
}
const tests=bits.flatMap(mask=>[1,2,3].map(k=>({
  mask,k,gap:sum(strata.map(s=>distance(s,mask,k)))
})))
console.log('Threshold tests',tests)
check(tests[0].gap===480 && Math.min(...tests.map(t=>t.gap))===8,'thresholds')

// General test. A unate rule is monotone after possibly reversing any
// subset of inputs. Includes constants, unequal positive weights and ties
// resolved consistently with monotonicity. The rule must be common to all strata.
const dot = (u,v)=>sum(u.map((x,i)=>x*v[i]))
const vectors = [[[]]]
for(let i=0;i<4;i++) vectors.push(vectors[i].flatMap(v=>[-1,0,1].map(x=>[...v,x])))
const proofs=[]
let minimum=Infinity
for(let f=0;f<256;f++) {
  const unate=bits.some(m=>bits.every(i=>axes.every(j=>
    bit(f,i^m)<=bit(f,(i|j)^m))))
  if(!unate) continue
  const vertices=bits.map(i=>[bit(i,0),bit(i,1),bit(i,2),bit(f,i)])
  const best=strata.map(()=>0)
  let proof
  for(const coefficients of vectors[4]) {
    const cap=Math.max(...vertices.map(v=>dot(coefficients,v)))
    for(const [index,[n,...counts]] of strata.entries()) {
      const excess=dot(coefficients,counts)-cap*n
      best[index]=Math.max(best[index],excess)
      if(excess>0 && !proof) proof={f,index,coefficients,cap,excess}
    }

  }
  // Each possible patient contributes at most cap, so no joint table
  // of n people can exceed n*cap. This also excludes fractional mixtures.
  if(!proof) throw Error('No certificate for '+f)
  minimum=Math.min(minimum,sum(best))
  proofs.push(proof)
}
console.log('Excluded unate rules',proofs.length)
if(typeof process!=='undefined' && process.argv.includes('--proofs'))
  console.log(JSON.stringify(proofs))

check(proofs.length===104 && minimum===8,'unate bound')
// For any fixed margins, each unit change in a high count repairs at most
// one unit of that stratum's excess. A threshold witness attains eight.
check(tests.some(t=>t.gap===minimum),'attainment')

// Source cross-checks. In order, both sides of each marker, then both
// sides of the combined classification for all and HPV16-positive people.
// The PDF text layer differs at one unused complement. Do not infer what
// is visible in the printed cell or silently correct its content.
const parse=s=>s.split(' ').map(p=>p.split('/').map(Number))
const nih=parse('34/304 147/704 92/459 89/549 146/656 35/352 8/91 37/233 18/149 27/175 36/210 9/114 95/224 86/784 35/99 10/225')
const duke=parse('34/304 147/704 92/459 89/549 146/656 35/352 8/91 37/233 18/149 7/175 36/210 9/114 95/224 86/784 35/99 10/225')
for(const rows of [nih,duke]) {
  for(const [i,j] of [[1,1],[2,2],[4,3],[12,4]]) {
    check(String(rows[i])===String(all[j]),'all margins')
    check(String(rows[i<6?i+6:i+2])===String(hpv[j]),'subgroup margins')
  }
  check(rows[12][0]+rows[13][0]===181 && rows[14][0]+rows[15][0]===45,'events')
}
// Separate author manuscript PMC5749237 Tables 2 and 3. No assumption
// about shared participants between papers. Check raw counts, never KM rates.
const lig=parse('90/508 91/500 130/592 51/416 123/709 58/299 152/860 29/148 45/281 3/727 88/516 93/492 95/573 86/435 111/619 70/389 139/642 42/366 29/183 16/141 33/161 12/163 27/223 18/101 29/264 16/60 12/76 33/248 22/168 23/156 27/233 18/91 33/254 12/70 40/202 5/122')
const flags=[]
for(let i=0;i<18;i+=2) {
  const [a,b,c,d]=[lig[i],lig[i+1],lig[i+18],lig[i+19]]
  check(a[1]+b[1]===1008 && c[1]+d[1]===324,'denominators')
  check(c[0]+d[0]===45,'subgroup events')
  if(a[0]+b[0]!==181 || a[0]<c[0] || b[0]<d[0]) flags.push(i/2+1)
}
check(String(flags)==='5' && 181-lig[8][0]===136,'LIG3')
check(77000+77000===154000,'NIH R03CA135679')
if(typeof document!=='undefined'){
  const el=id=>document.getElementById(id)
  function update(){
    const mask=sum(axes.map(x=>el('flip'+x).checked?x:0))
    const k=Number(el('cut').value)
    el('gap').textContent=tests.find(t=>t.mask===mask&&t.k===k).gap
    strata.forEach((s,i)=>el('s'+i).textContent=distance(s,mask,k))
  }
  document.querySelector('form').addEventListener('change',update)
  update()
  el('status').textContent=proofs.length+' rules excluded · '+minimum+' minimum total gap'
  el('cert').onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify({strata,proofs,tests},null,2)],{type:'application/json'}))
    a.download='oropharynx-certificates.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
}

// Li et al. doi:10.1002/mc.22595 PMC6036627 Tables 2-4.
// Each marker uses one of the two reported genotype bins as risk.
// Ignore rs3218121 entirely. Low-risk patients still carry at most one
// risk genotype across the remaining four. Each high contributes at most four.
function capacity(raw, combined, expected) {
  const pairs=parse(raw)
  const [high,low]=parse(combined).map(([e,n])=>n-e)
  const counts=pairs.map(([e,n])=>n-e)
  let required=0
  for(let i=0;i<8;i+=2){
    check(counts[i]+counts[i+1]===high+low,'non-event margins')
    required+=Math.min(counts[i],counts[i+1])
  }
  const lower=Math.ceil((required-high-low)/3)
  check(lower===expected && required>4*high+low,'E2F2 capacity')
  // Independent verification over every orientation of the four bins.
  for(let m=0;m<16;m++){
    const incidences=sum([0,1,2,3].map(i=>counts[2*i+bit(m,i)]))
    check(incidences>4*high+low,'orientation')
  }
  console.log('E2F2 without recurrence',{required,lower,high,low})
}
capacity('88/474 93/534 138/603 43/405 128/461 53/547 63/415 118/593','73/247 108/761',202)
capacity('24/157 21/167 41/196 4/128 39/146 6/178 17/135 28/189','26/82 19/242',68)
