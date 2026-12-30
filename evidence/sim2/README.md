# SIM2 · independent geometry comparison

[Compare figures](https://svyable.github.io/FraudLib/sim2/) · [Article](https://doi.org/10.1371/journal.pone.0028837) · [PDF](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0028837&type=printable) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/22174909/)

Lu B, Asara JM, Sanda MG, Arredouani MS (2011), The Role of the Transcription Factor SIM2 in Prostate Cancer, PLOS ONE 6(12), e28837. Figures © 2011 Lu et al., Creative Commons Attribution per publisher. Figures 5 and 6 in docs/sim2 are unmodified PMC JPEGs and exact compressed image streams from publisher PDF objects 24 and 28. Interactive annotations are overlays. Individual image measurements are FraudLib's.

## Scope and reproduction

The earlier ORB/SIFT screen identified a near-complete match. This follow-up uses neither detector. The comparison was selected after seeing that result. It is a computational reproduction by the same research project, with no second laboratory, independent human reviewer or claim of first public discovery.

Run `python3 -B evidence/sim2/replay.py` from the root using Python 3.11+. To start from the PDF, supply a local copy as the sole argument. The command verifies its SHA-256 before extracting the two Flate streams and regenerating the measurement JSON. Inspect changes with git diff. A different PDF revision must be assessed separately. Cross-check using Poppler with `pdfimages -f 6 -l 7 -png paper.pdf /tmp/sim` and compare the RGB bytes of images 000 and 002. Poppler and direct decoding gave 163,527 different channel values and maximum absolute difference 4.

Use the visually identified horizontal bar centers in the script. At each height, take the median red channel across 27 pixels. The bottom two dark horizontal runs within the specified row window mark the bar top and baseline. Compare first rows and their difference at thresholds 80, 100 and 120. The threshold 100 heights appear in the viewer. The 13×12 off-diagonal comparisons reuse the same images and are not independent trials. The rectangle metric covers all RGB channels in 233×136 pixel plot interiors, with zero-based coordinates. No image registration or warping. The page 8 discussion reports differences between conditions, but these two graphics cannot tell us which measurements were intended. A misplaced figure could account for the result.

PMC version 1 sources from the [open data bucket](https://pmc-oa-opendata.s3.amazonaws.com/PMC3235151.1/pone.0028837.g005.jpg), with filenames ending g005.jpg and g006.jpg. SHA-256 values are a8ccf1ad947e46b2b747e6a2c38351883d69979fbd0ca46ee5f167f0ade9e38a and 663864090219376873424b82e7a20c6aa586dca3e2bb7856f4d3b70919c6d6d4.

## Provenance and open questions

29 December 2026. The PLOS release, Europe PMC publication types and original DOI lookup in the Crossref Retraction Watch file (SHA-256 af6c0d02c4ad8cc617ed6445fb385183505ffeba05ca131e8840cfa6aa3bf777) showed no indexed retraction. [Live source receipt](https://github.com/Svyable/FraudLib/actions/runs/52607315091) checks NIH RePORTER and PubMed. Recheck with `python3 evidence/sim2/funding.py`. RePORTER returned zero PMID links. PubMed repeated the article's UO1-CA11391 identifier. U01CA113913 is a candidate based on the [program](https://reporter.nih.gov/project-details/U01CA113913) and partial code. The script reports that program separately and never assigns it to the paper. Acknowledged non-NIH support includes DoD award W81XWH-09-1-0626 and the Prostate Cancer Foundation. No amounts are allocated to a figure.

Preserve this version. Add any publisher update, underlying measurements or documented explanation with its date and scope. This comparison addresses the presentation of results, without a finding about the data, intent or responsibility.
