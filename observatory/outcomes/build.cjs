// SPDX-License-Identifier: 0BSD
// From the repository root run node observatory/outcomes/build.cjs [--check]
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {cases,papers}=require('../../docs/actions-data')
const {rows,groups,dependencies,awards,window:span,date}=require('../../docs/outcomes-data')
const open=papers.filter(p=>!p.notices.length)
const ids=a=>a.map(p=>p.pmid).sort()
assert.deepEqual(ids(rows),ids(open))
assert.equal(new Set(ids(rows)).size,8)
assert.equal(new Set(awards.map(a=>a.id)).size,awards.length)
assert.equal(new Set(dependencies.map(d=>d[1])).size,5)
assert.equal(new Set(dependencies.map(d=>d[0])).size,5)
assert.equal(rows.flatMap(r=>r.indexedExamples).length,14)
assert.equal(rows.flatMap(r=>r.cores).length,9)
assert.equal(new Set(rows.flatMap(r=>r.cores)).size,4)
for(const r of rows){
 const raw=r.indexedExamples.map(x=>x.replace(/[- ]/g,'').replace(/^1R/,'R').slice(0,11))
 assert.deepEqual([...new Set(raw)],r.cores)
}
for(const a of awards){
 assert.ok(Number.isSafeInteger(a.id)&&a.id>0&&Number.isSafeInteger(a.usd)&&a.usd>0)
 assert.ok(a.number.includes(a.core))
}
const pub=id=>'https://pubmed.ncbi.nlm.nih.gov/'+id+'/'
const link=(title,url)=>'['+title+']('+url+')'
function save(name,data){
 const path=__dirname+'/'+name
 if(process.argv.includes('--check')) assert.equal(fs.readFileSync(path,'utf8'),data)
 else fs.writeFileSync(path,data)
}
const list=items=>items.map(x=>'- '+x).join('\n')
for(const [core,g] of Object.entries(groups)){
 const subset=rows.filter(r=>r.core===core)
 const codes=new Set(subset.flatMap(r=>r.cores))
 const files=awards.filter(a=>codes.has(a.core))
 const ori=cases[open.find(p=>p.pmid===subset[0].pmid).sources[0]-1]
 const out=[
 '# '+g.name+' · public record review',
 date+' · Prepared for verification by the university integrity office and '+g.agency+'. No referral has been sent.',
 '## Evidence and scope',
 link('ORI case summary',ori.source)+' · '+link('Federal Register record',pub(subset[0].federal)),
 g.action,
 'The matched PubMed and Europe PMC records and Crossref update fields did not establish a journal disposition responding to this action. They may omit correspondence, online updates or later amendments. A request and a published response are different events. This worksheet makes no finding against an institution, coauthor or sponsor.',
 '## University records requested',
 g.university,
 '## Agency reconciliation',
 g.funder,
 g.support+(g.extraURL?' '+link('Funding statement',g.extraURL):''),
 span,
 list([...codes].map(c=>link(c,'https://reporter.nih.gov/quickSearch/'+c))),
 ...files.map(a=>link(a.number,'https://reporter.nih.gov/project-details/'+a.id)+' · notice '+a.notice+' · FY '+a.fy+' · $'+a.usd.toLocaleString('en-US')+' · '+a.org),
 '## Article checks'
 ]
 for(const r of subset){
  const p=open.find(t=>t.pmid===r.pmid)
  out.push('### '+r.topic,r.journal+' · '+r.year+' · '+link('PMID '+r.pmid,pub(r.pmid))+' · '+link(p.doi,r.publisher)+' · '+link('Crossref','https://api.crossref.org/works/'+p.doi),
  'PubMed grant strings include '+r.indexedExamples.map(x=>'`'+x+'`').join(', ')+'.',r.check)
  if(r.earlier)out.push(link('Earlier material','https://doi.org/'+r.earlier)+' predates the federal action. Confirm the scope against the primary text.')
  if(p.raw)out.push('The request lists `'+p.raw+'`. PubMed gives `'+p.doi+'`. Preserve both.')
  if(r.pmid===30928388)out.push('ORI identifies these studies as sources for the review. The retractions below concern those studies alone.',list(dependencies.map(([x,y,t])=>link('Study '+x,pub(x))+' → '+link('Retraction '+y,pub(y))+' ('+t+')')))
 }
 out.push('## Completion record','Record the DOI, relevant section, request and receipt dates, publisher response, version, direct supporting URL, contrary evidence, disposition and second reviewer for each item. Check for superseding or exonerating material. Preserve confidential records in the reviewing office. Publish only redacted, source-supported amendments.')
 save(core+'.md',out.join('\n\n')+'\n')
}
console.log('Checked eight papers, four NIH cores and '+awards.length+' application rows')
const snapshot=require('./source-checks.json')
assert.deepEqual(awards,snapshot.awards)
for(const p of open){
 const row=rows.find(x=>x.pmid===p.pmid)
 const a=snapshot.PubMed.find(x=>Number(x.pmid)===p.pmid)
 const e=snapshot.EuropePMC.find(x=>Number(x.id)===p.pmid)
 assert.equal(a.doi.toLowerCase(),p.doi.toLowerCase())
 assert.equal(e.doi.toLowerCase(),p.doi.toLowerCase())
 assert.ok(a.links.some(([type,id])=>type==='CommentIn' && Number(id)===row.federal))
 assert.ok(e.links.some(([type,id])=>type==='Comment in' && Number(id)===row.federal))
 assert.deepEqual([...a.grants].sort(),[...row.indexedExamples].sort())
}
for(const [x,n] of dependencies)assert.ok(snapshot.Dependencies.some(([id,target])=>Number(id)===n&&Number(target)===x))
const add=snapshot.updates['Crossref-19038361'][0]
assert.equal(add.DOI,rows.find(r=>r.pmid===19038361).earlier)
assert.ok(snapshot.notices.find(x=>x.DOI===add.DOI)['update-to'].some(x=>x.DOI==='10.1016/j.drudis.2008.10.008'))
for(const [core,sum] of Object.entries({R01GM072614:1163736,R01NS090998:1757715,R21NS095321:461751})){
 assert.equal(awards.filter(a=>a.core===core).reduce((n,a)=>n+a.usd,0),sum)
}
assert.ok(awards.filter(a=>a.core==='R21NS095321').every(a=>a.org==='UNIVERSITY OF WASHINGTON'))
assert.equal(awards.filter(a=>a.core==='P30CA023168'&&a.notice>'2015-06-01').length,2)
