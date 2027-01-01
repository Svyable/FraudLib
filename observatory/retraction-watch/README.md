# Crossref / Retraction Watch source desk

A pinned snapshot of the Retraction Watch database as stewarded by Crossref,
kept so that FraudLib case records can cross-reference an article's editorial
status against a fixed, reproducible source instead of a drifting live query.

## Pin

- Source: `retraction_watch.csv`, Crossref / Retraction Watch database,
  <https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv>
- Retrieved: 2026-12-31. SHA-256 and URL are pinned in [sources.json](sources.json).
- Counts recomputed from the pinned file by [count.py](count.py) are in
  [counts.json](counts.json): 75,108 records; 66,039 distinct original-paper
  DOIs; by the database's own `RetractionNature` field — Retraction 69,602;
  Expression of concern 3,752; Correction 1,587; Reinstatement 167.
- The upstream file is updated once per working day. A new retrieval is a new
  pin with a new date; this pin is never edited in place.
- Terms: Crossref metadata is freely available to reuse; Crossref requests
  citation of the source. This desk cites it here and in every record that
  cross-references it. (Crossref, "Retraction Watch" documentation and the
  Crossref–Retraction Watch announcement, read 2026-12-31; see
  [COMPARATORS.md](../../COMPARATORS.md).)

## Coverage statement — read before using any count

- The database aims to be comprehensive for **retractions**. Its own user
  guide states that expressions of concern and corrections are **not**
  comprehensive: they are entered mainly as they relate to existing
  retractions, blog posts or high-profile studies, and counts of them "will
  be skewed and should not be considered representative." FraudLib repeats
  that bound wherever it cites the EoC or correction counts above, and never
  computes a rate from them.
- The database's coding has deliberate lumpings, disclosed in its user guide:
  "Withdrawn/Removed" is counted as Retraction; erratum, corrigendum and
  partial retraction are lumped as Correction; an expression of concern is
  any editorial note that is neither. A FraudLib cross-reference preserves
  the database's coding and names it as the database's, not as FraudLib's
  own classification.
- Coverage differs across jurisdictions, journals and years. Presence in
  this snapshot is a fact about a publisher's action. Absence is evidence
  of nothing: a paper with no record here may still carry a notice the
  database has not captured, and a paper recorded here has not been found
  by FraudLib to have committed anything.
- Dates in the source can carry imputation conventions (the guide warns
  that date-based analyses "may have inherent errors"). This desk publishes
  no date-based rates.

## How FraudLib uses this desk

- Case records cross-reference it with the `retraction-watch-record`
  relation kind defined in [EVIDENCE.md](../../EVIDENCE.md), always with
  the retrieval date of the pin actually consulted.
- It is a cross-reference source only. It is never evidence for a
  discrepancy, never a finding, and funding amounts are never attached to
  its records: the database carries no grant field, and a retraction is not
  a financial loss.
- No ranking of institutions, journals or countries is published from this
  desk. The counts above describe the database, not the literature.
