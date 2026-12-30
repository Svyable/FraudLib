# The correction record

This release is a 29 December 2026 checkpoint. Run from the repository root at the release commit, before any daily network restoration.

    python3 -B observatory/recovery/build.py
    node --check docs/recovery.js
    python3 scripts/mobile_site_test.py docs
    bash observatory/recovery/verify.sh

Serve docs over HTTP. Pages generates recovery.json from tracked seeds. Download the file for input SHA-256 values, source versions, the paper and action identifiers, missing counts and daily increments. The source updates in the [rolling graph](../ingest) are separate. Archive the Git commit with any citation. Refresh only by reviewing the regenerated cohort, thresholds and tests together. The [source network](../ingest/README.md) documents licenses, attribution, upstream failures and retention. A failed fetch cannot certify an empty cohort.

## What the release can answer

* [PubMed changes](../pubmed) comprise 166,320 records across 16 updates. Reverse notice-side edges and collapse exact paper PMID, notice PMID and action triples. Of 5,362 complete observations, 3,430 survive deduplication. Another 159 lack a target. Among 470 retraction, 2,667 correction and 293 concern triples, respectively 70, 9 and 22 match both PMIDs and action in Crossref / Retraction Watch revision 8dba7893f97ff393b4920bb56395bc2cc54d3306. SQL INTERSECT checks the set. Match yield cannot estimate recall. The sources can rely on the same editorial notice.
* Among 75,022 rows, require one concern and one retraction for an original DOI. Require dates through 28 December 2026, no unknown-date reason, no reverse order and no conflicting nonempty paper PMIDs. Same-day events count as zero days. SQL independently checks every duration against Python dates. The median moves from 273 to 299 days under complete PMID matching. Pairing conditions select on observed outcomes. No unresolved-paper survival curve or causal inference follows. Daily curves use action dates, including historical metadata as recorded. Dates can be erroneous. 63 of 167 reinstatement rows pass date filters, but none support paired retraction-to-reinstatement timing. Do not infer no prior retraction.
* [Medicine](../global) uses affiliation codes, overlapping education groups and publication years. The map uses the first city per code from the public-domain IANA tzdb 2026c zone.tab in zones.tsv. No location is assigned to XK. Article volume orders coverage. [Credits](../../docs/credits.json) count attributed records by role. 4,268 work links minus 2,784 distinct work IDs gives 1,484 repeat links. Actual reuse, reviewer hours and exonerations remain unmeasured.
* PREDIMED is a hand-selected comparison. Compare Results in PubMed 23432189 and 29897866 with notice 29897867. Both totals are 96 + 83 + 109 = 288. Subtract published adjusted estimates in hundredths. No patient-level replication, independent fraud assessment or reconstructed protocol. The registration link comes from the replacement abstract. No protected full text is redistributed.

## Calibration at 50 and 100

Before expanding judgments, review the first 50 then 100 distinct triples in lexicographic identifier order separately for each action, recording source retrieval failures, common-source dependence, redirects, reciprocal links, reviewer minutes and disagreements. Freeze the list and have a second reader independently verify document scope. Track reversals, exonerations and reuse with dated receipts. This is an audit queue, not a probability sample. Neither checkpoint has completed two-reader review. Suppress quality ranks until denominators and missing outcomes are defensible.

Prioritize [NLM replacement links](https://www.nlm.nih.gov/bsd/policy/errata.html) from versioned baseline plus ordered updates, then registration histories and protocol versions for paired trials. [ORI active actions](https://ori.hhs.gov/content/case_summary) exclude expired periods. Use [Federal Register documents](../../evidence/actions) for historical scope and preserve amendments. Avoid inference from shared authors, grant stems or affiliation strings. A grant application need not have been funded. No change to [referral gates](../../referrals).

## Verification economics

The existing [LibLib bridge](../../bridge/network) checks award allocation. This separate Std module follows the repository's integer proof workflow. For two unresolved lists with s shared, a and b exclusive records and k unit-cost slots, the maximum reduction in summed count-interval widths is min(s,k) + min(s+a+b,k). A shared check resolves both statuses by assumption. Greedily take shared items, then the first exclusive pool and then the second. Exclusive-first can sacrifice n units for n slots. The release exhausts 1,750 small frames. The exposure theorem permits freely divisible integer totals. Fixed award amounts can prevent intermediate overlaps. The bounds are deterministic identification intervals, not statistical confidence intervals.

## Follow-up from all eligible concern starts

The day-window analysis uses the same pinned 75,022-row Crossref / Retraction Watch projection as the timing panel. The cutoff is the calendar date 2026-12-28 UTC. Day zero and the last day count. The clock measures recorded editorial dates. It cannot measure how long an investigation took.

Of 3,751 concern rows, exclude 29 missing a paper DOI, 356 from 43 multi-concern DOIs and 17 remaining unusable dates, in that order. Retain 3,349 distinct single starts. Among these, 1,663 have a unique usable retraction, 1,635 have no DOI-linked retraction and 51 remain indeterminate (44 unusable dates, four reverse order and three multiple candidates). The check requires identical pair sets to the separate SQL interval implementation. No publication text, case classification or person-level inference is added.

| Days | Full window | Linked by deadline | Ambiguous within full cohort | Observed including short windows | Indeterminate including short windows |
|---:|---:|---:|---:|---:|---:|
|90|3348|510|51|510|52|
|180|3341|651|51|653|57|
|365|3323|952|50|960|68|
|730|3238|1383|50|1413|131|
|1095|2900|1488|42|1582|397|
|1825|2161|1274|36|1657|841|

Complete calendar windows include ambiguous endpoints in the denominator. The headline is the observed linked share. The second calculation keeps all eligible starts. For h days let H be observed hits and U the union of ambiguous outcomes and short windows without a hit. Then the range is H/N through (H+U)/N if the other indexed outcomes are fixed and each unknown can independently fall on either side. This applies the count completion result in Recovery.lean. The model does not bound source omissions or future revisions. Absent DOI links are treated as no recorded event through the cutoff. A paper may have another editorial outcome. Changing the horizon changes the calendar mix. Avoid interpreting the sequence as a survival curve.

The optional PMID restriction selects 2,108 starts with paper PMIDs. Missing end PMIDs count as uncertain for DOI-matched candidates. At 365 days, 486 of 2,084 full windows have a confirmed link under this rule. The difference mixes selection and matching. The two cohorts are not exchangeable.

The independent check read the gzip projection directly, verified the gzip checksum, grouped original DOIs in JavaScript and subtracted UTC calendar timestamps. The Python release builder uses date arithmetic and checks all twelve frames. The downloadable cohort identifies the cutoff, revision, horizon, filters and each contributing source row. All exclusions remain in recovery.json. Use the source identifiers to check the documents before interpreting a link.
