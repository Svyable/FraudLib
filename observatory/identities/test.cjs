// SPDX-License-Identifier: 0BSD
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {identifier,project,endpoint} = require('../../docs/identities.js');
const id = '0000-0001-6566-5060';
const key = '03vek6s52';
const entry = {
  visibility:'PUBLIC','put-code':42,'start-date':{year:{value:'2008'}},
  'end-date':{year:{value:'2015'},month:{value:'02'}},
  organization:{'disambiguated-organization':{'disambiguation-source':'ROR',
    'disambiguated-organization-identifier':'https://ror.org/'+key}}
};
const ref = {'external-id-type':'doi','external-id-value':'https://doi.org/10.1234/ABC','external-id-relationship':'self'};
function registry(org=entry,doi=ref) {
  return {'orcid-identifier':{path:id,uri:'https://orcid.org/'+id,host:'orcid.org'},
    'activities-summary':{
      employments:{'affiliation-group':[{summaries:[{'employment-summary':org}]}]},
      works:{group:[{'work-summary':[{visibility:'PUBLIC','external-ids':{'external-id':[doi]}}]}]}
    }};
}
const check = data=>project(id,data,[{doi:'10.1234/abc'}],new Set([key]));
test('Exact registry identity and dates with source precision',()=>{
  assert.equal(identifier('https://orcid.org/'+id),id);
  assert.equal(identifier('0000-0001-6566-5061'),'');
  const x = check(registry());
  assert(x.verified && x.articles[0].listed);
  assert.deepEqual(x.affiliations,[{type:'employment',ror:key,start:'2008',end:'2015-02',
    source:'https://pub.orcid.org/v3.0/'+id+'/employment/42'}]);
});
test('A checksum or redirected identity is insufficient',()=>{
  assert.equal(check(null).state,'unavailable');
  const r = registry();
  r['orcid-identifier'].path='0000-0002-1431-7581';
  const x = check(r);
  assert(!x.verified && !x.affiliations.length && x.articles[0].listed===null);
  assert.equal(check({...registry(),history:{'deactivation-date':{value:1}}}).verified,false);
});
test('Rejects private claims, free text, unregistered ROR, reversed dates and other DOI roles',()=>{
  for (const e of [{...entry,visibility:'LIMITED'},{...entry,organization:{name:key}},
    {...entry,'end-date':{year:{value:'2000'}}}]) assert.deepEqual(check(registry(e)).affiliations,[]);
  assert.equal(project(id,registry(),[],new Set()).affiliations.length,0);
  assert.equal(check(registry(entry,{...ref,'external-id-relationship':'part-of'})).articles[0].listed,false);
});
test('Public release contains only bounded, source-linked fields',()=>{
  const release = require('../../docs/identities.json');
  assert.equal(new Set(release.people.map(x=>x.orcid)).size,55);
  assert.equal(release.people.flatMap(p=>p.articles).length,57);
  for (const p of release.people) {
    assert.deepEqual(Object.keys(p).sort(),['affiliations','articles','orcid','sha256','state','url','verified']);
    assert.equal(p.url,endpoint(p.orcid));
    assert.equal(p.verified,p.state==='verified');
    if (p.verified) assert.match(p.sha256,/^[a-f0-9]{64}$/);
    else assert(!p.affiliations.length && p.articles.every(a=>a.listed===null));
    for (const a of p.affiliations) {
      assert(release.labels[a.ror] && a.source.startsWith('https://pub.orcid.org/v3.0/'+p.orcid+'/'));
    }
  }
});

test('live public visibility and relationship spelling',()=>{
  const r=registry({...entry,visibility:'public'})
  r['activities-summary'].works.group[0]['work-summary'][0].visibility='public'
  const x=check(r)
  assert.equal(x.affiliations.length,1)
  assert.equal(x.articles[0].listed,true)
})
