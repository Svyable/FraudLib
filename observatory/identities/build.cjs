// SPDX-License-Identifier: 0BSD
'use strict';
const {readFileSync,writeFileSync} = require('node:fs');
const {gunzipSync} = require('node:zlib');
const {createHash} = require('node:crypto');
const {execFile} = require('node:child_process');
const run = require('node:util').promisify(execFile);
const {identifier,endpoint,project} = require('../../docs/identities.js');
const assert = require('node:assert/strict');
const folder = __dirname + '/../../docs/';
const registry = JSON.parse(gunzipSync(readFileSync(folder+'organizations.gz')));
const names = new Map(registry.records.map(row=>[row[0],row[1]]));
const cases = JSON.parse(readFileSync(folder+'publisher-checks.json'));
const seed = new Map();
// Publication years from pub-date[@date-type='publication'] in the two pinned XML sources.
const years = {'10.7554/elife.64719':2021,'10.7554/elife.89736':2023};
for (const {doi,source,sha256,slots} of cases) {
  assert(years[doi] && source.startsWith('https://raw.githubusercontent.com/elifesciences/elife-article-xml/'));
  for (const [position,id,rors] of slots) {
    assert(identifier(id) && identifier(id) === id && rors.every(r=>names.has(r)));
    if (!seed.has(id)) seed.set(id,[]);
    seed.get(id).push({doi,source,sha256,year:years[doi],position,rors});
  }
}
assert.equal(seed.size,55);
const delay = ms=>new Promise(done=>setTimeout(done,ms));
async function lookup(id) {
  const articles = seed.get(id);
  try {
    const {stdout} = await run('curl',['-fsS','--proto','=https','--max-time','15',
      '--retry','1','--max-filesize','12582912','-H','Accept: application/vnd.orcid+json',
      '-A','FraudLib/1.0 (https://github.com/Svyable/FraudLib)',endpoint(id)],
      {encoding:'buffer',maxBuffer:12582912,timeout:34000});
    const row = project(id,JSON.parse(stdout),articles,names);
    row.sha256 = createHash('sha256').update(stdout).digest('hex');
    return row;
  } catch {
    return {...project(id,null,articles,names),sha256:null};
  }
}
async function build() {
  const people = [], ids = [...seed.keys()].sort();
  // Limit to at most four initial requests per second, never follow redirects.
  for (let index=0; index<ids.length; index+=4) {
    const [batch] = await Promise.all([Promise.all(ids.slice(index,index+4).map(lookup)),delay(1000)]);
    people.push(...batch);
  }
  const checked = new Date().toISOString().slice(0,10);
  const affiliations = people.flatMap(row=>row.affiliations);
  const keys = new Set([...affiliations.map(a=>a.ror),...people.flatMap(p=>p.articles.flatMap(a=>a.rors))]);
  const labels = Object.fromEntries([...keys].map(key=>[key,names.get(key)]));
  const result = {checked,version:registry.version,directoryHash:registry.sha256,people,labels};
  writeFileSync(folder+'identities.json',JSON.stringify(result));
  const matched = people.filter(row=>row.verified).length;
  console.log('Exact ORCID records',matched,'of',people.length,'public DOI confirmations',
    people.flatMap(row=>row.articles).filter(a=>a.listed).length,'direct ROR affiliations',affiliations.length);
  if (!matched) console.warn('::warning::No ORCID registry matches. Only publisher records available.');
}
build().catch(err=>{console.error(err); process.exitCode=1;});
