# Model-size summaries in Table 3

[Article](https://doi.org/10.1186/s12859-020-03718-9) · [PMC Table 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC7456085/#Tab3) · [Discussion citation correction](https://doi.org/10.1186/s12859-020-03822-w) · [Results archive](https://github.com/SamirRachidZaim/binomialRF_simulationStudy/tree/116886606cae1b9ae13df9776af4de53d5bf2562/results/simulations_mainEffects)

The November 2020 correction addresses references in the Discussion. It does not address Table 3. No inference of intent follows from this numerical comparison.

Run `python3 replay_model_size.py` to check the archived aggregate moments and all 16 printed model-size pairs. Add `--fetch` to independently retrieve the public article XML and 32 pinned CSV exports. Alternatively pass `--checkout PATH` pointing to that revision of the source repository and `--xml PATH` to the pinned PMC XML. SHA-256 digests identify the exact versions. Updated source files need a separate review.

The Table 3 heading and note identify the summary as mean (standard deviation). Each of the 16 model-size pairs is incompatible with a standard deviation of individual integer counts, even admitting both rounding ties. Averages across groups of runs could be fractional. Table 3B lacks matching 10,000-feature exports in this folder and is excluded from the reconstruction below.

## Independent check of Table 3A

Twenty-six exports contain usable rows. Six consist of error records. The reader counts 3,196 error records altogether and 128,040 usable rows, 12,804 per method. The statistical unit here is a usable method row. We do not assume these rows are independent. For precision, recall, test error and model size, each archived triple gives the observed count, sum and sum of squares in that order. The script computes the sample SD on each column using all its nonmissing entries. All 30 precision, recall and test-error summaries reproduce at the displayed precision.

The fourth column follows a distinct numerical pattern. In nine of ten rows the printed pair exactly matches another method's mean model size and **test-error SD**, rounded to two places. In the remaining PIMP row, that same pair matches PIMP's own 2,625 complete records after dropping 10,179 entries with missing precision and zero model size. This restriction was tested after inspection. These equalities do not establish how the published table was assembled.

| Method | Printed model size | Pooled size mean (SD) | Source of matching size mean and test-error SD |
|---|---:|---:|---|
| AUCRF | 8.74 (0.13) | 63.38 (40.93) | Boruta |
| binomialRF | 81.72 (0.08) | 8.66 (3.90) | RFE |
| Boruta | 63.38 (0.1) | 8.74 (3.81) | AUCRF |
| EFS | 8.66 (0.13) | 35.44 (24.06) | binomialRF |
| Perm | 59.42 (0.1) | 250.29 (180.02) | Vita |
| PIMP | 1.47 (0.11) | 0.30 (0.70) | PIMP complete records |
| RFE | 250.29 (0.09) | 81.72 (58.39) | Perm |
| VarSelRF | 12.31 (0.12) | 40.95 (28.18) | VSURF |
| Vita | 35.44 (0.1) | 59.42 (26.35) | EFS |
| VSURF | 40.95 (0.1) | 12.31 (5.23) | VarSelRF |

The [published summary function](https://github.com/SamirRachidZaim/binomialRF_simulationStudy/blob/116886606cae1b9ae13df9776af4de53d5bf2562/code/visualizeResults/visualize_results.R#L176-L198) retains columns 2–4 and 6, omitting ModelSize in column 5. This leaves the preparation of the final column unresolved. The original merge keys, table script, aggregation rules, missing-value policy and Table 3B exports would resolve the question. The pooled estimates are an independent reconstruction under stated assumptions.
