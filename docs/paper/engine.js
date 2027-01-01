// SPDX-License-Identifier: 0BSD
// Find printed results that can be recalculated, and compare them with the
// arithmetic. Pure functions, no network access and no page access.
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.PaperCheck = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // ---------- text ----------
  const SUP = { '⁰': 0, '¹': 1, '²': 2, '³': 3, '⁴': 4, '⁵': 5, '⁶': 6, '⁷': 7, '⁸': 8, '⁹': 9 };
  function normalize(text) {
    return text
      .replace(/([χΧX𝜒𝝌]\s?)²/gu, 'χ2')
      .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, c => ' ^' + SUP[c])   // keep footnote marks apart from counts
      .normalize('NFKC')
      .replace(/\u00ad/g, '')
      .replace(/[\u2212\uFE63\uFF0D]/g, '-')
      .replace(/[\u2010\u2011]/g, '-')
      .replace(/[\u2012\u2014\u2015]/g, '–')
      .replace(/(\d)[·∙⋅](\d)/g, '$1.$2')              // 12·5 is a decimal in some journals
      .replace(/\s+/g, ' ');
  }

  // ---------- exact rounding ----------
  const decimals = s => (s.split('.')[1] || '').length;
  const integer = s => BigInt(s.replace(/,/g, ''));
  /** Can count/total be printed as this percentage? Ties may round either way. */
  function percentFits(count, total, printed) {
    const scale = 10n ** BigInt(decimals(printed));
    const shown = BigInt(printed.replace('.', ''));
    const gap = 200n * scale * count - 2n * shown * total;
    return gap <= total && -gap <= total;
  }
  function percentText(count, total, places) {
    const scale = 10n ** BigInt(places);
    const units = (200n * scale * count + total) / (2n * total);
    const s = units.toString().padStart(places + 1, '0');
    return places ? s.slice(0, -places) + '.' + s.slice(-places) : s;
  }
  function truncates(count, total, printed) {
    const scale = 10n ** BigInt(decimals(printed));
    return 100n * scale * count / total === BigInt(printed.replace('.', ''));
  }

  // ---------- distributions ----------
  function logGamma(x) {
    const c = [676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059,
      12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - logGamma(1 - x);
    x -= 1;
    let a = 0.99999999999980993;
    const t = x + 7.5;
    for (let i = 0; i < 8; i++) a += c[i] / (x + i + 1);
    return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
  }
  function betaFraction(a, b, x) {
    const tiny = 1e-300;
    let c = 1, d = 1 - (a + b) * x / (a + 1);
    if (Math.abs(d) < tiny) d = tiny;
    d = 1 / d;
    let h = d;
    for (let m = 1; m <= 2000; m++) {
      let k = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m));
      d = 1 + k * d; if (Math.abs(d) < tiny) d = tiny;
      c = 1 + k / c; if (Math.abs(c) < tiny) c = tiny;
      d = 1 / d; h *= d * c;
      k = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1));
      d = 1 + k * d; if (Math.abs(d) < tiny) d = tiny;
      c = 1 + k / c; if (Math.abs(c) < tiny) c = tiny;
      d = 1 / d;
      const step = d * c;
      h *= step;
      if (Math.abs(step - 1) < 1e-14) break;
    }
    return h;
  }
  /** Regularized incomplete beta. y is 1 - x, passed in to keep small tails accurate. */
  function beta(a, b, x, y) {
    if (x <= 0) return 0;
    if (y <= 0) return 1;
    const front = Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log(y));
    return x < (a + 1) / (a + b + 2) ? front * betaFraction(a, b, x) / a : 1 - front * betaFraction(b, a, y) / b;
  }
  /** Upper tail of the regularized incomplete gamma function. */
  function gammaUpper(a, x) {
    if (x <= 0) return 1;
    const front = Math.exp(a * Math.log(x) - x - logGamma(a));
    if (x < a + 1) {
      let term = 1 / a, sum = term;
      for (let n = 1; n < 5000; n++) { term *= x / (a + n); sum += term; if (term < sum * 1e-16) break; }
      return Math.max(0, 1 - front * sum);
    }
    let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (let i = 1; i < 5000; i++) {
      const k = -i * (i - a);
      b += 2;
      d = k * d + b; if (Math.abs(d) < 1e-300) d = 1e-300;
      c = b + k / c; if (Math.abs(c) < 1e-300) c = 1e-300;
      d = 1 / d;
      const step = d * c;
      h *= step;
      if (Math.abs(step - 1) < 1e-15) break;
    }
    return front * h;
  }
  const tail = {
    t: (x, df) => beta(df / 2, 0.5, df / (df + x * x), x * x / (df + x * x)),
    F: (x, d1, d2) => x <= 0 ? 1 : beta(d2 / 2, d1 / 2, d2 / (d2 + d1 * x), d1 * x / (d2 + d1 * x)),
    chi2: (x, df) => gammaUpper(df / 2, x / 2),
    z: x => gammaUpper(0.5, x * x / 2),
    r: (x, df) => Math.abs(x) >= 1 ? 0 : tail.t(x * Math.sqrt(df / (1 - x * x)), df)
  };

  // ---------- reading numbers ----------
  const NUM = String.raw`(?:\d+(?:\.\d+)?|\.\d+)`;
  const INT = String.raw`(?:\d{1,3}(?:,\d{3})+|\d{1,7})`;
  const signed = s => Number(s.replace(/^[–-]\s*/, '-').replace(/^-\./, '-0.'));
  const half = s => 0.5 * 10 ** -decimals(s);
  const show = p => p < 0.0001 ? 'below 0.0001' : p.toFixed(p < 0.001 ? 5 : p < 0.01 ? 4 : 3);

  // ---------- check 1: a count, its total and a percentage ----------
  const COUNT = String.raw`(?<![\d.,/–-])(${INT})\s?(?:\/|of|out of)\s?(?:the\s|all\s)?(${INT})(?![\d/]|[.,]\d)`;
  const PCT = String.raw`(\d{1,3}(?:\.\d+)?)\s?%`;
  const FRACTIONS = [
    [new RegExp(COUNT + String.raw`(?:\s[a-z][a-z-]*){0,3}\s?[(\[]\s?` + PCT + String.raw`\s?(?=[)\];,])`, 'gi'), [1, 2, 3]],
    [new RegExp(String.raw`[(\[]\s?(?:n\s?=\s?)?` + COUNT + String.raw`\s?[;,]\s?` + PCT + String.raw`\s?(?=[)\];,])`, 'gi'), [1, 2, 3]],
    [new RegExp(String.raw`(?<![\d.–-])` + PCT + String.raw`\s?[(\[]\s?(?:n\s?=\s?)?` + COUNT + String.raw`\s?(?=[)\];,])`, 'gi'), [2, 3, 1]]
  ];
  function fractions(text) {
    const out = [];
    for (const [re, [a, b, c]] of FRACTIONS) for (const m of text.matchAll(re)) {
      const count = integer(m[a]), total = integer(m[b]), printed = m[c];
      if (total === 0n || out.some(o => m.index < o.index + o.length && o.index < m.index + m[0].length)) continue;
      const item = { kind: 'percentage', index: m.index, length: m[0].length, printed: printed + '%' };
      if (count > total) {
        Object.assign(item, { status: 'mismatch', title: 'The count is larger than its total',
          detail: `The text prints ${m[a]} out of ${m[b]}.`, reasons: ['The two numbers may be swapped, or may not be a part and its whole.'] });
      } else if (percentFits(count, total, printed)) {
        Object.assign(item, { status: 'match', title: 'The percentage matches', detail: `${m[a]} / ${m[b]} rounds to ${printed}%.` });
      } else {
        const right = percentText(count, total, decimals(printed));
        item.status = 'mismatch';
        item.title = `The text prints ${printed}%. The counts give ${right}%.`;
        item.detail = `${m[a]} / ${m[b]} = ${percentText(count, total, decimals(printed) + 2)}%.`;
        item.reasons = ['The percentage may use a different total, for example after excluding missing data.', 'It may be a weighted or adjusted estimate.'];
        if (truncates(count, total, printed)) { item.status = 'note'; item.reasons = ['Cutting off the extra digits gives the printed value, so this is probably truncation.']; }
        else if (percentFits(total - count, total, printed)) item.reasons.unshift('The printed value matches the remaining group, so the text may describe the complement.');
      }
      out.push(item);
    }
    return out;
  }

  // ---------- check 2: a test statistic and its p-value ----------
  const P = String.raw`\s?[,;]?\s?(?:two-(?:tailed|sided)\s)?p(?:-?\s?values?)?\s?([=<>≤≥])\s?(${NUM})(?!\d|\s?[x×]\s?10)`;
  const TESTS = [
    ['t', new RegExp(String.raw`(?<![A-Za-z])t\s?\(\s?(${NUM})\s?\)\s?=\s?([–-]?\s?${NUM})` + P, 'g')],
    ['r', new RegExp(String.raw`(?<![A-Za-z])r\s?\(\s?(\d+)\s?\)\s?=\s?([–-]?\s?${NUM})` + P, 'g')],
    ['F', new RegExp(String.raw`(?<![A-Za-z])F\s?\(\s?(${NUM})\s?[,;]\s?(${NUM})\s?\)\s?=\s?(${NUM})` + P, 'g')],
    ['chi2', new RegExp(String.raw`(?:χ\s?\^?\s?2|(?<![A-Za-z])(?:X\s?\^?\s?2|[Cc]hi-?\s?squared?))\s?\(\s?(\d+)(?:\s?[,;]\s?[Nn]\s?=\s?${INT})?\s?\)\s?=\s?(${NUM})` + P, 'g')],
    ['z', new RegExp(String.raw`(?<![A-Za-z])[zZ]\s?=\s?([–-]?\s?${NUM})` + P, 'g')]
  ];
  const NAMES = { t: 't', r: 'r', F: 'F', chi2: 'χ²', z: 'z' };
  function tests(text) {
    const out = [];
    for (const [kind, re] of TESTS) for (const m of text.matchAll(re)) {
      const v = m.slice(1);
      const sign = v[v.length - 2], printed = v[v.length - 1], stat = v[v.length - 3];
      const df = v.slice(0, v.length - 3).map(Number);
      const value = Math.abs(signed(stat)), e = half(stat), p = Number(printed);
      if (df.some(d => !(d > 0)) || p > 1 || (kind === 'r' && value > 1)) continue;
      // Every p-value the printed statistic could stand for, before it was rounded.
      const high = tail[kind](Math.max(0, value - e), ...df), low = tail[kind](value + e, ...df);
      const fits = (lo, hi) => {
        const slack = 1e-9;
        if (sign === '=') return lo <= p + half(printed) + slack && p - half(printed) <= hi + slack;
        return /[<≤]/.test(sign) ? lo <= p + slack : hi >= p - slack;
      };
      const item = { kind: 'p-value', index: m.index, length: m[0].length, printed: `p ${sign} ${printed}` };
      const exact = tail[kind](value, ...df);
      const name = NAMES[kind] + (df.length ? `(${df.join(', ')})` : '');
      if (fits(low, high)) {
        Object.assign(item, { status: 'match', title: 'The p-value matches', detail: `${name} = ${stat} gives p = ${show(exact)}.` });
      } else if (/^[trz]$/.test(kind) && fits(low / 2, high / 2)) {
        Object.assign(item, { status: 'note', title: 'The p-value matches a one-sided test',
          detail: `${name} = ${stat} gives p = ${show(exact / 2)} one-sided and ${show(exact)} two-sided.`, reasons: ['Check whether the paper says its test was one-sided.'] });
      } else if (sign === '=' && p > 0 && p <= 0.001 && high < p) {
        Object.assign(item, { status: 'note', title: `The p-value is smaller than the printed ${printed}`,
          detail: `${name} = ${stat} gives p = ${show(exact)}.`, reasons: ['Some papers use .001 as the smallest value they print, so this probably means “below .001”.'] });
      } else {
        item.status = 'mismatch';
        item.title = `The text prints p ${sign} ${printed}. The statistic gives p = ${show(exact)}.`;
        item.detail = `Allowing for rounding, ${name} = ${stat} gives p from ${show(low)} to ${show(high)}.`;
        item.reasons = ['The p-value may be corrected for multiple tests or for unequal variances.', 'A digit, the degrees of freedom or the sign may be misprinted.'];
        // Does the recalculated range fall on the other side of 0.05?
        const saysAbove = p > 0.05 && !/[<≤]/.test(sign) || p >= 0.05 && /[>≥]/.test(sign);
        const saysBelow = p <= 0.05 && !/[>≥]/.test(sign);
        item.raised = sign === '=' && p - half(printed) > high;   // corrections only raise p-values
        item.manyGroups = kind === 'F' && df[0] > 1;
        item.crosses = saysBelow && low > 0.05 || saysAbove && high < 0.05;
      }
      out.push(item);
    }
    return out;
  }

  // ---------- check 3: an estimate inside its own interval ----------
  const SN = String.raw`[–-]?\s?${NUM}`;
  const CI = new RegExp(String.raw`(?<![\d.,^])(${SN})\s?%?\s?[(\[;,]\s?(?:9\d(?:\.\d)?\s?%)\s?(?:CI|confidence intervals?)\s?[:=,]?\s?[(\[]?\s?(${SN})\s?%?\s?(to|,|;|–|-)\s?(${SN})(?!\d|\.\d)`, 'gi');
  const NAMED = /(?:\b(?:a|adjusted |crude |pooled )?(?:OR|HR|RR|IRR|MD|WMD)s?|\b(?:odds|hazards?|risk|rate|incidence rate) ratios?|\brelative risks?|\b(?:mean|risk|rate) differences?)\s?(?:\[[A-Za-z]+\]|\((?:OR|HR|RR|IRR|MD|aOR|aHR|aRR)\))?\s?(?:[=:,]|was|of|is)?\s*$/i;
  function intervals(text) {
    const out = [];
    for (const m of text.matchAll(CI)) {
      // Only trust a number that is named as a ratio or a difference. Standard
      // errors, effect sizes and R² often sit just before someone else's interval.
      const before = text.slice(Math.max(0, m.index - 60), m.index);
      if (!NAMED.test(before)) continue;
      const [est, lo, hi] = [m[1], m[2], m[4]].map(signed);
      const size = s => half(s.replace(/^[–-]\s?/, ''));
      const slack = size(m[1]) + Math.max(size(m[2]), size(m[4])) + 1e-9;
      const item = { kind: 'interval', index: m.index, length: m[0].length, printed: `${m[2]} to ${m[4]}` };
      const inside = lo <= est + slack && est <= hi + slack;
      if (lo <= hi && inside) Object.assign(item, { status: 'match', title: 'The estimate lies inside its interval', detail: `${m[2]} ≤ ${m[1]} ≤ ${m[4]}.` });
      else {
        // A lost or ambiguous minus sign is common in extracted text. Say nothing then.
        const bounds = [Math.abs(lo), Math.abs(hi)].sort((a, b) => a - b), size0 = Math.abs(est);
        if ((lo > hi || est * lo < 0 || est * hi < 0 || lo < 0) && size0 <= bounds[1] + slack) continue;
        item.status = 'mismatch';
        item.title = lo > hi ? 'The interval runs from a higher number to a lower one' : 'The estimate lies outside its own interval';
        item.detail = `The text prints ${m[1]} with an interval from ${m[2]} to ${m[4]}.`;
        item.reasons = ['The number before the interval may not be the estimate it belongs to.', 'A digit or sign may be misprinted.'];
      }
      out.push(item);
    }
    return out;
  }

  /** Drop a word that the excerpt cut in half. */
  const words = (s, start, end) => { if (start) s = s.replace(/^\S*\s/, ''); return end ? s.replace(/\s\S*$/, '') : s; };

  /** sections: [{ label, text }]. Returns every result that could be recalculated. */
  function analyse(sections) {
    const results = [], whole = sections.map(s => s.text).join(' ').replace(/[\u00ad\u2010-\u2015-]\s*/g, '');
    const spherical = /greenhouse|geisser|huynh|feldt|sphericity/i.test(whole);
    const multiple = /bonferroni|holm\b|hochberg|tukey|(?:correct|adjust)(?:ed|ing|ion|ment)s? (?:\w+ ){0,3}(?:for )?(?:multiple|p\W?values?)|false discovery/i.test(whole);
    sections.forEach(({ label, text }, order) => {
      const clean = normalize(text);
      for (const r of [...fractions(clean), ...tests(clean), ...intervals(clean)]) {
        const end = r.index + r.length;
        if (r.status === 'mismatch' && r.raised && (multiple || spherical && r.manyGroups)) {
          r.status = 'note'; r.crosses = false;
          r.reasons = ['The paper mentions a statistical correction. Corrections raise p-values, which could explain this. Check that one was applied here.'];
        }
        delete r.raised; delete r.manyGroups;
        results.push({ ...r, label, order,
          before: words(clean.slice(Math.max(0, r.index - 90), r.index), r.index > 90, false), quote: clean.slice(r.index, end) + (/[)\]]/.test(clean[end] || '') ? clean[end] : ''),
          after: words(clean.slice(end + (/[)\]]/.test(clean[end] || '') ? 1 : 0), end + 70), false, clean.length > end + 70) });
      }
    });
    results.sort((a, b) => a.order - b.order || a.index - b.index);
    const count = s => results.filter(r => r.status === s).length;
    return { results, mismatches: count('mismatch'), notes: count('note'), matches: count('match'),
      characters: sections.reduce((n, s) => n + s.text.replace(/\s/g, '').length, 0) };
  }

  /** Work out what a pasted link or identifier points to. */
  function parseLink(input) {
    let s = input.trim();
    try { s = decodeURIComponent(s); } catch { /* keep the text as typed */ }
    let m = s.match(/PMC\d{3,9}/i);
    if (m) return { type: 'pmcid', id: m[0].toUpperCase() };
    m = s.match(/\b10\.\d{4,9}\/[^\s?#&"<>]+/);
    if (m) return { type: 'doi', id: m[0].replace(/(?:\/(?:full|pdf|abstract|epub|fulltext)|\.pdf|[).,;])+$/i, '') };
    m = s.match(/(?:pubmed[^\d]*|^pmid:?\s*|^)(\d{5,9})\/?$/i);
    if (m) return { type: 'pmid', id: m[1] };
    m = s.match(/arxiv[^\d]*(\d{4}\.\d{4,5}(?:v\d+)?)/i);
    if (m) return { type: 'url', id: `https://arxiv.org/pdf/${m[1]}` };
    if (/^https:\/\/\S+\.\S+/i.test(s)) return { type: 'url', id: input.trim() };
    return null;
  }

  return { analyse, normalize, percentFits, percentText, tail, parseLink };
});
