// SPDX-License-Identifier: 0BSD
'use strict';
const test = require('node:test'), assert = require('node:assert/strict');
const { analyse, percentFits, percentText, tail, parseLink } = require('../docs/paper/engine.js');
const read = text => analyse([{ label: 'x', text }]).results;
const only = text => { const r = read(text); assert.equal(r.length, 1, `${text} → ${JSON.stringify(r)}`); return r[0]; };
const near = (a, b) => assert.ok(Math.abs(a - b) <= 1e-10 * Math.abs(b), `${a} ≠ ${b}`);

test('tail probabilities match SciPy 1.x reference values', () => {
  near(tail.t(2.2, 28), 0.03622548477883782); near(tail.F(4.5, 2, 57), 0.015326084783137387);
  near(tail.chi2(6.25, 2), 0.04393693362340742); near(tail.z(1.96), 0.04999579029644087);
  near(tail.r(0.35, 48), 0.01271544514295793); near(tail.t(12, 200), 2.422136005246625e-25);
  near(tail.F(80, 1, 300), 3.951638042139462e-17);
});
test('percentage rounding is exact, with ties allowed either way', () => {
  for (const p of ['12', '13']) assert.ok(percentFits(1n, 8n, p));
  assert.ok(!percentFits(1n, 8n, '14'));
  for (let total = 1n; total <= 60n; total++) for (let count = 0n; count <= total; count++)
    for (const places of [0, 1, 2]) assert.ok(percentFits(count, total, percentText(count, total, places)));
});
test('count and percentage layouts', () => {
  for (const s of ['12/34 (35.3%)', '12 of 34 patients (35%)', '35.3% (12/34)', '(n = 5/10; 50%)', '1,200 of 2,400 (50%)', '12/34 (35·3%)']) assert.equal(only(s).status, 'match', s);
  assert.equal(only('12 of 34 patients (38%)').status, 'mismatch');
  assert.equal(only('40/34 (85%)').status, 'mismatch');
  assert.equal(only('2/3 (66.6%)').status, 'note');
  assert.match(only('12/34 (64.7%)').reasons[0], /complement/);
});
test('text that only looks like a fraction is left alone', () => {
  for (const s of ['3 of 5 sites (20% of people)', '12/34/2020 (35%)', '12/34² (35%)', 'grade 3/4 events in 35%', '1.5/3 (50%)', '12/34 (30%–40%)', '5/0 (50%)']) assert.deepEqual(read(s), [], s);
});
test('p-values', () => {
  for (const s of ['t(28) = 2.20, p = .036', 't(28)=2.20,p<.05', 'F(2, 57) = 4.50, p = 0.015', 'χ²(2, N = 90) = 6.25, p = .044', 'z = −1.96, p = .05', 'r(48) = .35, p = .013', 't(28) = 9.9, p = .000']) assert.equal(only(s).status, 'match', s);
  assert.equal(only('t(28) = 1.80, p = .041').status, 'note');
  assert.equal(only('χ2(1) = 13.16, p = .001').status, 'note');
  const bad = only('F(2, 232) = 1.12, p = .003');
  assert.equal(bad.status, 'mismatch'); assert.equal(bad.crosses, true);
  assert.equal(only('t(28) = 2.20, p = .01').crosses, false);
  assert.equal(only('t(28) = 3.50, p = .20').crosses, true);
  assert.deepEqual(read('t(28) = 2.20, p = 3 × 10 ^-4'), []);
});
test('a rounded statistic gets the benefit of its rounding', () => {
  assert.equal(only('t(28) = 2.0, p = .051').status, 'match');
  assert.equal(only('t(28) = 2.00, p = .051').status, 'mismatch');
});
test('intervals need a named ratio or difference', () => {
  assert.equal(only('HR 0.75 (95% CI 0.60–0.90)').status, 'match');
  assert.equal(only('hazard ratio, 0.75; 95% CI, 0.60-0.90').status, 'match');
  assert.equal(only('mean difference −0.5 (95% CI −0.8 to −0.1)').status, 'match');
  assert.equal(only('OR = 2.10 (95% CI 1.10 to 1.90)').status, 'mismatch');
  // Real layouts where the number before the interval belongs to something else.
  for (const s of ['β = 0.082, SE = 0.017, 95% CI (0.050, 0.115)', 'd = 0.76, 95% CI (3.50, 12.54)', 'R² = 0.30, 95% CI (0.57, 1.63)']) assert.deepEqual(read(s), [], s);
  assert.deepEqual(read('74.3% (26/35; 95% CI 57.9–85.8%)').map(r => r.kind), ['percentage']);
});
test('a lost minus sign is not reported', () => assert.deepEqual(read('mean difference 0.5 (95% CI −0.8 to −0.1)'), []));
test('links and identifiers', () => {
  const is = (s, type, id) => assert.deepEqual(parseLink(s), { type, id });
  is('https://doi.org/10.1371/journal.pone.0114876', 'doi', '10.1371/journal.pone.0114876');
  is('https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0114876', 'doi', '10.1371/journal.pone.0114876');
  is('https://www.frontiersin.org/articles/10.3389/fpsyg.2020.00001/full', 'doi', '10.3389/fpsyg.2020.00001');
  is('https://pmc.ncbi.nlm.nih.gov/articles/PMC5101263/', 'pmcid', 'PMC5101263');
  is('https://pubmed.ncbi.nlm.nih.gov/25493918/', 'pmid', '25493918'); is('25493918', 'pmid', '25493918');
  is('https://arxiv.org/abs/1610.01010v7', 'url', 'https://arxiv.org/pdf/1610.01010v7');
  for (const s of ['', 'hello', 'javascript:alert(1)', 'http://example.org/a.pdf', 'file:///etc/passwd']) assert.equal(parseLink(s), null);
});
test('a stated correction explains a larger p-value, never a smaller one', () => {
  const big = 'F(3, 21) = 6.47, p = .017', small = 'F(1, 7) = 12.19, p < .001';
  assert.equal(only(big).status, 'mismatch');
  assert.equal(only(big + '. We used the Greenhouse-Geisser correction.').status, 'note');
  assert.equal(only(big + '. P-values are Bonferroni corrected.').status, 'note');
  assert.equal(only(small + '. We used Greenhouse–Geisser and Bonferroni corrections.').status, 'mismatch');
  // Sphericity corrections cannot change a test with one numerator degree of freedom.
  assert.equal(only('F(1, 21) = 9.00, p = .10. We used the Greenhouse-Geisser correction.').status, 'mismatch');
});
