// SPDX-License-Identifier: 0BSD
// Run with node evidence/salivary/replay.cjs. No network or packages.
// Manual public transcriptions. This checks arithmetic, not specimen identity.
const check = (ok, label) => { if (!ok) throw Error(label) }

// 2015 PLOS study only. Original denominators PMID 26035306.
// Retraction PMC6013161. ORI PMC5959822 counts 98 subject labels separately.
const controls = 117, cases = 4
check(controls + cases === 121, 'editorial count')
const rateRatio = (controls * 352) / (cases * 598)
console.log('Affected fractions relative to published counts', controls/598, cases/352, rateRatio)
// NIH RePORTER quickSearch/U01DE019765, years 04 and 05 only.
// These are whole annual costs. Neither sample costs nor recoverable losses.
check(1275931 + 1216640 === 2492571, 'FY12 + FY13')

// Separate 2012 paper PMC3408797 Table 5, in printed order.
// Four consecutive blocks: A34356G, T43893C, haplotype 2, haplotype 3.
// Prior probabilities 1/4, 1/10, 1/100, 1/1000. Unit = 0.001.
// null represents <0.001. Assume fixed alpha and power within each row.
const rows = [[104,257,792,975],
  [28,80,490,907],
  [71,185,715,962],
  [14,42,325,829],
  [11,31,259,779],
  [7,19,177,684],
  [1,2,22,184],
  [null,null,9,85],
  [142,332,846,982],
  [47,129,619,943],
  [39,107,569,930],
  [5,14,135,612]]
const odds = [3,9,99,999]
const le = ([a,b],[c,d]) => a*d <= b*c
function compatible(row) {
  // Intersect intervals for alpha/power = FPRP / ((1-FPRP)*prior null odds).
  // Use closed rounding endpoints so exact ties cannot cause rejection.
  const bounds = row.map((v,i) => {
    const lo = v === null ? 0 : 2*v-1
    const hi = v === null ? 2 : 2*v+1
    return [[lo,(2000-lo)*odds[i]], [hi,(2000-hi)*odds[i]]]
  })
  return bounds.every(([lo]) => bounds.every(([,hi]) => le(lo,hi)))
}
// All products below 4 billion. Closed intervals include possible ties.
const flagged = rows.flatMap((r,i) => compatible(r) ? [] : [i+1])
check(String(flagged)==='6','unexpected result')
check(compatible([6,19,177,684]),'one-unit sensitivity')
// Independent forward test from the fourth cell upper endpoint at prior .001.
// FPRP at prior .25 is bounded by 3*1369 / (999*631 + 3*1369).
const num = 3*1369, den = 999*631 + num
check(num*2000 < 13*den,'first cell requires at least 0.0065')
console.log('Incompatible row numbers', flagged, 'first-cell upper bound', num/den)
// Ordinary intermediate rounding is sufficient. Witness alpha/power 0.002168.
const witness = odds.map(o => 2168*o/(1000000+2168*o))
check(String(witness.map(x=>Math.round(Math.round(10000*x)/10)))===String(rows[5]),'double rounding')
console.log('Intermediate rounding witness',witness)
