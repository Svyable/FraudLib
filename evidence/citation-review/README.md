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
