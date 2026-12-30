// SPDX-License-Identifier: 0BSD
// Exact arithmetic shared by the static page and the independent test harness.
(function (root) {
  "use strict";
  const min = (a, b) => a < b ? a : b;
  const need = (ok, message) => { if (!ok) throw new RangeError(message); };
  function nat(raw, name, positive = false) {
    const s = String(raw).trim();
    need(/^[0-9]{1,32}$/.test(s), name + " needs a whole number of up to 32 digits.");
    const n = BigInt(s);
    need(!positive || n > 0n, name + " must be positive.");
    return n;
  }
  function fraction(num, den) {
    if (den === 0n) return "undefined";
    const q = (num * 1000000n + den / 2n) / den;
    if (num > 0n && !q) return "<0.0001%";
    if (num < den && q === 1000000n) return ">99.9999%";
    return (q / 10000n) + "." + String(q % 10000n).padStart(4, "0") + "%";
  }

  // Consecutive checks with identical caps can be expressed as cap*count.
  function simultaneous({population, threshold, caps}) {
    const n = nat(population, "Null population", true);
    const k = nat(threshold, "Minimum positives", true);
    const parts = String(caps).trim().split(/[\s,]+/);
    need(parts.length <= 4096, "Use up to 4,096 cap groups.");
    const bins = parts.map(part => {
      const pair = part.split("*");
      need(pair.length <= 2, "Write each group as a cap or cap*count.");
      const cap = nat(pair[0], "Column cap");
      const count = nat(pair[1] ?? "1", "Group size", true);
      need(cap <= n, "A column cap cannot exceed the null population.");
      return { cap, count };
    });
    const checks = bins.reduce((s, g) => s + g.count, 0n);
    need(k <= checks, "Minimum positives exceeds the number of checks.");
    const capacity = r => bins.reduce((s,g) => s + g.count * min(g.cap, r), 0n);
    let r = 0n, hi = n + 1n;
    while (r + 1n < hi) {
      const m = (r + hi) / 2n;
      if (capacity(m) >= m * k) r = m;
      else hi = m;
    }
    // Construct from the suffix, as in Simultaneous.construct. Start is
    // zero based. Column j in a group starts at (start + j*width) mod r
    // counting j from the RIGHT. No N-by-checks array is materialized.
    let placed = 0n;
    for (let j = bins.length - 1; j >= 0; --j) {
      const g = bins[j];
      g.width = min(g.cap, r);
      g.start = r ? placed % r : 0n;
      placed += g.width * g.count;
    }
    return {n, k, checks, maximum:r, percent:fraction(r,n), used:placed,
      required:r*k, nextSupply:r === n ? null : capacity(r+1n),
      nextRequired:r === n ? null : (r+1n)*k, bins};
  }
  function preview({maximum:r, bins}, rows = 10, columns = 16) {
    const matrix = Array.from({length:Number(min(r, BigInt(rows)))}, () => []);
    let left = columns;
    for (const {count, start, width} of bins) {
      const size = Number(min(count, BigInt(left)));
      for (let j = 0; j < size; ++j) {
        for (let i = 0; i < matrix.length; ++i) {
          const offset = (start + (count - 1n - BigInt(j)) * width) % r;
          matrix[i].push((BigInt(i) + r - offset) % r < width ? 1 : 0);
        }
      }
      left -= size;
      if (!left) break;
    }
    return matrix;
  }

  function anytime({mass, capital, boundary}) {
    const n = nat(mass, "Null mass", true), b = nat(capital, "Initial capital");
    const t = nat(boundary, "Score threshold", true);
    const hit = min(n, b / t);
    return {n, b, t, hit, percent:fraction(hit,n), needed:hit*t,
      unused:b-hit*t, other:n-hit, nextCost:hit === n ? null : (hit+1n)*t};
  }

  function precision({scale, prevalence, sensitivity, falseRate, goal}) {
    const n = nat(scale, "Rate scale", true);
    function interval(value, title) {
      const pair = String(value).split("..");
      need(pair.length <= 2, "Use a single integer or low..high.");
      const lo = nat(pair[0], title), hi = nat(pair[1] ?? pair[0], title);
      need(lo <= hi && hi <= n, title + " must satisfy 0 ≤ low ≤ high ≤ scale.");
      return [lo, hi];
    }
    const [pl, pu] = interval(prevalence, "Prevalence");
    const [sl, su] = interval(sensitivity, "Sensitivity");
    const [fl, fu] = interval(falseRate, "False positive rate");
    const a = nat(goal, "Target precision");
    need(a <= n, "Target precision exceeds the scale.");
    const flags = (p,s,f) => p*s + (n-p)*f;
    const low = flags(pl,sl,fl), high = flags(pu,sl,fl);
    const allDefined = low > 0n && high > 0n;
    const tp = pl*sl, fp = (n-pl)*fu;
    const meets = allDefined && a*(tp+fp) <= n*tp;
    // Solve the integer inequality with a separate positive denominator guard.
    const weight = (n-a)*sl + a*fu;
    const crossing = weight ? (n*a*fu + weight - 1n) / weight : 0n;
    const candidate = fl === 0n && crossing === 0n ? 1n : crossing;
    const first = candidate <= n && flags(candidate, sl, fl) > 0n ? candidate : null;
    return {n, a, pl, pu, sl, su, fl, fu, tp, fp, low, high, allDefined, meets,
      first, worst:allDefined ? fraction(tp,tp+fp) : "undefined"};
  }

  // The two conditional populations use the same grid. Within each class
  // no dependence structure is supplied. Treat the panels as freely variable.
  function voting(input) {
    const alarms = simultaneous(input);
    const {checks, n, k, maximum:f} = alarms;
    const misses = simultaneous({population:n, threshold:checks-k+1n, caps:input.misses});
    need(misses.checks === checks, "The two panels must have the same number of checks.");
    const s = n - misses.maximum;
    const ppv = precision({scale:n, prevalence:input.prevalence,
      sensitivity:s + ".." + n, falseRate:"0.." + f, goal:input.goal});
    return {alarms, misses, ppv};
  }

  function review({budget, items}) {
    const limit = nat(budget, "Budget");
    need(limit <= 10000n, "Use at most 10,000 budget units.");
    const lines = String(items).trim().split(/\n/);
    need(lines.length <= 200, "Use up to 200 reviews.");
    let scale;
    const audits = lines.map((line, i) => {
      const ns = line.trim().split(/[\s,]+/).map(x => nat(x, "Row " + (i+1)));
      need(ns.length === 7, "Each row needs cost, TP, FP, FN, TN, miss loss and extra loss.");
      const [cost, tp, fp, fn, tn, miss, extra] = ns;
      const total = tp + fp + fn + tn;
      scale ??= total;
      need(total > 0n && total === scale, "Each row needs the same positive sum of four masses.");
      const before = min((tp+fn)*miss, (fp+tn)*extra);
      const after = min(tp*miss,fp*extra) + min(fn*miss,tn*extra);
      return {id:i+1, cost, before, after, gain:before-after};
    });
    // Descending capacity and a table of decisions preserve a 0-1 witness.
    // One byte per item/capacity keeps recovery independent of later updates.
    const B = Number(limit);
    const best = Array(B+1).fill(0n);
    const take = audits.map(() => new Uint8Array(B+1));
    for (let i = audits.length-1; i >= 0; --i) {
      const {cost, gain} = audits[i];
      if (cost > limit) continue;
      const c = Number(cost);
      for (let b = B; b >= c; --b) {
        const trial = best[b-c] + gain;
        if (trial > best[b]) {
          best[b] = trial;
          take[i][b] = 1;
        }
      }
    }
    const selected = [];
    let rem = B;
    for (let i = 0; i < audits.length; ++i) {
      if (take[i][rem]) {
        selected.push(i+1);
        rem -= Number(audits[i].cost);
      }
    }
    return {budget:limit, scale, audits, selected, spend:limit-BigInt(rem), gain:best[B]};
  }

  const api = Object.freeze({simultaneous, preview, anytime, precision, voting, review, fraction});
  if (typeof module !== "undefined") module.exports = api;
  else root.Calibration = api;
})(globalThis);
