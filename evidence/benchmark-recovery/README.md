# Evidence recovery: exact benchmark implications

This lane records useful, bounded implications of public evidence, including
supporting results, contrary results and reasonable null explanations.
It is **not** an inverse misconduct classification. An omitted optional
analysis is not a reporting violation. Nothing here is a determination
about a person, institution or clinical outcome.

## Protocol

1. Freeze the source/version, locator, license, population, denominator or
   aggregate unit, original claim and extraction. Preserve versions.
2. Decide whether the proposed recovery is a deterministic implication of
   the stated aggregates, confirmatory inference from a prespecified
   analysis, or an exploratory hypothesis. Never promote between these
   classes without new evidence and review.
3. Disclose the entire evaluated comparison family, estimands, weighting
   and rounding conventions, alternatives, and contradictory results.
   Compare prespecified outcomes with the protocol and amendments where
   applicable. Missing context is missing context, not evidence of wrongdoing.
4. For independent inference, freeze the estimand and analysis family before
   seeing new outcomes, use suitably independent holdout data or justified
   multiplicity-aware joint inference. Neither exact arithmetic nor a
   confidence interval from a selected model is independent scientific
   confirmation.
5. Record whether the author's original caution is appropriate. Never
   infer intent, medical effectiveness or safety from a mathematical
   implication alone. Preserve negative and superseded results. A second
   independent source review is required before broader claims.

Methodological references (clinical reporting standards inform the general
discipline, not a requirement imposed on this computer-science paper):
[Cochrane handbook chapter 8, section 8.7](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-08)
addresses selection based on result direction, magnitude or significance;
[chapter 7](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-07)
distinguishes missing or incomplete reporting from selection.
[CONSORT 2025](https://doi.org/10.1136/bmj-2024-081123)
items 10, 14, 28–30 distinguish amendments, planned outcomes, analyses,
balanced interpretation and limitations. [Specification curve analysis](https://doi.org/10.1038/s41562-020-0912-z)
requires a defensible nonredundant set of specifications, transparent results
and joint inference. These principles concern both under- and overstatement;
they are not a license to select favorable results after inspection.

## Frozen, nonclinical aggregate case

Source and attribution: **Shu et al., CLIPood: Generalizing CLIP to
Out-of-Distributions**, ICML 2023, PMLR 202:31716–31731,
[original paper](https://proceedings.mlr.press/v202/shu23a.html),
[Appendix B.1, Table 7](https://proceedings.mlr.press/v202/shu23a/shu23a.pdf#page=14).
The factual values in `case.json` are transcribed from the published table,
also matching [arXiv v2, 13 July 2023](https://arxiv.org/html/2302.00864v2).
The earlier [v1](https://arxiv.org/pdf/2302.00864v1) does not have this
expanded comparator table. The PMLR
[publication agreement](https://proceedings.mlr.press/pmlr-license-agreement.html)
licenses its published articles CC BY 4.0. The transformation, not the
table or research, is ours. Raw images, raw individual predictions and
training models were not retrieved. The full PDF hash was not obtained;
the paper locator, version links and exact transcribed matrix pin the
input for this receipt.

The paper's authors report a general average advantage over comparable
methods; they give the individual domains, not a claim of dominance in
every cell. The supplementary objective here is not a required omitted
analysis. The seven rows report the methods under leave-one-held-out-domain
evaluation. This is a mathematical benchmark decision problem, **not** a
single classifier independently evaluated in a new deployment.

## Exact finite consequence

Let the six domains be indexed by s, the seven rows by a and let A(a,s)
be the printed accuracy. Choose a random method independently of s with
weights w(a). Define regret to the per-domain oracle as

    R(w) = max_s (max_a A(a,s) - sum_a w(a) A(a,s)).

Equivalently this is worst expected regret over all domain distributions
on this finite set, because an adversarial distribution can concentrate
on any one domain. This loss need not be the right utility for every
application.

The CLIPood row C dominates every row except FLYP+WiSE-FT, called F.
The six C-F differences, in percentage points, are

    (-0.5, 2.8, 2.7, 0.7, 1.4, 2.3).

All five dominated comparators may be replaced by C without worsening
any domain. Among these two rows, with q the probability of F,

    R(q) = max(0.5 (1-q), 2.8 q).
    q* = 5/33 and R(q*) = 14/33 pp.

The lower bound follows by the two extremal domains: Clipart and Infograph.
The dual adversarial weights 28/33 and 5/33 on these domains give both
C and F expected regret 14/33 pp, and the remaining rows cannot improve
it. The mixture with q* attains the lower bound on all six domains.
Pure C's worst regret is 0.5 pp. This is a small but exact additional
consequence of already published aggregates.

As an arithmetic sensitivity exercise, suppose each printed score is
independently rounded within a closed interval of ±0.05 pp (not a
statistical confidence interval). C still dominates the five other
comparators and the signs of the C-F differences remain fixed. The exact
adverse regret is

    R_rounded(q) = max(0.6 (1-q), 2.9 q).
    q*_rounded = 6/35 and R_rounded(q*_rounded) = 87/175 pp.

The extreme endpoints attain each bound because the intervals are
independent and strictly inside [0,100]. This is a worst-case range under
the declared rounding model, not a model of training or sampling error.

## Equally important countervailing result

The mixture is **not** generally better. Using the nominal matrix:

| Objective | Pure C | Optimal nominal regret mixture |
|---|---:|---:|
| Worst regret (pp) | 0.5 | 14/33 |
| Equal-domain mean accuracy (%) | 3811/60 | 125293/1980 |
| Minimum absolute domain accuracy (%) | 207/10 | 6796/330 |

The alternative two objectives favor C over the regret mixture (and C
maximizes absolute worst-domain accuracy among **all** mixtures, since
no method exceeds C on Quickdraw). The displayed equal-domain means are
recalculated only from printed cells; the source's published averages
can differ slightly when underlying unrounded values are used.

## Replay and limitations

Run from the repository root with Node.js:

    node evidence/benchmark-recovery/check.cjs
    node evidence/benchmark-recovery/check.cjs --quick

The full check enumerates all 3,262,623 nonnegative allocations of
33 integer tickets among seven rows, independently of the two-row
argument. Its unique optimum is five F tickets and 28 C tickets,
matching the global continuous proof. It checks dual prices for all
seven rows, the declared rounding variant, countervailing outcomes and
synthetic two-row, three-incomparable-row and rounding-boundary cases.
The source checker was also replayed as pure JavaScript in an
independent runtime. Labels: reproduced exact calculation; no Lean
kernel proof, no CI claim, no new model measurements, no confirmatory
statistical inference.

Distributionally robust minimax regret is known, e.g.
[Minimax Regret Optimization for Robust Machine Learning under Distribution Shift](https://proceedings.mlr.press/v178/agarwal22b.html).
The targeted literature search did not find this specific matrix
calculation, but priority is not established. Later
[ICLR 2025 work](https://proceedings.iclr.cc/paper_files/paper/2025/file/10fc83943b4540a9524af6fc67a23fef-Paper-Conference.pdf#page=10)
finds substantially different IP and OOP results for CLIPood and
other competitive methods. The benchmark re-expression must not replace
independent validation on other distributions.

Next step, if scientifically useful: prespecify regret rather than accuracy,
train and validate a random method-selection policy on fresh seeds and
new held-out domains, compare it with both pure rows, retain all measured
outcomes, account for uncertainty and multiplicity. The current result
does not establish that experiment's outcome.
