// SPDX-License-Identifier: 0BSD
const test = require('node:test')
const assert = require('node:assert/strict')
const M = require('../docs/atlas.js')
const { readFileSync } = require('node:fs')

const raw = {
  days: ['1979-12-31', '1980-01-01', '1999-06-02', '2000-01-01', '2000-12-31', '2001-01-01'],
  places: [['World', '', [[0, 2, 1, 1, 3, 4], [], [2, 1], []], []], ['Aland', 'AL', [[4, 4], [], [], []], []]],
  rates: {}, snapshot: { revision: 'abc' },
}
const db = M.decode(raw), world = db.places.get('World')

test('year limits include their first and last day', () => {
  assert.equal(M.total(db, world, 0, 1980, 2000), 5)
  assert.equal(M.total(db, world, 0, 1979, 1979), 2)
  assert.equal(M.total(db, world, 0, 2001, 2001), 0)
  assert.equal(M.total(db, world, 4, 1700, 2100), 8)
})
test('running totals start from zero at the first chosen year', () => {
  assert.deepEqual(M.running(db, world, 0, 1980, 2001), [['1980-01-01', 1, 1], ['2000-12-31', 4, 5]])
  assert.deepEqual(M.running(db, world, 1, 1980, 2001), [])
})
test('bands and uncertain rates', () => {
  assert.deepEqual([1.99, 2, 7.9, 8, 16, 99].map(M.band), [0, 1, 2, 3, 4, 4])
  assert.equal(M.vague([0, 0, 2.5, 1.2, 5]), true)
  assert.equal(M.vague([0, 0, 2.5, 1.2, 3]), false)
})
test('axis steps are whole numbers that reach the top', () => {
  for (const n of [0, 1, 3, 7, 12, 99, 167, 1581, 69523]) {
    const t = M.ticks(n)
    assert.equal(t[0], 0)
    assert.ok(t.at(-1) >= n && t.length <= 7 && t.every(Number.isInteger), n + ' ' + t)
  }
})
test('downloads carry the source revision and quote risky text', () => {
  assert.equal(M.dailyCsv(db, 'Aland', 1980, 2001).split('\n')[1], 'Aland,Retraction,2000-12-31,4,4,abc')
  assert.equal(M.csv([['=1+1', 'a,b', 3]]), `"'=1+1","a,b",3\n`)
})
test('the record list matches the map', () => {
  const row = (id, kind, date, where) => [id, '', '', '', '', kind, date, where]
  const rows = [row(1, 'Retraction', '2000-01-01', ['France', 'Peru']), row(2, 'Correction', '2001-01-01', ['Unknown']), row(3, 'Retraction', '2002-01-01', ['Peru'])]
  assert.deepEqual(M.records(rows, 'Peru', 0, 1980, 2026).map(r => r[0]), [3, 1])
  assert.deepEqual(M.records(rows, 'Not recorded', 4, 1980, 2026).map(r => r[0]), [2])
  assert.deepEqual(M.records(rows, 'World', 4, 2000, 2001).map(r => r[0]), [2, 1])
})
test('every drawn outline sits inside the map', () => {
  const s = JSON.parse(readFileSync(__dirname + '/../docs/atlas-shapes.json'))
  for (const [k, [x, y]] of Object.entries(s.points)) assert.ok(x >= 0 && x <= s.width && y >= 0 && y <= s.height, k)
  for (const [name, [x, y, w, h]] of Object.entries(M.REGIONS)) assert.ok(x >= 0 && y >= 0 && x + w <= s.width && y + h <= s.height, name)
})
