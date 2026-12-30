# What can be an ordinary standard error?

[Interactive ceiling and all tested pairs](https://svyable.github.io/FraudLib/sem.html) · [Proof](../BoundedSEM.lean) · [Extractor and exact checks](sem.py) · [Version and page receipts](sem_sources.json)

## Scope

From 23,076 decimal pairs, use the [measurement screen](SEMANTICS.md) to select a proportion and a possible SEM with no conflicting cues. Require a single local metric in the row or column, an explicit mean or average, standard error language attached to parentheses or brackets, and a single replication count in the caption or note. Do not take the sample size in a simulation as the number of simulated datasets. Rescale by 100 when the source explicitly says all entries were multiplied by 100. Reject recognized alternative uncertainty estimators. Exact cell syntax, coordinates and article hashes must match on source replay. The extraction uses the existing decimal-pair universe, so integer strings such as 100 (2.3) are outside this pass.

These rules identified 343 pairs in 11 tables. None entered the integer SD test. An SE label alone does not prove an estimator. The conditional check assumes each run contributes one number in [0,1], equal weights, all stated runs contributing, and ordinary sample SD divided by the square root of the number of runs. Rates with empty denominators, a pooled ratio, repeated runs collapsed into groups, bootstrap, weighting or another variance estimator can require a different analysis. Investigate the definition and effective replication count first.

## Mathematical certificate

For n ≥ 2, let μ be the actual mean. The pointwise inequality x² ≤ x for 0 ≤ x ≤ 1 gives

    SEM² ≤ μ(1 − μ) / (n − 1) ≤ H(1 − L) / (n − 1).

L and H are the displayed mean's half-step endpoints after scale conversion, allowing ties. L is clipped at zero. H may exceed one, making the bound conservative. Let e be the nonnegative lower endpoint of the SE. When e > 0 the bound allows at most floor(1 + H(1 − L)/e²) runs. A larger n is excluded. A smaller n still requires a feasibility check. We round displayed upper bounds upward. Decisions use exact fractions.

Lean proves necessity for arbitrary lists of rational observations with a common positive denominator, including proportions from unequal run denominators. CI generates and checks all 343 concrete decisions using the proved test. Independently, Python maximizes μ(1 − μ) over the rounding interval by projecting 1/2 onto it. Both tests agree on all included records. Neither proof validates the source interpretation. The following are conditional exclusions, with no inference about cause or intent.

| Source and definition | Checked | Outside | Source-specific question |
|---|---:|---:|---|
| [Table 1, sensitivity and specificity](https://doi.org/10.1038/s41598-021-82332-y) | 22 | 1 | Did the Homo-W entry use SD instead of the SE in the table note? |
| [Tables 2–5, true positive and false discovery rates](https://doi.org/10.1007/s11222-025-10582-1) | 100 | 3 | How many nonempty selections contribute to each FDR? The bound for 0.73 (0.046) admits up to 98 of the 100 runs. |
| [Tables 1–4, precision and recall](https://doi.org/10.3389/fgene.2021.656826) | 192 | 2 | Both values occur for L-meta recall at M = 2 in Table 1. Were the reported errors computed across simulations? |
| [Table 1, false positive rate](https://doi.org/10.1186/s12859-022-04700-3) | 27 | 1 | Both entries are scaled by 100. For the proposed method under model (9), 100 is the sample size and 200 is the replication count. |
| [Table 3, modified false discovery rate](https://doi.org/10.1186/s12859-022-05016-y) | 2 | 2 | Applies only if mFDR was estimated as an ordinary average of bounded per-run fractions. Verify the denominator and any other uncertainty procedure. |

The published PDF of each paper independently confirms the flagged numerical strings. Table notes supply the assumptions. For the first paper, [public method code](https://github.com/kehongjie/CoxTOTEM/tree/e38ba81dcee0714550f57e4654decc3912186eca) does not establish how the final table was aggregated. No original run-level observations were reconstructed for this screen.

## Two feasible alternative summaries

These synthetic examples illustrate a reason to verify labels. They make no claim about the authors' actual calculations.

* Cox-TOTEM, 100 runs with ten true predictors each. Detecting 10 in 80 runs, nine in 17 and eight in three gives sensitivity 0.977, sample SD rounding to 0.049 and SEM rounding to 0.005.
* MD-SS, 100 runs with 16 true predictors each. Detecting four in two runs, 14 in 68 and 16 in 30 gives 0.90, sample SD rounding to 0.110 and SEM rounding to 0.011.

## Replay

From this folder, run the following with Python 3.10 or later. The PDF check uses Poppler pdftotext with layout preservation. All files must match the recorded SHA-256. A missing or changed version requires review. Source material remains under its original license.

```sh
python3 collect.py
mkdir -p pdf
python3 - <<'PY'
import json, pathlib, urllib.request
for p in json.load(open('sem_sources.json'))['pdf']:
    key=p+'.1'
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/{key}/{key}.pdf'
    pathlib.Path('pdf',p+'.pdf').write_bytes(urllib.request.urlopen(url,timeout=60).read())
PY
python3 sem.py --xml --pdf pdf --build
```

Proof CI runs on the frozen evidence without downloading articles. Run `bash observatory/followup/verify.sh` from the repository root to reproduce the axiom audit and fresh kernel checks.
