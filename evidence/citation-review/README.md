# Cited cancer figure audit · 29 December 2026

[Interactive measurements](https://svyable.github.io/FraudLib/survival.html) · [Discovery job](https://github.com/Svyable/FraudLib/actions/runs/52615225572) · [Prior inventory](../nih-screen/cohort.tsv)

The Europe PMC query in [run.py](../cited-screen/run.py) returned 1,679 hits at capture. We read the first three pages in citation order, excluded the prior inventory by PMCID and selected 1,200 additional records. The screen used an NIH extramural publication tag and cancer terms, including methods papers. It excludes indexed retracted publication types at discovery. This does not rule out outstanding editorial action. Citation counts are historical and provider-specific. No claim of exhaustive coverage or prevalence.

The 1,143 articles with standard figure entries yielded 6,609 first-version PMC images. The other 57 comprise 26 article HTTP failures and 31 without standard entries. All 6,609 requested images decoded. The geometric screen returned 21,523 candidate regions across 1,138 articles. A region may be a legend, axis, control or other expected overlap. Whole-paper identity and intent cannot be inferred. The archives contain public metadata, derived measurements and source hashes. Archived results expire under Actions retention. This repository permanently keeps a compact manifest, the replay and the selected coordinates.

## Offline coverage

From the repository root, decode the base64 and zlib manifest to a TSV with columns PMCID, figure stem, citation count, PMID, comma-separated figure numbers and candidate count.

    python -c "import base64,zlib,pathlib; print(zlib.decompress(base64.b64decode(pathlib.Path('evidence/citation-review/papers.tsv.zlib.b64').read_bytes())).decode(),end='')" > papers.tsv
    sha256sum papers.tsv

Expected SHA-256 da26ae6486e1e5d4ed80e41ba6810548f143b67145223d8e43b834bd60a04882. To repeat the expensive scan with frozen paper selection, place the first four columns only in evidence/cited-screen/papers.tsv and run the discovery script in its pinned CI environment. Remote availability and feature matches can change. The original results.jsonl hash is b9d9480972133084b0d20f8d0c045b2ea0663b51e2c64167f7a35b792576d77d.

## Figure review

Run python evidence/citation-review/verify.py from a clean checkout with Python 3.12, Pillow 11.3.0, NumPy 2.2.6, requests 2.32.5 and Poppler. Files are written in the working directory. With the original measurements/results.jsonl present the replay checks its hash and regenerates the manifest. Without that file it checks the frozen manifest and the public figure sources. Grant metadata can change.

The strongest local match links [Figures 8 and 9](https://doi.org/10.1371/journal.pone.0224137) in Demidenko and Miller (2019), 163 Europe PMC citations at capture. The figures differ. Independent of SIFT, Pillow image differences and direct RGB row coordinates reproduce the checks in the viewer. We transcribed [Larkin et al., Figure 1A and 1C](https://doi.org/10.1056/NEJMoa1504030) from the source risk tables and checked them against [the published PDF, page 28](https://cinj.org/sites/cinj/files/documents/Combined%20Nivolumab%20and%20Ipilimumab%20or%20Monotherapy%20in%20Untreated%20Melanoma.pdf#page=6). The two groups overlap. The two image formats are not independent studies. This is a within-project computational check. The 0.3 percentage point tolerance and next-month comparison are exploratory. The original trial reports median progression-free survival above 11 months in both combination groups. The low readings at month 9 therefore warrant source-code review even without any tolerance choice. No test of treatment efficacy, allegation, or claim of priority.

The NIH publication query returned PMID 31765385 linked to P30CA023108 (application 11362155) and U01CA196386 (10253251). See the [original query and award receipts](https://github.com/Svyable/FraudLib/actions/runs/52617876361). Annual and project-wide funding must not be attributed to these analyses. Preserve corrections as dated subsequent records.


## Independent supplement replay (29 December 2026)

The calculation is now source-confirmed rather than inferred from pixel matching. In [Demidenko & Miller's S1 file](https://doi.org/10.1371/journal.pone.0224137.s001), pp. 9–11, the plotted values are normalized numbers at risk and the test input assigns every departure an event indicator of 1. In [Larkin et al., Fig. 1A and 1C](https://doi.org/10.1056/NEJMoa1504030) (printed p. 28), the matching rows are explicitly numbers at risk. They are not individual event times. A two-subject risk sequence (2, 1) could represent one event (KM 1/2) or one censoring (KM 1); the same risk counts alone do not determine survival.

The independent replay additionally detects an omitted value: in the PD-L1-negative ipilimumab row, the published trial has 31 at month nine, whereas the supplement moves directly from 35 to 26. The later counts are shifted one time step earlier. The supplement also uses 315 to scale the hypothetical comparison in both groups, including the 210-subject subgroup. We replicate the published construction exactly before testing changes. The logrank expected counts and variance are calculated as fractions; the chi-square survival probability is evaluated numerically.

| Group | Published pseudo-event counts (observed, comparison) | Independent p-value |
|---|---:|---:|
| Intention-to-treat | 314, 315 | 0.584317187863 |
| PD-L1-negative | 210, 314 | 0.372014513778 |

Restoring only the missing 31 in the subgroup risk sequence (with the same multiplier and pseudo-event construction) gives 0.680937531864. Changing the multiplier or the interval selection also changes the calculation. These are sensitivity checks of the published algorithm, **not corrected clinical estimates**. Without event/censoring-level data and a specified valid inferential method, treatment effects and the correct p-values are undetermined. No inference about intent, trial conduct, misconduct or grant loss follows.

Run `python evidence/citation-review/supplement_replay.py` (Python 3; Poppler `pdftotext`). It retrieves both public PDFs, refuses changed source hashes, independently parses the rows, verifies the exact omitted count and reproduces both rounded reported p-values. The same script runs in the existing citation-review workflow. For local replay, provide the downloaded PDFs as `supplement.pdf` and `original.pdf` in a directory using `--local-dir`. Source hash pins live in the script; source PDFs are not redistributed. AI-assisted reproduction. No original clinical data were obtained.

