# PubMed update review

[Open the record browser](../../docs/pubmed.html) · [NLM download documentation](https://pubmed.ncbi.nlm.nih.gov/download/) · [NLM editorial links](https://www.nlm.nih.gov/bsd/policy/errata.html) · [NCBI terms](https://www.ncbi.nlm.nih.gov/home/about/policies/)

This is a window of changes, covering all 16 PubMed XML update files 26n1766 through 26n1781 dated 14–28 December 2026 on the [NLM server](https://ftp.ncbi.nlm.nih.gov/pubmed/updatefiles/). Two files share December 18. The snapshot includes older publications revised in this window. It cannot estimate incidence, compare journal performance or be added to prior FraudLib cohorts. To build a complete database use the annual baseline and all subsequent updates in order.

## Reproduce

Run Python 3.11+ at the repository root. Use a new private folder outside the repository. The scanner verifies each gzip against the paired NLM MD5 and records SHA-256. It accepts pre-fetched files and stops on missing files, checksum failures or unexpected record types. The output directory is exclusive. Retain previous versions. Source access depends on NLM keeping this vintage online.

    python3 -B observatory/pubmed/test_scan.py
    python3 -B observatory/pubmed/verify.py
    folder=$(mktemp -d)
    python3 -B observatory/pubmed/scan.py "$folder" 26 1766 1781 --fetch
    gzip -cd docs/pubmed.gz | cmp - "$folder/26-1766-1781/summary.json"

The last command compares the public projection, including fingerprints, with a full replay. For later windows change the series and first and last numbers. Do not sum overlapping windows. No background job is enabled. Only the public projection belongs in docs. The working index contains selected abstract text for local review. Never publish it. Observe the NLM terms and any rights in abstracts.

## Denominators

242,342 article events minus 72,249 replacements and 3,773 in-window removals leave 166,320 distinct PMIDs. Of 14,746 delete instructions, many point outside the window. A deletion removes the current entry if present. Books are excluded (zero book events here). The latest event wins per PMID. This can differ from counting works by DOI. Journal counts use distinct nonempty MedlineTA strings.

5,163 records have a selected editorial role. Publication types and directional CommentsCorrections links are unioned per PMID. Retraction notices, errata and concern notices remain distinct from affected articles. Roles overlap. A link can refer to an older record, lack an identifier or reflect a correction unrelated to the numbers screened. Verify the current publication and later notices before relying on a link. No paper-level arithmetic flag is in the public projection.

## Exact check

148,243 records had a nonempty primary Article/Abstract. In 2,502 records we could test 6,050 literal fraction and percentage pairs. The scanner looks for a/b (p%), a of b (p%) and reversed forms. It accepts comma digit groups, decimal points and middle dots, up to four decimal places. Six additional patterns fell outside the proportion domain. Numeric text need not denote a proportion. A score, calendar interval, subtype, approximation or weighted estimate may look like one.

For percentage units u at scale s = 10^d and integers 0 ≤ a ≤ b with b positive, accept exactly when 2 |100 a s − b u| ≤ b. Both ties are accepted. In 185 records, 210 occurrences were outside this interval. These are raw parser outputs. Some follow truncation, and others have different denominators or meanings. Check the context, analysis population, full text, primary tables and correction history before interpreting a result. Neither arithmetic nor editorial metadata decides intent. The offline tests check the implementation and snapshot. They do not establish authenticity or constitute a Lean proof.

[Annual index and daily replay](ANNUAL.md) · [Look up a PMID](https://svyable.github.io/FraudLib/pubmed-index.html)
