# Integer counts under display rounding

[Public record](../../../docs/counts.html) · [Kernel source](../Discrete.lean)

Run `node check.cjs` from this folder. Each JSON row reports the item, scaled mean m and SD r, scale b and two histograms w in sample then population order. Each histogram starts at lo, increases by one per bin and omits trailing zeros. Null means excluded. A search limit on the factor counts can yield unresolved, never an exclusion. Half ties are included to avoid rejecting an unspecified tie rule.

* [arXiv 2604.00961 v1](https://arxiv.org/pdf/2604.00961v1#page=17), Table 1, 12 rows in print order, columns shared, first, second. Each uses 100 nonnegative integer counts. The search checks sum bounds, parity and the consecutive-integer lower bound before constructing examples. At this precision the mean fixes the sum, hence a failed construction beyond 5 is left open. The two exclusions are independent of a maximum. Only the sample convention matches the reference helper.
* [PMC5944940](https://pmc.ncbi.nlm.nih.gov/articles/PMC5944940/pdf/#page=7), Table 1 items 1–8, excluding the composite. [PMC13853198](https://pmc.ncbi.nlm.nih.gov/articles/PMC13853198/pdf/#page=9), Table 6, intervention then control in each row. Public PDF table extracts, 100 observations per column, 1–5 integer interpretation, two and one decimals respectively. Marginal controls only. No assertion of joint feasibility, response completeness or actual coding.
* `python3 journal.py` retrieves the separate publisher table and prints a response digest and numeric pairs in row order if the layout is recognized. Check row labels manually before assigning a version. Network errors are missing evidence.

Run `bash observatory/followup/verify.sh` from the repository root with the pinned Lean version and Node. The proof uses natural counts, sum S, square sum Q and divisor d. The cross-multiplied rounding cells use variance (nQ−S²)/(nd). The generic rejection lemma supplies necessary conditions, not a sufficiency claim for arbitrary moments.

## Scenario C reconstruction protocol

The [pinned upstream example](https://github.com/XuanyeDai/BMGFFM/tree/526dadac41cf017a08fdd390261bed1519748f81) supplies A3. In a clean environment with the R packages loaded by the upstream scripts installed, run `Rscript scenario.R /path/to/clean/BMGFFM` from an empty output directory with an absolute path to scenario.R. Optional first and last indices allow separate shards. The driver reuses A3 settings except for zero shared factors, runs 20,000 iterations per dataset, retains 10,000, and records each joint frequency table. It bypasses loading relabeling because the modal triple precedes that step. It uses independently chosen sampler seeds, so even a full run tests the design, not the original random draws. No upstream R code is vendored or executed in proof CI. No simulation output is claimed by this record.
