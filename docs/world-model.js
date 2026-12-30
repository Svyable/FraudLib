// SPDX-License-Identifier: 0BSD
'use strict';
const WorldReview = (() => {
  const fold = s => String(s || '').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().trim();
  const doi = s => String(s || '').trim().toLowerCase().replace(/^(?:https?:\/\/(?:dx\.)?doi\.org\/|doi:\s*)/,'');
  const ror = s => String(s || '').trim().toLowerCase().replace(/^(?:https?:\/\/)?ror\.org\//,'');
  const orcid = value => {
    const id = String(value || '').trim().replace(/^https?:\/\/orcid\.org\//i, '').toUpperCase();
    if (!/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(id)) return '';
    const sum = [...id.replace(/-/g,'').slice(0,15)].reduce((n, x) => (n + Number(x)) * 2, 0);
    return id[18] === '0123456789X'[(12 - sum%11)%11] ? id : '';
  };
  function input(article, researcher) {
    const key = doi(article), id = orcid(researcher);
    if (!/^10\.\d{4,9}\/\S+$/.test(key) || key.length > 512) throw Error('Enter one complete article DOI.');
    if (!id) throw Error('Check the ORCID format and check digit. Use four groups of four characters.');
    return {key, id};
  }
  function crossref(work, article, researcher) {
    const {key, id} = input(article, researcher);
    if (doi(work?.DOI) !== key) throw Error('Different DOI returned. Check aliases and versions at the source.');
    const same = [];
    for (const [i,author] of (work.author || []).entries()) {
      if (orcid(author.ORCID) !== id) continue;
      const places = (author.affiliation || []).flatMap(a => a.id || [])
        .filter(x => String(x['id-type']).toLowerCase() === 'ror').map(x => ror(x.id))
        .filter(x => /^0[a-z0-9]{6}\d{2}$/.test(x));
      same.push({position:i+1, authenticated:author['authenticated-orcid'] === true,
        places:[...new Set(places)]});
    }
    if (same.length > 1) throw Error('This identifier appears in multiple author positions. Check the deposit manually.');
    return same[0];
  }
  function verifyOrg(item, key) {
    if (!/^0[a-z0-9]{6}\d{2}$/.test(key) || ror(item?.ror) !== key ||
        !/^https:\/\/openalex.org\/I\d+$/.test(item?.id)) throw Error('No exact ROR link in the returned institution record.');
    return item.id.split('/').pop();
  }
  function direct(works, key, inst) {
    const out = new Map();
    for (const w of works) {
      if (w.is_retracted !== true || !/^https:\/\/openalex.org\/W\d+$/.test(w.id)) continue;
      if (!w.authorships?.some(a => a.institutions?.some(i =>
        i.id === 'https://openalex.org/' + inst && ror(i.ror) === key))) continue;
      out.set(w.id, {work:w.id, doi:doi(w.doi), year:w.publication_year});
    }
    return [...out.values()];
  }
  function verifyInterval(step) {
    if (step.totals.length !== 8 || new Set(step.changes.map(r=>r[0])).size !== step.changes.length) return false;
    return step.totals.every(([b,a,k,g,l], j) => {
      if (b !== k+l || a !== k+g || k+g+l > step.population) return false;
      let up = 0, down = 0;
      for (const [,left,right] of step.changes) {
        if ((left ^ right) & (1<<j)) {
          if (right & (1<<j)) up++;
          else down++;
        }
      }
      return up === g && down === l;
    });
  }
  return {fold, doi, orcid, ror, input, crossref, verifyOrg, direct, verifyInterval};
})();
if (typeof module !== 'undefined') module.exports = WorldReview;
