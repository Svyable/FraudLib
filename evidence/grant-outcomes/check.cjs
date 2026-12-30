// Run with node evidence/grant-outcomes/check.cjs from repository root.
// Checks transcription consistency and arithmetic only.
const assert = require('node:assert/strict')
const data = require('../../docs/grant-outcomes.json')
const html = require('node:fs').readFileSync('docs/grant-outcomes.html','utf8')
const rows = data.papers
assert.equal(rows.length,14)
assert.equal(new Set(rows.map(p=>p.pmid)).size,14)
assert.equal(rows.filter(p=>p.notice).length,5)
assert.equal(rows.filter(p=>p.type==='Retraction').length,1)
assert.equal(rows.find(p=>p.pmid==='31427721').type,'Name only')
assert.equal(data.criminal.reduce((s,x)=>s+x.orderedRestitutionCents,0),29437902)
assert.equal(data.civil.principalCents*data.civil.relatorBasisPoints/10000,262500000)
const grants=[...data.group1,...data.group2]
assert.equal(grants.length,10)
assert.equal(new Set(grants.map(g=>g.split('-')[0])).size,9)
for(const p of rows){
 assert.ok(html.includes('pubmed.ncbi.nlm.nih.gov/'+p.pmid+'/'))
 if(p.notice)assert.ok(html.includes('pubmed.ncbi.nlm.nih.gov/'+p.notice+'/'))
 assert.ok(html.includes(p.scope))
}
for(const g of grants)assert.ok(html.includes(g))
