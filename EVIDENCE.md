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

## Verification

Lean validates the encoded statement, not the truth of the input data. Labels distinguish proposed, compiled, independent target replay, exact-head CI and external adoption. A proof of existence is not evidence that a particular observation occurred. Never substitute matching summaries for provenance.
