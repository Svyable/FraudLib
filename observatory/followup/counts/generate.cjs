// Independent Scenario C generator, equivalent Gaussian law, different RNG.
// No posterior draws. Cubic open uniform splines on the normalized time grid.
let state=1000
function uniform(){
  state=(Math.imul(1664525,state)+1013904223)>>>0
  return (state+.5)/4294967296
}
function normal(){return Math.sqrt(-2*Math.log(uniform()))*Math.cos(2*Math.PI*uniform())}
const vec=(n,f)=>Array.from({length:n},(_,i)=>f(i))
const knots=vec(34,i=>Math.min(27,Math.max(0,i-3)))
function spline(t){
  let b=vec(33,i=>+(knots[i]<=t && t<knots[i+1]))
  if(t===27) return vec(30,i=>+(i===29))
  for(let d=1;d<=3;d++){
    const term=(x,y)=>y?x/y:0
    b=vec(33-d,i=>b[i]*term(t-knots[i],knots[i+d]-knots[i])+
      b[i+1]*term(knots[i+d+1]-t,knots[i+d+1]-knots[i+1]))
  }
  return b
}
const grid=vec(60,i=>spline(27*i/59))
const sum=a=>a.reduce((u,v)=>u+v,0)
if(grid.some(row=>Math.abs(sum(row)-1)>1e-12)) throw Error('invalid partition')
function curve(v){
  const coeff=vec(30,()=>normal()*Math.sqrt(v))
  return grid.map(row=>sum(row.map((b,i)=>b*coeff[i])))
}
const means=[curve(.2),curve(.4)]
const groups=[40,80].map((n,i)=>{
  const a=curve(1), b=curve(1)
  const noise=sum(a.map((z,j)=>z*z+b[j]**2))/120
  const fixed=vec(n,()=>{
    const x=normal(),y=normal()
    return a.map((z,j)=>means[i][j]+x*z+y*b[j])
  })
  return {n,noise,fixed,loss:0}
})
for(let id=1;id<=100;id++){
  state=id
  for(const g of groups) for(const row of g.fixed) for(const x of row){
    const observed=x+Math.sqrt(g.noise)*normal()
    g.loss+=(observed-x)**2
  }
}
for(const {n,noise,loss} of groups){
  const empirical=loss/(100*n*60)
  if(!(Math.abs(empirical/noise-1)<0.02)) throw Error('noise diagnostic')
  console.log({n,noise,empirical,traceSNR:2*noise/empirical})
}
