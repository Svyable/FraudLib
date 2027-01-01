# Evidence standard

Every claim records an exact input version, defined population and denominator, units, assumptions (including rounding), executable check or formal statement, verification status, and possible alternative explanations. Keep the original record immutable; attach corrections to a new version.

| State | Meaning |
|---|---|
| Proposed | Question, source lead, or unverified implementation. |
| Reproduced computation | Independent arithmetic/scripts reproduce the specified output. |
| Kernel-verified implication | Pinned Lean statement, exact hypotheses, standard-only axiom audit, independent replay. |
| Compatible | At least one mathematical input satisfies the report under the stated assumptions. Not authentication. |
| Inconsistent under assumptions | No mathematical input satisfies those constraints. Not a finding of intent. |
| Missing context | Required source/assumption absent; not scored as inconsistency or compatibility. |
| Corrected / superseded | Preserve earlier observation and correction provenance. |

The U.S. Office of Research Integrity distinguishes fabrication, falsification and plagiarism from honest error and disagreement ([definition](https://ori.hhs.gov/definition-research-misconduct)). FraudLib uses this distinction as a methodological boundary, not legal advice or an adjudication protocol.

## Publication

Only synthetic fixtures in the library by default. Published-source checks must include an exact public source and scope, avoid identifiable data and allegations, and separate numerical observations from contextual explanations. No auto-public naming, targeting, verdicts, scoring individuals, or claims about safety/effectiveness from audit flags. For sensitive questions, facilitate a fair, qualified independent review rather than public accusations.

When a published paper is examined on the site, its entry must give the exact figure or table, what the check saw, ordinary explanations, the records that would settle the question, any correction or notice, whether the authors were asked, and a route to reply. Identify the paper by DOI and leave author names out. The entries and their status are on the [corrections page](https://svyable.github.io/FraudLib/corrections.html#status).

## Verification

Lean validates the encoded statement, not the truth of the input data. Labels distinguish proposed, compiled, independent target replay, exact-head CI and external adoption. A proof of existence is not evidence that a particular observation occurred. Never substitute matching summaries for provenance.

## Editorial status cross-references (not evidence)

A record may cross-reference the editorial status of its article at the publisher, in Crossref, or in the Crossref / Retraction Watch database, as of a stated retrieval date. These are facts about what a publisher or authority did, recorded with their own provenance. They are never inputs to the record's evidence state above, and a record's state never changes because a cross-reference was added.

| Cross-referenced status | Meaning |
|---|---|
| None located | No correction, expression of concern, retraction or reinstatement was located in the named sources on the retrieval date. Absence in one source is not absence everywhere. |
| Correction | The publisher issued a correction, erratum or corrigendum. |
| Expression of concern | The publisher issued an expression of concern. This is its own status: it is never folded into correction or retraction, and it is not a finding about the article. |
| Retraction | The publisher retracted the article (including withdrawal/removal where the source codes it as retraction). A retraction notice is a publisher action, not a FraudLib finding, and implies nothing by itself about any individual's conduct. |
| Reinstatement | A retraction was reversed and the article restored. Recorded with the same prominence as the retraction it reverses. |
| Authority finding | A documented outcome by the U.S. Office of Research Integrity or the responsible institution. Only this status is a finding, and it is the authority's finding, not FraudLib's. |

Rules:

- Every cross-reference carries its source, its retrieval date and its own verification label, separately from the record's evidence verification.
- A later status is attached as a new dated cross-reference. The earlier cross-reference is preserved, never edited away.
- Where a cross-referenced process resolves in the authors' favour — a reinstatement, or an authority process closing without a finding where the source states that outcome — the resolution is recorded as visibly as the original flag. A record that cannot show its own clearance is incomplete.
- Cross-references live in a case record's `links.json` using only these relation kinds: `pubpeer-thread`, `crossref-update`, `retraction-watch-record`, `authority-finding`. Each such edge requires `source` (a URL) and `verification` (what was checked, and when). No other relation kind may carry an editorial status.

## Report provenance

Every intake carries exactly one provenance kind, recorded in the record's intake section. The kind bounds what the report can ever become without new evidence.

| Provenance kind | Meaning |
|---|---|
| Owner scan | The observatory's own screening or measurement, with its method and corpus stated. |
| Community report | A PubPeer thread, a sleuth publication, or another public report by a third party. A community report is an allegation: it is provenance for why a record exists, never evidence for what the record concludes, and never a finding. |
| Authority record | A publisher notice, an ORI case summary, or a documented institutional outcome. The notice or outcome is a fact about the authority's action; FraudLib does not re-adjudicate it. |

A discrepancy first seen in a community report keeps that provenance even after FraudLib independently reproduces the underlying computation; the reproduction is FraudLib's evidence, the report remains the provenance.
