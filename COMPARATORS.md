# Comparator benchmark — FraudLib against the research-integrity field

Benchmark date: **2026-12-31**. Every comparator fact below was verified on
that date from the comparator's own site or documentation; the source URL is
given with each claim. Anything that could not be verified from the source
itself is labelled **unverified** rather than filled in from third parties.
Vendor performance figures are labelled **vendor claim**. FraudLib's own
column describes the repository as it stood on 2026-12-31 (main at `780fd89`,
open PRs #86/#87/#89/#91–#95 in flight), not its charter.

The point of this document is calibration, not marketing. Where a comparator
is better, it says so and names what FraudLib adopts. Where FraudLib is
ahead, it says so without inflating. Decisions are collected in
[Adopt / reject](#adopt--reject-decisions) and the costed backlog in
[Backlog](#backlog).

## The comparators in one paragraph each

- **PubPeer** (pubpeer.com) — post-publication commenting platform run by the
  PubPeer Foundation. Anyone may discuss any paper with a DOI, PMID or arXiv
  ID; comments are moderated, authors are automatically alerted and hold a
  "permanent right of reply." PubPeer explicitly forbids misconduct
  allegations on the platform and warns that comments "should not be
  automatically equated with allegations of misconduct."
- **Retraction Watch Database, stewarded by Crossref** — a curated database
  of retractions (plus some corrections, expressions of concern and
  reinstatements), acquired by Crossref in September 2023 and made publicly
  available as a daily-updated CSV and through the Crossref REST API.
- **Problematic Paper Screener (PPS)** — Guillaume Cabanac's screening
  platform: cheap textual detectors (tortured phrases, AI-text fingerprints,
  "feet of clay" citations of retracted work, and others) run against the
  Dimensions index; flagged papers are "suspects" for human reassessment,
  explicitly a screening signal, not a finding.
- **Scite** — commercial citation-context index (323M+ articles, 1.7B+
  classified citation statements: supporting / mentioning / contrasting),
  plus Reference Check, which surfaces retraction and correction notices on a
  manuscript's reference list. Paywalled; the classifier is asserted, not
  published.
- **ImageTwin / Proofig** — commercial image-integrity screening. ImageTwin
  indexes 160M+ images (vendor claim) across publisher partnerships and open
  access; Proofig compares within a manuscript and against a 180M+ image
  PubMed-derived database (vendor claim). Both return private flags and
  similarity evidence to paying customers; neither publishes its evidence,
  a false-positive rate, or a verdict — Proofig states this explicitly:
  it "flags all potential duplications without making final judgments."
- **STM Integrity Hub / Clear Skies Papermill Alarm** — publisher-side,
  pre-publication screening. The Hub is a gated, fee-paying environment for
  participating publishers only; its signals and thresholds are private.
  Papermill Alarm scores similarity to known papermill products
  (traffic-light); its vendor also markets "Oversight," an integrity index
  over journals, institutions and funders. No denominators, false-positive
  rates, or reproducible scores are published on the vendor's own site.
- **Sleuth journalism** — Science Integrity Digest (Elisabeth Bik) and For
  Better Science (Leonid Schneider). Self-selected or crowd-sourced cases,
  published with image evidence and analysis, framed by their authors as
  concerns for journals and institutions to investigate — not as findings.
  Bik's own about page tracks her downstream outcomes with the taxonomy
  kept distinct: 1,797 retractions, 295 expressions of concern, 1,321
  corrections contributed to (self-reported, as of August 2026).
- **ORI case summaries** (ori.hhs.gov) — the authority endpoint. Public
  summaries of cases in which administrative actions were imposed on a
  finding of research misconduct (fabrication, falsification or plagiarism,
  proved by preponderance, excluding honest error), naming affected papers
  and PHS grant numbers. The list is explicitly bounded: it includes only
  respondents whose administrative action is currently in force.
- **Downstream alerting** — Zotero warns users about retracted items in
  their own libraries using Retraction Watch data (coverage bound stated by
  Zotero itself: items with a DOI or PMID, "about 3/4 of Retraction Watch
  data"). OpenAlex exposes a boolean `is_retracted` (sourced from
  Retraction Watch, Crossref and PubMed, and deliberately excluding
  reinstated and retract-and-replace works) over a CC0 corpus, refreshed
  from Retraction Watch daily.

## Matrix

Ratings: **strong** / **partial** / **weak** / **unverified**. Each cell is a
summary; the per-comparator notes after the matrix carry the evidence.

| Dimension | FraudLib | PubPeer | RW / Crossref | PPS | Scite | ImageTwin / Proofig | STM Hub / Papermill Alarm | Sleuths | ORI | OpenAlex / Zotero |
|---|---|---|---|---|---|---|---|---|---|---|
| Coverage scale | weak (deep, few) | strong | strong (~75k records) | strong (130M scanned/wk, creator-stated) | strong (323M) | strong (160–180M images, vendor claim) | partial (submissions only, gated) | weak (self-selected) | weak (PHS findings only, by design) | strong |
| Coverage bound stated | **strong** | partial | **strong** | partial | **strong** (44 publishers named) | weak | weak | weak | **strong** | **strong** |
| Identifier discipline | **strong** | strong (DOI/PMID/arXiv) | strong (DOI/PMID) | partial (DOI) | partial | strong (DOI/PMID/PMC on matches) | unverified | weak | strong (papers + grants) | strong |
| Status taxonomy | **strong** | **strong** | strong (with disclosed lumpings) | strong (signal ≠ finding, by design) | strong (citation axis ≠ editorial axis) | strong (flag ≠ verdict) | weak (no public taxonomy) | partial (framing varies) | **strong** (sharpest) | partial (binary flag; notice list distinguishes types) |
| Evidence published & reproducible | **strong** | partial (must cite public sources; not reviewed) | partial (curated coding, linked to notice) | partial (fingerprints shown; needs Dimensions) | weak (classifier asserted) | weak (private) | weak (private) | partial (images shown; no uniform standard) | partial (summary only; file not published) | weak (flag asserted; curation overrides) |
| Denominators & uncertainty | **strong** | partial (warns order ≠ cause) | partial (warns EoC/correction counts unrepresentative) | weak (no precision stated) | weak (counts, no accuracy) | weak (80–90% internal claim, no denominator) | weak (none) | weak | n/a (standard stated instead) | partial (no error rate; denominator trap documented) |
| Correction & exoneration | partial → improved by this PR | weak (threads never cleared) | **strong** (Reinstatement is a first-class value) | unverified | unverified | partial (legitimate reuse excludable in private report; no public record) | unverified | unverified | **strong** (expired actions leave the list; no-finding cases never listed) | **strong** (reinstatement excluded from flag by construction) |
| Funding-exposure linkage | **strong** | weak (none) | weak (no grant field) | unverified | partial (grants as paid dataset) | weak (none) | unverified | weak | **strong** (grant numbers named) | partial (funder data separate from flag) |
| Openness | **strong** (public repo, CC0 data, no API) | partial (extensions/plugin; API terms unverified) | **strong** (CSV + API, citation requested) | partial (public list; bulk/API unverified) | weak (paywalled) | weak (paid; Proofig has individual tiers) | weak (publishers only, fees) | partial (public, no bulk) | partial (public summaries, no bulk stated) | **strong** (CC0, full download) |
| Due process | weak → specced in backlog | **strong** (alert + permanent right of reply) | weak (submission channel, no appeal stated) | unverified | unverified | unverified (internal review only) | unverified | partial (contact route; legal exposure noted) | **strong** (response/hearing in process) | weak (curation route only) |
| Update latency | weak (manual snapshots) | partial (moderation up to a week) | **strong** (every working day) | partial (weekly combing, creator-stated) | unverified | partial (continuous DB, vendor claim) | unverified | weak (irregular) | weak (post-closure only, by design) | **strong** (next-day from RW) |

## Where FraudLib trails — plainly

1. **Scale and latency.** Retraction Watch adds records every working day
   and OpenAlex reflects them the next day; FraudLib's records are manual
   and few. FraudLib will not close this gap by hand, and should not try:
   the adoptable part is the *plumbing* (see decision 1), not the headcount.
2. **Due process.** PubPeer alerts authors automatically and guarantees a
   permanent right of reply; FraudLib has no author-response mechanism at
   all. Its current mitigation is discipline (no verdicts, no naming beyond
   the published record, facilitation of independent review) — that is a
   posture, not a process. This is FraudLib's largest structural gap.
3. **Exoneration visibility.** Retraction Watch codes Reinstatement as a
   first-class value and OpenAlex's flag excludes reinstated works by
   construction; a cleared item is *visibly* cleared. FraudLib's
   "Corrected / superseded" state preserves history but, before this PR,
   nothing required a resolution to be displayed as prominently as the
   flag. (Fixed at the schema level by this PR; site rendering is backlog.)
4. **Cheap breadth.** PPS screens 130M papers a week with textual
   fingerprints that cost almost nothing per paper. FraudLib's screens are
   deep and narrow (999 pinned records at the measurement desk, of which
   140 yielded a parseable numerical block). The detectors are adoptable;
   the discipline that keeps their output at "Proposed" is the price.
5. **Cross-paper image scope.** The commercial tools compare against
   160–180M-image databases; FraudLib's panel comparisons are pairwise
   within a stated scan universe, and its case records already say the
   scan universe and selection procedure bound the claim. FraudLib should
   keep stating that bound — and should not imply database-scale coverage
   it does not have.

## Where FraudLib leads — without inflating

1. **Reproducibility of the evidence itself.** Case records ship the input
   receipts (SHA-256-pinned sources), the checker, and the expected output,
   and the snapshot layer refuses to render a number that cannot be
   recomputed from the pinned snapshot (a perturbed value fails the check).
   No comparator above publishes its per-record evidence in rerunnable
   form; the commercial tools' evidence is private by design, and Scite's
   and OpenAlex's labels are asserted aggregations.
2. **Status discipline.** FraudLib's evidence states separate
   "inconsistent under assumptions" from any question of intent, reserve
   findings to authorities, and — after this PR — keep expression of
   concern, correction, retraction, reinstatement and authority finding as
   distinct cross-referenced statuses rather than a single "flagged" axis.
   PubPeer and PPS share this discipline in their own framings; the
   publisher-side tools and risk indexes do not publish one.
3. **The denominator rule.** Rates are published only with their
   denominator, population and exclusions attached (e.g. the measurement
   desk's 1,000 → 999 → 140 funnel is printed on the page). Retraction
   Watch's own warning that its EoC/correction counts are unrepresentative
   is the same instinct; the risk-score vendors publish rankings with no
   denominator at all, which FraudLib will not do.
4. **The mechanism layer.** The Lean core proves the audit mechanisms
   themselves (allocation, false-alarm limits, identification bounds) with
   standard-only axiom audits — a layer no comparator attempts. Its value
   is bounded and stated: Lean validates the encoded statement, not the
   truth of the input data.

## Adopt / reject decisions

1. **ADOPTED (this PR) — Crossref / Retraction Watch as a pinned
   cross-reference desk.** `observatory/retraction-watch/` pins the
   2026-12-31 snapshot (75,108 records; SHA-256 in its `sources.json`) with
   an honest coverage statement, including the database's own warning that
   its EoC and correction counts are not comprehensive. Case records gain
   governed cross-reference relations (`pubpeer-thread`, `crossref-update`,
   `retraction-watch-record`, `authority-finding`) in EVIDENCE.md.
   Cost: one retrieval per refresh. Gate: none — the data is openly
   reusable with citation requested, and citation is given.
2. **ADOPTED (this PR) — expression of concern as a distinct status, and
   reinstatement with equal prominence.** EVIDENCE.md now defines the
   editorial cross-reference statuses separately from evidence states, and
   requires a resolution in the authors' favour to be recorded as visibly
   as the original flag. Modelled on Retraction Watch's `RetractionNature`
   values and PubPeer's notice counts, which also keep EoC distinct.
3. **ADOPTED (this PR) — report provenance kinds.** EVIDENCE.md now
   requires every intake to carry one of: owner scan, community report
   (PubPeer threads and sleuth publications — allegations, recorded as
   provenance, never evidence), or authority record. This formalises what
   the December case records already did in prose.
4. **SPECCED, not built — author right-of-reply intake (from PubPeer).**
   A standing, documented route by which an author response is attached to
   a record verbatim and dated, with the same preservation rules as
   corrections. Blocked on an owner decision about the channel (a public
   repository issue/discussion route vs an email route) and on the
   no-external-contact rule: FraudLib would receive responses, never
   solicit them, under this design. See backlog B1.
5. **SPECCED, not built — PPS-style textual detectors as a Proposed-only
   intake screen.** Tortured-phrase and AI-fingerprint checks are cheap
   enough to run over the measurement desk's pinned corpora. Their output
   may create "Proposed" records and nothing else; promotion requires the
   usual independent reproduction. See backlog B2.
6. **REJECTED — risk scores and institution/journal rankings**
   (Papermill Alarm / Oversight pattern). Scores with no published
   denominator, false-positive rate or reproducible method are exactly
   what FraudLib's evidence standard exists to refuse. No ranking of
   institutions by raw counts is published, from any source, including
   the desk adopted in decision 1.
7. **REJECTED — dependence on commercial image tools or Scite labels as
   evidence.** Their outputs are private or asserted, their accuracy
   figures are internal vendor claims without denominators, and a
   FraudLib record must be rerunnable by its reader. Their flags may
   arrive as community reports (provenance kind 2) like anyone else's.
8. **NOTED — downstream alerting is not FraudLib's layer.** Zotero and
   OpenAlex already carry retraction status to readers, daily, from the
   same source adopted in decision 1. FraudLib's contribution is the
   evidence layer beneath such flags, not another alerting surface.

## Backlog

| # | Item | Why | Cost | Gate |
|---|---|---|---|---|
| B1 | Author right-of-reply intake: response attached verbatim to a record, dated, preserved | Closes the due-process gap PubPeer handles best | Small build; ongoing moderation duty | Owner decision on channel; receive-only under the no-external-contact rule |
| B2 | PPS-style textual detector pilot (tortured phrases, AI fingerprints, feet-of-clay) over a pinned corpus | Cheapest breadth available; PPS's own counts show the yield | One desk build + calibration review | Calibration at 50 records before scaling, per CALIBRATION.md; output capped at "Proposed" |
| B3 | Scheduled re-pin of the Retraction Watch desk with a diff summary (new/changed statuses for cross-referenced DOIs only) | Converts a one-off pin into daily-fresh editorial status for existing records | One scheduled job + diff script | Owner approval of the schedule; diffs attach as new dated cross-references, never edits |
| B4 | Render editorial cross-references and resolutions on record pages | A schema rule nobody can see does not clear anyone | One site PR | This PR's schema landing first |
| B5 | OpenAlex `is_retracted` cross-check desk for the atlas cohorts | Independent second source for the same status, CC0, daily | One desk pin, same pattern as decision 1 | None beyond the pin discipline; disagreements recorded, never silently resolved |
| B6 | PubPeer presence check automation for case DOIs | Currently manual; case records repeatedly note "could not be checked directly" (403s) | Unknown | Blocked: no official feed/API terms verified as of 2026-12-31; manual dated checks remain the practice until one exists |

## Sources (all read 2026-12-31)

PubPeer: pubpeer.com/about, /guidelines, /faq, /statistics, /extensions.
Crossref / Retraction Watch: crossref.org/documentation/retrieve-metadata/retraction-watch;
crossref.org/blog/news-crossref-and-retraction-watch;
crossref.org/blog/retraction-watch-retractions-now-in-the-crossref-api;
retractionwatch.com/retraction-watch-database-user-guide.
PPS: arXiv:2210.04895 and the creators' 2025 *The Conversation* account
(the live PPS site returned HTTP 403 to this review; its current detector
list, flag counts, bulk/API terms and cleared-marking are **unverified**).
Scite: scite.ai, scite.ai/coverage, docs.scite.ai/pricing-and-plans,
scite.ai/blog/how-do-i-use-the-scite-reference-check.
ImageTwin: imagetwin.ai/product, /image-duplication-detection,
/image-plagiarism-detection. Proofig: proofig.com/image-duplication-detection,
proofig.com/help (FAQ). STM: stm-assoc.org Integrity Hub and Papermill
Checker pages. Clear Skies: clear-skies.co.uk/about, /solutions (traffic-light
definition verified only via STM's integration page, not the vendor's own).
Science Integrity Digest: scienceintegritydigest.com/about. For Better
Science: forbetterscience.com/about. ORI: ori.hhs.gov/content/case_summary,
ori.hhs.gov/definition-research-misconduct. Zotero: zotero.org/blog/2019/06.
OpenAlex: docs.openalex.org/api-entities/works/work-object,
help.openalex.org/access/sync.
