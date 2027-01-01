# Two-stage table audit

Scope: a replay of two published aggregate table rows, not an accusation, clinical tool, recruitment recommendation, new optimal design, or investigation of individuals. No patient input, uploads, probabilities fitted from data, ranking, or automatic referrals.

## Reproduction and source boundaries

- Qin F, Wu J, Chen F et al., BMC Medical Research Methodology (2020) 20:126, DOI [10.1186/s12874-020-01017-8](https://doi.org/10.1186/s12874-020-01017-8), Table 2 page 7. The two row counts and original displayed operating values were independently read from the open-access primary PDF text. The original numbers are retained unmodified in the frozen fixture. Article CC BY 4.0, [license](https://creativecommons.org/licenses/by/4.0/). The Methods candidate class is capped by a study-period accrual limit; its numeric value for these rows is not established by this audit.
- Mander AP, Thompson SG, Contemporary Clinical Trials (2010) 31:572–578, DOI [10.1016/j.cct.2010.07.008](https://doi.org/10.1016/j.cct.2010.07.008). Independently inspected Table 3, p. 576, from the [Cardiff institutional PDF](https://orca.cardiff.ac.uk/id/eprint/123278/1/1-s2.0-S155171441000114X-main.pdf#page=5). The H0-optimal efficacy-stop rows are (5 11)/15, 18/46 and (8 14)/24, 24/63 in original notation. Their strict rejection boundaries are translated into inclusive counts by adding one to efficacy and final cutoffs; futility is unchanged. The corresponding Simon designs are included only as a test comparator, not separately counted.
- Credit Tyler Satchel Orden, *A machine-checked audit of two published tables of two-stage phase II designs*, Zenodo DOI [10.5281/zenodo.25157510](https://doi.org/10.5281/zenodo.25157510), non-peer-reviewed at the source observation. Palomar #000133, exact MIT repository [aef2b2e59811218eeae72012dcd6ee9e400bcad8](https://github.com/Tyorden/trial-design-tables-lean/tree/aef2b2e59811218eeae72012dcd6ee9e400bcad8), `TrialDesigns/T1/Proof.lean` blob `60385ba186812e44edb92f016a027930d17ca89d`, license blob `9ea3272cef75968b80f671f939e94a8b24222e6a`. We independently implement weighted Bernoulli convolution and joint response-count enumeration, not donor proof code. Donor registry status and author-reported Lean results are not our own kernel replay.

The inclusive reading reproduces all four rounded operating quantities in both selected rows; the strict reading gives power about .739924 and .863457 versus specified .8 and .9. The comparator ENs are lower under the inclusive interpretation of the primary rows, and both comparators satisfy endpoint limits. This is a comparison between known designs. The two comparators have total sample size 46 and 63 versus 42 and 56: they are excluded by a hypothetical cap 45 and 62 respectively, eligible at 46 and 63. The original source's cap remains unknown in the instrument. Do not infer global optimality, a cap's original value, or fraud from these numerical facts.

## Checks

Node exact arithmetic tests:

```sh
node --test docs/trial-design-audit/model.test.mjs
```

The independently written exhaustive Bernoulli word oracle checks 6,312 synthetic cases against the count convolution and validates strict-to-inclusive conversion. The published rows' endpoint limits, exact reduced EN fractions, displayed rounded values, earlier Simon and Mander comparators, literal powers, cap eligibility, and malformed inputs are asserted. The two published rows are not a search corpus.

For layout/interaction, serve `docs` from a local static HTTP server on port 4178 and run `node docs/trial-design-audit/browser.test.mjs` with pinned Playwright and Chromium installed. This tests actual /trial-design-audit/ at 320/390/1280px including exact detail expansion and no overflow; no external URL is fetched by tests.

Native Lean candidate `FraudLib/TrialDesignAudit.lean` and `FraudLibTest/TrialDesignAudit.lean`: structural boundary and cap theorems plus independent `Nat`-weighted published controls. Require a warning-fatal native build, explicit named standard-only axiom audit and independent fresh kernel replay before any claim of Lean verification. JS results are distinct from Lean evidence. Native Lean and Chromium verification have not yet been independently completed in this environment.
