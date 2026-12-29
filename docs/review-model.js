// SPDX-License-Identifier: 0BSD
'use strict'
const Review = (() => {
  function strata(c, world, years, axis) {
    function rows(g) {
      const a = axis === 'year'
        ? years.map((id,i) => ({id, name:String(id), total:g.years[i][0], count:g.years[i][1]}))
        : g.fields
      if (new Set(a.map(x => x.id)).size !== a.length ||
          a.some(x => !Number.isSafeInteger(x.total) || !Number.isSafeInteger(x.count) ||
              x.count < 0 || x.total < x.count) || !(g.total > 0) ||
          ['count','total'].some(k => a.reduce((s,x) => s+x[k],0) !== g[k]))
        throw Error('Inconsistent strata')
      return a.filter(x => x.total)
    }
    const ref = new Map(rows(world).map(w => [w.id,w]))
    const data = rows(c).map(x => {
      const w = ref.get(x.id)
      if (!w || x.count > w.count || x.total-x.count > w.total-w.count)
        throw Error('Incompatible reference')
      const expected = x.total*w.count/w.total
      return {...x, refTotal:w.total, refCount:w.count, expected, residual:x.count-expected}
    })
    const baseline = c.total*world.count/world.total
    const expected = data.reduce((s,x) => s+x.expected,0)
    return {data, baseline, expected, mix:expected-baseline, residual:c.count-expected}
  }

  // Worst variance of an expanded binary total under simple random sampling.
  function variance(n,k) {
    if (k === n) return 0
    return Math.floor(n*n/4)*(n-k)/((n-1)*k)
  }
  function allocate(data,budget) {
    if (!Number.isSafeInteger(budget) || budget < 0) throw Error('Invalid budget')
    const plan = data.map(({count:n}) => ({n,k:n ? 1 : 0}))
    const minimum = plan.reduce((s,x) => s+x.k,0)
    if (budget < minimum) return {minimum,plan:null}
    let used = minimum
    while (used < budget) {
      let best, num=0n, den=1n
      for (const x of plan) {
        const {n,k} = x
        if (k >= n) continue
        const a = BigInt(n)*BigInt(Math.floor(n/2))*BigInt(Math.ceil(n/2))
        const b = BigInt(n-1)*BigInt(k)*BigInt(k+1)
        if (a*den > num*b) { best=x; num=a; den=b }
      }
      if (!best) break
      best.k++
      used++
    }
    const bound = plan.reduce((s,x) => s+variance(x.n,x.k),0)
    return {minimum,plan,used,bound}
  }
  return {strata,allocate,variance}
})()
if (typeof module !== 'undefined') module.exports = Review
