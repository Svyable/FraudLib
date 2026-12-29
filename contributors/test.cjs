const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),z=require('node:zlib')
const {roles,tally}=require('../docs/contributors.js'),data=require('../docs/credits.json')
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
