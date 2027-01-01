# Same PDF image under two patient labels

[Kevin Wimer’s audit](https://kevinwimer.com/research-audit/findings/) identified this case.
We independently checked [the article](https://doi.org/10.3390/jcm11082168)
and the archived PMC9029762.1 PDF. The Figure 1 caption assigns 1B and
3B to different patients (sections 3.1.1 and 3.1.3). The published figure
cannot independently illustrate both cases. The source patient, cause,
intent and effect on the study conclusions remain unknown. Check for
corrections before acting on the record.

## Replay with Python 3 and Poppler

From the repository root, use a temporary directory for the PDF.

```sh
folder=$(mktemp -d)
curl -fL https://pmc-oa-opendata.s3.amazonaws.com/PMC9029762.1/PMC9029762.1.pdf -o "$folder/article.pdf"
python3 scripts/pdf_reuse.py "$folder/article.pdf" --receipt evidence/pdf-reuse/PMC9029762.json
python3 -B -m unittest discover -s scripts -p test_pdf_reuse.py
```

The receipt pins the PDF and extracted JPEG bytes by SHA-256.
Each comparison lists two panel labels and whether both object identity
and JPEG equality are expected. Panel labels were checked manually on page 4.
Poppler numbers are zero-based in whole-document extraction order.

| Figure 1 panel | Caption patient | Poppler number | PDF object | Placement center in points from top left |
|---|---|---|---|---|
| 1B | 1 | 18 | 121 0 | 183, 314 |
| 2B | 2 | 6 | 117 0 | 183, 384 |
| 3B | 3 | 12 | 121 0 | 183, 455 |

The 200 × 199 JPEG matches exactly in 1B and 3B. The neighboring 2B
differs from both. The labels, overlays and display scaling can differ.
Of 86 entries, 25 masks and 25 small images were excluded. The remaining
36 placements represent 35 objects. Only one object repeats at this threshold.

## Screen another PDF

Run `python3 scripts/pdf_reuse.py paper.pdf` for a local JSON inventory.
The default minimum is 96 pixels on each side. Use `--min-side 1` to
include small objects such as arrows. The screen groups object number and
generation within one document. Inline images, masks, separately stored
copies and panels flattened into a larger figure are outside this check.
For composite figures see [paired panels](../paired-panels/README.md).

Inspect the rendered locations, overlays, captions, methods and version
history before labeling any conflict. Logos, shared controls, overlapping
draws and disclosed reuse can all repeat legitimately. A match alone
is a review lead. This targeted example provides no prevalence estimate.
