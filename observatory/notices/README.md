# Federal notices and article identity

A journal notice can itself be cited, corrected or withdrawn. A federal finding
can cite a source of comparison material. Neither relationship licenses assigning
that finding to a paper, everyone named on it or their institutions.

## Historical v1: two distinct checks, 29 December 2026

* **Federal Register references.** A [Europe PMC](https://europepmc.org/RestfulWebService)
  MED search for research misconduct in Federal Register supplied the input IDs.
  We used [NLM XML](https://www.nlm.nih.gov/bsd/policy/errata.html) to retain two
  exact findings titles in the journal, excluding policy records and correction
  titles. These are 166 bibliographic records, not a census of cases. Of those,
  97 point to other records. All 356 distinct CommentOn pairs have a matching
  CommentIn. Deduplicating leaves 340 targets. Set aside 18 notices and errata,
  even if they lack the linked PMID. This leaves 322 candidates, not necessarily
  the subjects of a finding. Cross-check the exact action and amendments in
  [GovInfo](https://www.govinfo.gov/app/collection/FR) before interpreting one.
* **Catalog direction.** We compared 35,100 distinct PubMed retraction notice
  PMIDs from queries covering publication dates in 1800–2026 with 75,022 rows of
  [Retraction Watch via Crossref](https://gitlab.com/crossref/retraction-watch-data/-/commit/8dba7893f97ff393b4920bb56395bc2cc54d3306).
  Across all row types, 590 unique original-paper PMIDs were in that notice set.
  We screened the 574 matching rows of type Retraction. In 31 the two PubMed
  records point reciprocally in the opposite direction. For 23 of those, both
  distinct DOI values also match the two PMIDs. Another three pairs are cycles,
  with both directions present. Hold all 34. The residual rows may include
  ambiguous or missing identifiers. No default reversal or clearance is sound.

The [aggregate snapshot](summary.json) partitions the 322 into 1 retracted and
republished, 229 retraction, 5 concern, 45 correction and 42 without a selected
link, in that priority order. The underlying links can overlap. Of the 229,
226 have a reciprocal numeric notice link. Thirteen lack an exact original PMID
or DOI match among the catalog's retraction rows. A miss may reflect different
keys, timing or coverage. The two checks overlap and must not be added.
No rate here measures misconduct.

## V2 preview: publication role is not editorial status

The historical snapshot and its figures above are frozen v1. The former compact
projection omitted the reverse concern link, both corrected-republication links,
the reverse retracted-republication link and several publication types. This
can place an editorial notice itself among candidate articles. The new capture
sets taxonomy_version=2, preserves primary publication types, all ten directional
editorial fields, and raw selected relation/target observations. Missing or invalid
numeric targets are counted separately; observed relation type is not a verified
pair. Raw response files remain private and unchanged.

The classification follows NLM's [editorial linkage policy](https://www.nlm.nih.gov/bsd/policy/errata.html)
and [RefType documentation](https://dtd.nlm.nih.gov/ncbi/pubmed/doc/out/250101/att-RefType-c.html).
Forward action evidence supports the original role; reverse links distinguish
notices from replacements. Retraction Notice, Published Erratum, and Expression
of Concern support the notice role; Corrected and Republished Article supports
replacement only. The latter type alone cannot distinguish corrected from
retracted republication. Those are separate original-side action categories.
A notice's own action evidence is not inherited from what it refers to. Multiple
role candidates are held, because a notice or replacement may itself receive an
editorial action. No selected role evidence is uncertain, never clearance.

V2 permits only single original-role evidence in the candidate table (not
necessarily the subject of a government finding). The aggregate records role
counts once per target and overlapping action-evidence counts, plus frozen-v1
label → v2 role transitions, missing-target counts and role holds. Both endpoints
of quarantined catalog pairs are held; a conflict cannot be removed merely by
reversing the pair. The input SHA-256 binds the privately replayed projection.
A publication type or link is metadata evidence, not proof of misconduct,
completed investigation, or the outcome of a requested editorial action.

The [synthetic methodology demo](../../docs/notice-roles.html) is generated
exclusively from 18 fabricated XML fixtures. It is not a real cohort or an
estimate of how many historical candidates would change. The actual archived
cohort cannot be safely reclassified from v1 compact records alone: missing
fields could be unobserved rather than absent. Reproject original private XML,
if independently authorized and available, or perform a separately authorized
fresh capture; never relabel old compact data as v2. This child draft does not
update any real cohort, production record, or release.

## Replay privately

Use Python 3.11+ and requests for collection. From the repository root, put
PRIVATE outside the checkout and use a fresh directory on every new capture.

    python3 -B observatory/notices/capture.py "$PRIVATE/capture"
    python3 -B observatory/notices/reconcile.py "$PRIVATE/capture/input.json" "$PRIVATE/review"
    python3 -B -m unittest discover -s observatory/notices -v

The collector splits oversized ESearch queries by year, requires complete EFetch
batches, checks the catalog hash and rejects changing duplicate observations.
Raw responses can include personal information. Never publish the capture,
review files, or a join to a list of people. ESearch dates and live indexes
can change. Keep the identifier projection and its hash for offline replay.
CI checks synthetic examples and summary arithmetic only.

The private links file uses exact identifiers. It is a review queue. A catalog
match is not evidence of a correct role. The quarantine file covers explicit
direction conflicts and cycles. The overlay requires an externally reviewed
journal notice for each pair, a full unchanged snapshot and distinct matching
DOIs. Pass the file as an optional third argument to reconcile.py. Each entry
contains rw_id, snapshot [original PMID, notice PMID, original DOI, notice DOI]
in catalog order, notice (the verified notice PMID) and evidence (the HTTPS
source). Preserve the old version. A reviewer must authenticate the source.
No code here modifies the raw catalog, downstream scores or referral rules.
Crossref relations sourced from Retraction Watch are not an independent vote.

Credit to The Center For Scientific Integrity, the parent organization of
Retraction Watch, and Crossref for the [Retraction Watch database](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/).
See [NCBI terms](https://www.ncbi.nlm.nih.gov/home/about/policies/).
