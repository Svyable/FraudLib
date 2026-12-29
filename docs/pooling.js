// SPDX-License-Identifier: 0BSD
'use strict'
function inventory({schools, works}, group = '') {
  const byWork = new Map(), seen = new Set()
  const ids = new Set(works.map(w => w[0]))
  if (ids.size !== works.length || [...ids].some(id => !/^W\d+$/.test(id)))
    throw Error('Invalid work identifiers')
  for (const s of schools) {
    if (group && group !== s.group) continue
    if (seen.has(s.id) || new Set(s.works).size !== s.count || s.works.length !== s.count)
      throw Error('Duplicate institution or unreconciled count')
    seen.add(s.id)
    for (const i of s.works) {
      if (!Number.isInteger(i) || !works[i]) throw Error('Invalid work index')
      const [id, doi] = works[i]
      if (!byWork.has(id)) byWork.set(id, {id, doi, institutions: []})
      byWork.get(id).institutions.push({id:s.id, group:s.group})
    }
  }
  return [...byWork.values()].map(w => ({
    ...w, extra:w.institutions.length - 1,
    groups:new Set(w.institutions.map(s => s.group)).size
  }))
}

function allocate(rows, {minutes, setup, border, slots}) {
  for (const v of [minutes, setup, border, slots])
    if (!Number.isInteger(v) || v < 0 || v > 10000) throw Error('Invalid assumptions')
  const links = rows.reduce((a,w) => a + w.extra + 1, 0)
  const shared = rows.filter(w => w.extra > 0).map(w => ({
    ...w, gain:w.extra * minutes - setup - (w.groups - 1) * border
  })).sort((a,b) => b.gain - a.gain || (a.id < b.id ? -1 : 1))
  const curve = [0]
  for (const w of shared) curve.push(curve.at(-1) + Math.max(0,w.gain))
  const selected = shared.filter(w => w.gain > 0).slice(0,slots)
  return {links, shared, selected, curve, saved:curve[selected.length],
    next:Math.max(0,shared[slots]?.gain ?? 0)}
}
if (typeof module !== 'undefined') module.exports = {inventory, allocate}
