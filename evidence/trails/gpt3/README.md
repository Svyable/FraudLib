# GPT-3 MultiRC overlap audit

The [case page](../../../docs/trails/gpt3/index.html) examines one reporting ambiguity. The printed per-question interpretation fails for both MultiRC subgroups. Alternative scoring or aggregation could account for the rates. The original model predictions are unavailable here.

## Source and scope

Brown et al., *Language Models are Few-Shot Learners*, NeurIPS 2020. Checked 2026-12-30.

| Source | Scope |
| --- | --- |
| [Conference supplement, p. 6](https://proceedings.neurips.cc/paper_files/paper/2020/file/1457c0d6bfcb4967418bfb8ac142f64a-Supplemental.pdf#page=6) | Table C.2. Transcription of all 32 rows marked acc, across splits, in print order. The gram column is the overlap detection length. The CSV keeps the source terms dirty and clean for detected and undetected overlap. |
| [Conference supplement, p. 18](https://proceedings.neurips.cc/paper_files/paper/2020/file/1457c0d6bfcb4967418bfb8ac142f64a-Supplemental.pdf#page=18) | Figure G.15 defines success as correctly labelling all options within a question. |
| [Conference supplement, p. 27](https://proceedings.neurips.cc/paper_files/paper/2020/file/1457c0d6bfcb4967418bfb8ac142f64a-Supplemental.pdf#page=27) | Table H.1 separates MultiRC question accuracy and F1a. Its seed differs from the overlap analysis. |
| [arXiv v4](https://arxiv.org/pdf/2005.14165v4#page=45) | Same accuracy rows in Table C.1 on p. 45. Figure G.15 and Table H.1 appear on pp. 54 and 63. This is a version check of the same work. |
| [SuperGLUE, p. 5](https://arxiv.org/pdf/1905.00537#page=5) and [dataset schema](https://huggingface.co/datasets/aps/super_glue/blob/main/README.md) | The benchmark distinguishes option-level F1a from question-level exact match. Its validation set contains 4,848 option records. |

## Verification

Run `python3 -B evidence/trails/gpt3/check.py` from the repository root. The program checks a fingerprint of the CSV after newline normalization, enumerates all possible correct counts, compares the results with integer bounds and checks the displayed 32-row HTML table. Use `--write` to regenerate the table. The fingerprint detects changes to this transcription only. Inspect the source pages to verify wording and labels.

Assume one unweighted binary outcome per counted example per run. For score s in tenths of a percent and sample size n, include every integer k from 0 to n satisfying |2000k − 2sn| ≤ n. Both rounding endpoints are included. The possible subgroup counts must sum to a possible total count. Winogrande has a zero-sized overlap group with no score. Its contribution to the sum is zero. The screen excludes F1, BLEU, clean share and relative change.

The check finds 93 compatible rates of 95 and 31 compatible rows of 32. In MultiRC, 707 of 953 fits the reported total. No integers fall in the two subgroup intervals [409.293, 409.851] and [297.2375, 297.6325]. Their weighted average using the printed percentages still rounds to the overall 74.2%. A synthetic control also tests the converse failure mode where all rates fit individually but no pair sums to a feasible total.

The interactive examples change one assumption at a time. These invented counts also match the 41% clean share and +1% relative change using the conventional change over the total score. They illustrate non-identifiability and cannot establish how the scores arose. A metric key, run count, overlap assignments and unrounded counts would distinguish explanations. No causal inference about contamination follows from this analysis.
