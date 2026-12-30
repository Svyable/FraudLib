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
writeFileSync('docs/portfolio-references.json', JSON.stringify({articles, federal, excluded, caution}));
