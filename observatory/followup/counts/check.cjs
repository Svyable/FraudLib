// Each pair uses the source's own display scale. N = 100 throughout.
// Integer arithmetic with inclusive half ties. A witness is a marginal only.
const preprint = [["A (3,2,2) {40,40}",282,39,220,40,200,28],
["A (3,2,2) {80,80}",275,50,203,41,198,40],
["A (3,2,2) {40,80}",313,66,216,37,170,61],
["A (3,2,0) {40,40}",275,46,227,51,7,26],
["A (3,2,0) {80,80}",272,51,201,52,9,32],
["A (3,2,0) {40,80}",265,52,228,51,10,30],
["B (3,0,0) {40,40}",271,48,4,20,4,20],
["B (3,0,0) {80,80}",279,41,2,14,2,14],
["B (3,0,0) {40,80}",281,39,3,17,3,17],
["C (0,2,2) {40,40}",7,26,182,39,183,38],
["C (0,2,2) {80,80}",54,72,158,57,160,57],
["C (0,2,2) {40,80}",73,64,185,30,114,65]]
const surveys = [
  ['PMC5944940 T1',100,452,87,442,93,391,128,431,96,430,86,418,103,419,103,418,95],
  ['PMC13853198 T6',10,44,6,32,8,45,5,33,7,43,6,31,8,46,5,34,7]
]
function histogram(n,s,q,k,hi) {
  if(!n) return s || q ? null : []
  if(k>hi || s<n*k || s>n*hi || q*n<s*s || q>(k+hi)*s-k*hi*n || (q-s)%2) return null
  for(let c=n;c>=0;c--){
    const tail=histogram(n-c,s-c*k,q-c*k*k,k+1,hi)
    if(tail) return [c,...tail]
  }
  return null
}
function check(m,r,b,d,lo,hi){
  for(let s=0;s<=100*hi;s++){
    if(Math.abs(2*b*s-200*m)>100) continue
    for(let q=Math.ceil(s*s/100);q<=hi*s;q++){
      const a=4*b*b*(100*q-s*s)
      if(a<100*d*Math.max(0,2*r-1)**2 || a>100*d*(2*r+1)**2) continue
      const k=Math.floor(s/100)
      if((q-s)%2 || q<(2*k+1)*s-100*k*(k+1)) continue
      const w=histogram(100,s,q,lo,hi)
      if(w) {
        const sum=p=>w.reduce((t,c,i)=>t+c*(lo+i)**p,0)
        if(sum(0)!==100 || sum(1)!==s || sum(2)!==q) throw Error('bad witness')
        return w
      }
      if(lo===0) return 'unresolved outside witness search'
    }
  }
  return null
}
for(const [name,b,...pairs] of [...preprint.map(([name,...v])=>[name,100,...v]),...surveys]){
  const lo=name.startsWith('PMC')?1:0
  for(let i=0;i<pairs.length;i+=2){
    const [m,r]=pairs.slice(i,i+2)
    if(!lo && m>500) throw Error('extend sum search')
    const w=[99,100].map(d=>check(m,r,b,d,lo,5))
    console.log(JSON.stringify({name,item:i/2+1,m,r,b,lo,w}))
    if(lo && !Array.isArray(w[0])) throw Error('survey control')
    if(!lo && name===preprint[11][0] && i<4 && (w[0]!==null || w[1]!==null)) throw Error('exclusion')
    if(!lo && (Array.isArray(w[0]) !== !(name===preprint[11][0] && i<4))) throw Error(name)
  }
}

// One missing replicate can change the parity conclusion.
const counts = [...Array(37).fill(0),...Array(52).fill(1),...Array(10).fill(2)]
const sum = counts.reduce((a,x)=>a+x,0)
const squares = counts.reduce((a,x)=>a+x*x,0)
const varianceNumerator=99*squares-sum*sum
if(Math.abs(200*sum-146*99)>99 || 40000*varianceNumerator<127**2*99*98 ||
   40000*varianceNumerator>129**2*99*98) throw Error('99-count control')

const published=require('./publisher.json').rows
const expected=preprint.map(row=>row.slice(1).map(x=>(x/100).toFixed(2)))
if(JSON.stringify(expected)!==JSON.stringify(published)) throw Error('version difference')

require('./fitcheck.cjs')
