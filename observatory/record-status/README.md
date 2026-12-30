# Source-observation editorial status

The [local desk](https://svyable.github.io/FraudLib/record-status.html) is a synthetic teaching and inspection tool. It does not load real records or transmit user input. There are no names, DOIs, allegations, rankings or referrals.

NISO's [2024 CREC recommended practice](https://www.niso.org/publications/rp-45-2024-crec) recommends consistent editorial-status metadata and its communication to both people and automated processes. FraudLib's model here makes an additional, explicit choice: current assertions are determined by a trusted **observation ordinal** for each individual source-record key, not by a notice's displayed publication date, an ambiguous update timestamp or the sequence of local rows. This is not a claim that CREC mandates this particular algorithm.

## Contract

Each immutable observation records:

- source name and stable source-record identifier, not a person or a normalized publication identifier;
- nonnegative observation ordinal, monotonically assigned by a trusted source-ingestion ledger for that record;
- SHA-256 digest of the archived observation (the browser checks syntax only, not the digest's provenance);
- one canonical assertion tag: correction, retraction, concern, removal, reinstatement, noAssertion, or other.

The resolver retains every input observation for the selected key, selects the greatest ordinal, collects all distinct assertion tags at that cut, and reports unknown, one source assertion, or conflict. Lower ordinals do not override the highest cut. A distinct source or source-record ID remains distinct even if two notices concern the same paper. Missing records never imply clearance, and an explicit `noAssertion` is not an inferred reinstatement. Contradictory highest-cut assertions remain a conflict; there is no severity-based winner. A publisher notice and an index projection may be different evidence for the same underlying editorial act; the existing role/deduplication model is the separate place for reconciling that.

The synthetic fixture shows how a newer observed concern can supersede an older retraction assertion at the **same source-record key**, even with stale duplicates retained. A same-cut contradiction is unresolved. This illustrates a possible metadata change, not any actual notice or verified retraction history.

The model resolves what a source last asserted, not what happened in the world. Neither a missing assertion nor a retraction establishes the presence or absence of research misconduct. This is not an adjudication, safety, clinical or funding decision.

## Reproduce

- `bash observatory/record-status/verify.sh` compiles the Std-only native Lean module, warning-fatal, checks 29 named declarations for standard-only axioms and independently replays the kernel target; it also runs the dependency-free Node control.
- `python3 observatory/record-status/browser.py` exercises the same local browser client at 320, 390 and 1280 px, with Playwright and Chromium installed.
- `FraudLib/EditorialStatus.lean` is the native executable model and proofs of order invariance, stale-append invariance, unknown, same-cut conflict, distinct keys, and preservation of input history. `docs/record-status.mjs` implements that rule independently in JavaScript with strict input validation. JavaScript is not a Lean kernel; the two implementations are checked against independent finite controls, not claimed formally equivalent.

This additive module does not alter existing evidence, publication or institutional records.
