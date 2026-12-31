// SPDX-License-Identifier: 0BSD
// The classroom answers and intervals printed on the reference pages must match the published code.
const test = require('node:test')
const assert = require('node:assert/strict')
const { audit } = require('../docs/audit.js')
const { auditTables } = require('../docs/tables.js')
const { wilson } = require('../docs/interval.js')
const mean = (n, lo, hi, m) => audit({ n: String(n), lo: String(lo), hi: String(hi), mean: m })

test('guide answers 1 to 3 match the mean desk', () => {
  assert.equal(mean(3, 0, 5, '1.1').kind, 'inconsistent')
  const fits = mean(3, 0, 5, '1.3')
  assert.deepEqual([fits.kind, fits.low, fits.high], ['compatible', 4n, 4n])
  assert.equal(mean(20, 1, 5, '3.47').kind, 'inconsistent')
  assert.equal(mean(20, 1, 5, '3.45').low, 69n)
  assert.equal(mean(20, 1, 5, '3.50').low, 70n)
  const large = mean(150, 1, 5, '3.47')
  assert.deepEqual([large.low, large.high], [520n, 521n])
  for (let k = 100; k <= 500; k++) assert.equal(mean(100, 1, 5, (k / 100).toFixed(2)).kind, 'compatible')
})

test('guide answer 4 is an exact tie', () => {
  assert.equal(17 / 8, 2.125)
  assert.equal(mean(8, 0, 5, '2.13').low, 17n)
})

test('guide answer 5 matches the cross-table desk', () => {
  const t = auditTables({ N: '2', a: '1', b: '1', c: '1', p: '1', q: '0', r: '1' })
  assert.equal(t.kind, 'joint-inconsistent')
  assert.equal(t.discrepancy, 1n)
})

test('guide answer 6 and the class variation', () => {
  const share = wrong => 18 / (18 + 980 * wrong)
  assert.equal(980 * 0.05, 49)
  assert.equal(Math.round(100 * share(0.05)), 27)
  assert.equal(Math.round(100 * share(0.01)), 65)
})

test('Wilson interval', () => {
  const [lo, hi] = wilson(10, 100).map(x => x / 1e4)
  assert.ok(Math.abs(lo - 0.0552) < 1e-4 && Math.abs(hi - 0.1744) < 1e-4)
  assert.equal(wilson(0, 50)[0], 0)
})
