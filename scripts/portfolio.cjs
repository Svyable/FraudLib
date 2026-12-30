// SPDX-License-Identifier: 0BSD
// Build before any network refresh. The quick profiles refer to the fixed catalog.
const {readFileSync, writeFileSync} = require('node:fs');
const {gunzipSync} = require('node:zlib');
const refs = require('../observatory/economics/references.json');
const fixed = JSON.parse(gunzipSync(readFileSync('docs/observatory-data.gz')));
const seed = JSON.parse(gunzipSync(readFileSync('docs/network.gz')));
if (seed.edition !== 'public') throw Error('Expected public seed');
const byID = new Map(seed.feeds.rw.rows.map(row => [row[0], row]));
const caution = {};
for (const index of new Set(fixed.schools.flatMap(s => s.works))) {
  const [,doi,,,events] = fixed.works[index];
  for (const [id, type, date, notice, pmid] of events) {
    const row = byID.get(id);
    if (!doi || !row || row[1] !== doi || row[3] !== notice || row[4] !== pmid ||
        row[5] !== type || row[6] !== date) throw Error('Review fixed catalog entry ' + id);
    const unknown = row[9].some(s => /date.*unknown/i.test(s));
    const shared = !!((notice && notice === doi) || (pmid && pmid === row[2]));
    if (unknown || shared) caution[id] = {unknown, shared};
  }
}
const {articles, federal, excluded} = refs;
const {papers, cases} = require('../docs/actions-data.js');
const review = require('../docs/outcomes-data.js');
const ori = {};
for (const p of papers) {
  if (articles[p.pmid]?.[0] !== p.doi.toLowerCase()) throw Error('Reconcile ORI publication ' + p.pmid);
  const follow = review.rows.find(r => r.pmid === p.pmid);
  ori[p.pmid] = {context: p.context, spelling: p.raw,
    sources: p.sources.map(id => cases[id - 1].source), officeKey: follow?.core};
}
writeFileSync('docs/portfolio-references.json', JSON.stringify({articles, federal, excluded, caution, ori}));
