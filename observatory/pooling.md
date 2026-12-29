# When should institutions share a bibliographic check?

[Planner](../docs/pooling.html) · [Sampling and query notes](README.md) · [Optimizer](../docs/pooling.js) · [Executable checks](../scripts/pooling.test.cjs)

## Reproduce the cohort

Use the 29 December 2026 projection in docs/observatory-data.gz (SHA-256 a95d4d21e444f038055209a3a96965e5b94739baafa30e3834024a0edcdcae8f). Run the following from the repository root, then open http://localhost:8000/pooling.html.

    node --test scripts/pooling.test.cjs
    python3 -m http.server 8000 --directory docs

Join each school's zero-based works indices to element zero of each work tuple, its OpenAlex ID. Count each institution ID once per work. The selected 1,420 education entities span 110 group codes. Among 4,987 flagged works in the wider Medicine cohort, 2,784 appear in this sample. The remaining 2,203 fall outside this analysis. Of 4,268 links, 1,484 repeat a work ID across institutions. Among 880 shared works, 356 span multiple group codes. A group describes the institution in the sample. It need not describe author nationality, location of research or jurisdiction. Filtering removes all other links before counting.

## Allocation and sensitivity

Assume each link would independently require a check of m minutes. One shared check on a work with d institutions across g codes costs m + s + (g − 1)b minutes, including fixed setup s and additional coordination b per extra code. Its net saving is

    Δ = (d − 1)m − s − (g − 1)b.

Sharing breaks even at m = (s + (g − 1)b)/(d − 1) for d above one. At most K works can be shared. Drop nonpositive gains. Exchanging a selected gain for a larger omitted one increases total savings without using another slot. Thus a descending prefix is optimal and the next positive gain is the value of one more slot. Ties use ascending lexical work ID. The result requires interchangeable slots, additive times and independent tasks. With a staff-minute constraint or fixed costs across works this argument can fail.

At m = 30, s = b = 10 and K = 100, independent checks take 128,040 minutes and coordinated checks take 117,340. The next slot saves 70 minutes. With zero overhead and unlimited capacity the ceiling is 44,520 minutes. These scenarios assume every link needs the same reusable check. Existing sharing, local review rules and correction histories may materially reduce savings. Do not substitute shared lookup for required independent review.

## Field validation protocol

1. Freeze the export before review. Keep the source digest, input assumptions, selected IDs and full eligible frame. Resolve each ID and DOI to the publisher and check whether it identifies a notice, original article, correction or replacement. Record access date and unresolved links.
2. For a pilot, randomly assign eligible works within link-count and code-count strata to shared or independent lookup. Keep all institutions on each work together. Record total minutes including handoffs and rework, completion and blinded agreement with an independent reference review. Keep missing records visible.
3. Compare mean total minutes per assigned work within strata, weighting by eligible work counts. Report completion and agreement alongside time. Check for spillovers from shared staff. Re-estimate parameters on a separate sample before scaling. A workload-selected queue cannot estimate flag prevalence.

An indexed flag is a prompt to inspect source material. No inference about intent, responsibility, financial loss or the validity of a finding follows from this allocation.
