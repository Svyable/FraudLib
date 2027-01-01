# Check a paper

[Open the page](https://svyable.github.io/FraudLib/paper/). It reads a PDF on your device, or an open-access article from Europe PMC, and recalculates printed results.

## Rules

- **Percentages.** A count, its total and a percentage printed together. Division uses exact integers. Ties may round either way.
- **p-values.** t, F, r, z and χ² statistics printed with their degrees of freedom and a p-value. A statistic printed as 2.20 could have been anything from 2.195 to 2.205, so the p-value is compared with that whole range. The idea follows [statcheck](https://doi.org/10.3758/s13428-015-0664-2); the code is independent.
- **Intervals.** An estimate named as a ratio or a difference should lie inside its own interval.

Four patterns are reported separately because they usually have a simple explanation: cut-off digits, one-sided tests, .001 used as the smallest printed p-value, and p-values that are larger than expected in a paper that mentions a statistical correction.

The browser calculations are not Lean proofs. The percentage check uses the same rounding convention as `NestedTotals.mem_rounded_iff`.

## Trial on real papers

On January 1, 2027 we ran an earlier draft on 39 open-access articles, then read each of its 11 flags. Seven were p-values that did not match their statistics. Four were wrong: the checker had paired an interval with a standard error, an effect size or part of a fraction. The interval rule now needs a named ratio or difference, and those layouts are regression tests. With that change and the correction rule below, the same articles gave 243 recalculated results: 234 matches, 4 with a likely explanation and 5 mismatches. One mismatch is a deliberate example of a typing error in the statcheck paper.

We also read the PDF of [Schmidt's critique of statcheck](https://arxiv.org/abs/1610.01010), which quotes flags on corrected p-values from the author's own study. The first draft called all 17 values it read mismatches. The correction rule now explains 13 and leaves four, each smaller than the recalculated value. Schmidt reports four real mistakes in that study but does not list them, so the match in number is encouraging, not proof that they are the same four.

This was a convenience sample used to find bugs. It does not measure accuracy or how common errors are, and no authors were asked about the flagged values.

## Repeat the tests

```sh
node --test scripts/paper.test.cjs
python3 -B evidence/paper/browser.py   # needs Playwright and Chromium
```

The browser test uses invented papers and makes no outside requests.

`docs/vendor/pdfjs/` holds the unmodified legacy build of pdfjs-dist 4.10.38 (Apache 2.0).
