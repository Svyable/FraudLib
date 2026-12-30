# Measurement review before arithmetic

[Explorer](https://svyable.github.io/FraudLib/semantics.html) · [Original screen](SCREEN.md) · [Model size](MODEL_SIZE.md) · [Rate audit](https://svyable.github.io/FraudLib/ratio.html)

## All tables

The [full inventory](https://svyable.github.io/FraudLib/semantics.html#inventory) indexes 2,990 tables from 1,580 papers before requiring decimal pairs. Across the captions, notes and headers the extractor found count language in 78 tables, proportions in 645, SD in 373 and explicit SEM in 11. These groups overlap. A single replication number was detected for 394 tables. Those numbers are cues, not verified denominators. A reported n can be a sample size inside each run. The full inventory and its CSV preserve the source version, table coordinates and cue location. A second [bounded SEM test](SEM.md) makes use of run counts after additional checks on individual pairs.

1,579 article digests match the original screen. One article, [PMC13254330](https://pmc.ncbi.nlm.nih.gov/articles/PMC13254330/), changed at the same S3 key. The inventory uses the separately fingerprinted replacement after rechecking the DOI, Table 2 label and simulation caption. Its original row contains no paired decimals. The sample retains the original digest. No arithmetic check depends on the replacement.

## Evidence and decision

The original sample includes 2,990 tables with simulation language. Of these, 526 tables in 331 articles contain 23,076 paired decimal strings. This pass covers those pairs. A decimal pair is an extraction candidate. It need not be a mean and spread. No rate of publication errors can be inferred.

* For each source version, match the SHA-256 in sample.b64 and the body table, physical row, cell and decimal strings in cells.b64. Indices start at zero. Expand row and column spans before matching headers and stubs. The deterministic fields.b64 snapshot stores cues, short labels and layout warnings. Both snapshots are gzip-compressed JSON encoded as base64. The XML stays outside the repository. Use the original article for wording and license terms.
* Suggest a quantity from column and row evidence, with caption fallback. Time averaging takes priority over raw counts and explicit percentages are treated as proportions. Independently look for spread cues across headers, stubs, captions and notes. Include SE as a candidate SEM when the same field also mentions a mean. Bare SE alone is insufficient. Mixed spread cues, scale changes on counts, unsupported layouts and compound values block routing. A conflict can accompany a suggested label.
* Require a **reviewed**, version-specific unit and a mean cue before applying the integer SD test. Scope each decision to selected columns and rows. A number of events can be divided by time, averaged over windows or normalized by exposure. The header alone cannot identify those operations. A version change requires a fresh source check. The unit is an explicit hypothesis about the analysis, even when a code or data archive supports it.
* [Semantics.lean](../Semantics.lean) proves the decision rule and transfers the integer variance exclusion under the stated rounding assumptions. Python compares decisions to all 80 Lean states and generates 78 concrete Lean checks for eligible pairs. The browser checks the policy again. A proof does not certify the XML parser, natural-language labels, actual analysis or sample provenance.

| Candidate quantity | Pairs | Candidate spread | Pairs |
|---|---:|---|---:|
| Count | 198 | SD | 7,008 |
| Proportion | 3,723 | SEM | 1,454 |
| Continuous | 5,664 | Other | 7,314 |
| Time average | 0 | Unknown | 7,300 |
| Unknown | 13,491 | | |

Applying the floor indiscriminately would return 11,843 hits. With the reviewed units, 42 pairs enter the test and 10 fall below the bound. Withheld entries have no verdict. The 36 published factor-model checks and four time-window controls below are separate from this denominator. Labels are heuristics, with no held-out accuracy estimate. Some cues can concern a different column. The original unsigned decimal parser can miss signs, exponents, multipliers, units, multiple subgroups and nondecimal precision. Check the linked original before using any candidate.

## Scope of review

* [PMC7456085](https://pmc.ncbi.nlm.nih.gov/articles/PMC7456085/) defines model size as genes discovered. Table 3A reports mean and SD. The per-method records in the public archive contain integer sizes. Only the ten matched methods enter the check, assuming aggregation of individual records. The six Table 3B values are withheld. See [the full comparison](MODEL_SIZE.md).
* [PMC12145707](https://pmc.ncbi.nlm.nih.gov/articles/PMC12145707/) reports the true and total selected instrument counts per simulation in Tables 4, 5, 9 and 10. All 32 pairs clear this necessary lower bound. The false selection rates need a separate denominator test.
* [PMC7399191](https://pmc.ncbi.nlm.nih.gov/articles/PMC7399191/) discusses fixed times and the final 75 seconds. All 40 pairs are withheld pending the run-level definition. A synthetic example in evidence_check.py uses ten averages of five integer values each to realize 39.40 with sample SD rounding to 0.45. This is a mathematical alternative only.
* [Published Table 1](https://link.springer.com/article/10.1007/s10260-026-00861-0/tables/1) supplies 36 positive routing controls under a joint modal configuration per replicate. The display uses the variance floor only. A separate [fixed-size test](README.md) detects the additional parity exclusion.
* [PMC4365049 Table 2](https://doi.org/10.1371/journal.pone.0120635.t002) supplies four separately transcribed controls. The caption identifies a time average and the footnote identifies SD and the sampling interval. These are withheld. The caption alone does not establish whether the individual inputs to the spread are time averages or snapshots.

## Ratios of sums and averages of ratios

[Proportion.lean](../Proportion.lean) proves a necessary interval condition for the pooled false fraction with a common set of runs, positive total selections, mean counts in hundredths and rate in ten-thousandths. Both rounding endpoints are admitted. The text introducing Tables 4 and 5 defines the pooled estimator. Extending it to Tables 9 and 10 assumes the same definition there. Disjoint intervals occur in 3, 1, 4 and 4 rows respectively.

Each entry of rate_rows.json includes a synthetic histogram of triples [true count, total count, multiplicity]. Check every histogram with rates.py using exact fractions. They give a separate alternative for each row using 1,000 equally weighted run-specific false fractions, positive denominators, two rounded means and two sample SDs. They are independent existence examples and do not identify the observed data, missing-value rules or estimator. A sixth statistic, TDR under ten true instruments per run, fits 15 histograms. Table 10 Bidir-SW(AIC) is excluded from that additional match. A rate of 0.7748 under this premise would require a true mean of at least 7.7475, above 7.745.

## Reproduction

From this folder with Python 3.10 or later, the first block retrieves public files without executing upstream code. A missing or changed source prevents a successful comparison.

```sh
python3 collect.py --all
python3 inventory.py --xml
python3 semantics.py --verify-xml
python3 -c 'from evidence_check import xml_check; xml_check()'
python3 replay_model_size.py --fetch
```

Proof CI uses the frozen evidence without network access. From repository root, use the pinned Lean toolchain and Node. For the last step install Playwright and set CHROME_BIN if needed.

```sh
bash observatory/followup/verify.sh
(cd observatory/followup/counts && python3 semantics.py && python3 summaries.py && python3 sem.py --build && python3 inventory.py --build)
python3 observatory/followup/counts/ui_check.py
```

No screening result determines misconduct or responsibility. The most useful follow-up is the exact table script with run identifiers, grouping rules, denominators, exclusion policy and source version.
