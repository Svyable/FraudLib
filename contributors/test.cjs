const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),z=require('node:zlib')
const {roles,tally,summarizeBenchmark,metricBounds,boundPercent,percent,interval}=require('../docs/contributors.js'),data=require('../docs/credits.json')
test('three-dimensional credit key and supersession',()=>{
 const row=data.items[0],d={items:[row,row,{...row,url:'https://example.org'},{...row,role:'correction'}],withdrawals:[]}
 a.equal(tally(d,row.role)[0].works.size,1)
 d.withdrawals.push({...row,reason:'test'})
 a.equal(tally(d,row.role).length,0)
 a.equal(tally(d,'correction').length,1)
})
test('every credit has a source and known role',()=>{
 for(const r of data.items){a.ok(Object.hasOwn(roles,r.role));a.ok(r.by&&r.what&&r.work&&r.why);a.equal(new URL(r.url).protocol,'https:')}
 a.equal(tally(data,'reported').find(x=>x.name==='Elisabeth Bik').works.size,7)
 for(const r of Object.keys(roles))a.ok(tally(data,r).length)
})
test('neutral index and coverage reconciliation',()=>{
 const d=JSON.parse(z.gunzipSync(fs.readFileSync('docs/coverage.gz')))
 const ids=new Set(),fig=new Set();let s=0,u=0,l=0
 for(const [k,title,topic,p,rows] of d.papers){
  ids.add(k);a.match(k,/^10\.1371\/journal\.[a-z]+\.\d+$/)
  for(const x of rows){a.match(x,/^g\d+[PSUL]$/);fig.add(k+x.slice(0,-1));s+=+x.endsWith('S');u+=+x.endsWith('U');l+=+x.endsWith('L')}
 }
 a.equal(ids.size,2904);a.equal(fig.size,18378);a.equal(d.count,fig.size);a.equal(d.scanned,s);a.equal(d.failed,u);a.equal(d.limited,l);a.equal(s+l+u,d.count)
})

test('actual BioFors categories reconcile without double counting All',()=>{
 const rows=summarizeBenchmark(data.benchmark),all=rows[0]
 a.equal(rows.length,5)
 a.equal(all.name,'All')
 a.deepEqual([all.TP,all.FP,all.FN,all.TN,all.missing],[80,159,328,138242,276608])
 a.equal(all.observed,138809)
 a.equal(all.total,415417)
 a.equal(rows.slice(1).reduce((n,r)=>n+r.total,0),all.total)
 a.deepEqual(all.coverage,{num:138809,den:415417})
 a.deepEqual(all.precision.observed,{num:80,den:239})
 a.deepEqual(all.recall.observed,{num:80,den:408})
 a.deepEqual(all.precision.lower,{num:80,den:276847})
 a.deepEqual(all.precision.upper,{num:276688,den:276847})
 a.deepEqual(all.recall.lower,{num:80,den:277016})
 a.deepEqual(all.recall.upper,{num:276688,den:277016})
 a.equal(boundPercent(all.precision.lower,false),'0.02%')
 a.equal(boundPercent(all.precision.upper,true),'99.95%')
})
test('benchmark safeguards reject mismatches and malformed counts',()=>{
 for(const bad of [null,{}, {All:data.benchmark.All}, {...data.benchmark,All:{...data.benchmark.All,missing:1}},
   {...data.benchmark,FACS:{...data.benchmark.FACS,TP:-1}}, {...data.benchmark,FACS:{...data.benchmark.FACS,TP:1.5}},
   {...data.benchmark,FACS:{...data.benchmark.FACS,TP:"7"}}, {...data.benchmark,FACS:{...data.benchmark.FACS,TP:Infinity}},
   {...data.benchmark,FACS:{...data.benchmark.FACS,TP:Number.MAX_SAFE_INTEGER}}])
  a.throws(()=>summarizeBenchmark(bad))
 a.throws(()=>metricBounds(-1,2,3))
 const zero={TP:0,FP:0,FN:0,TN:0,missing:0}
 const row=summarizeBenchmark({All:zero,category:zero})[0]
 a.equal(row.coverage,null)
 a.equal(row.precision.lower,null)
 a.match(interval(row.precision),/Unavailable/)
 const onlyMissing={...zero,missing:2}
 const missing=summarizeBenchmark({All:onlyMissing,category:onlyMissing})[0]
 a.equal(missing.precision.observed,null)
 a.equal(missing.recall.observed,null)
 a.deepEqual(missing.precision.lower,{num:0,den:2})
 a.deepEqual(missing.precision.upper,{num:2,den:2})
 a.equal(missing.precision.mayBeUndefined,true)
 a.match(interval(missing.precision),/some completions undefined/)
 a.equal(percent(null),'Unavailable')
 a.equal(boundPercent({num:1,den:3},false),'33.33%')
 a.equal(boundPercent({num:1,den:3},true),'33.34%')
})
test('sharp bounds attained in exhaustive missing-pair completions',()=>{
 const compare=(x,y)=>BigInt(x.num)*BigInt(y.den)-BigInt(y.num)*BigInt(x.den)
 let checked=0
 for(let tp=0;tp<=3;tp++)for(let fp=0;fp<=3;fp++)for(let fn=0;fn<=3;fn++)for(let tn=0;tn<=3;tn++)for(let m=0;m<=4;m++){
  const metrics=[metricBounds(tp,fp,m),metricBounds(tp,fn,m)]
  const seen=metrics.map(()=>({low:false,high:false,undef:false}))
  for(let addTP=0;addTP<=m;addTP++)for(let addFP=0;addFP<=m-addTP;addFP++)for(let addFN=0;addFN<=m-addTP-addFP;addFN++){
   const addTN=m-addTP-addFP-addFN
   a.equal(addTP+addFP+addFN+addTN,m)
   const num=tp+addTP
   const denominators=[num+fp+addFP,num+fn+addFN]
   for(let j=0;j<2;j++){
    const bound=metrics[j],state=seen[j],den=denominators[j]
    if(den===0){state.undef=true;continue}
    const exact={num,den}
    a.ok(bound.lower&&bound.upper)
    const lower=compare(exact,bound.lower),upper=compare(exact,bound.upper)
    a.ok(lower>=0n&&upper<=0n)
    state.low ||= lower===0n
    state.high ||= upper===0n
    checked++
   }
  }
  for(let j=0;j<2;j++){
   a.equal(seen[j].undef,metrics[j].mayBeUndefined)
   a.equal(seen[j].low,metrics[j].lower!==null)
   a.equal(seen[j].high,metrics[j].upper!==null)
  }
 }
 a.ok(checked>30000)
})
