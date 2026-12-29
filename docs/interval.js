// SPDX-License-Identifier: 0BSD
// 95% Wilson interval for m flagged of n articles, per 10,000. Counting noise only.
(function (root) {
  function wilson(m, n) {
    const z = 1.959963984540054, p = m / n, zz = z * z
    const mid = (p + zz / (2 * n)) / (1 + zz / n)
    const half = z / (1 + zz / n) * Math.sqrt(p * (1 - p) / n + zz / (4 * n * n))
    return [1e4 * Math.max(0, mid - half), 1e4 * Math.min(1, mid + half)]
  }
  if (typeof module === 'object' && module.exports) module.exports = { wilson }
  else root.wilson = wilson
})(globalThis)
