# Private review after a proof merge

The public repository only produces a reproducible proof receipt. It has no mail
credentials, private queue, outgoing webhook URL or ability to authorize mail.
A separate private operator can subscribe to merged PRs, check receipts and release
an individually approved draft. Running CI alone never alerts a third party.
Forks get only the receipt. Never put case material, inbox IDs, approvals, names,
allegations or recipient lists in this repository, issues, comments or Actions.

## What the receipt covers

After all three proof jobs succeed, the read-only job records `FL-REPLAY-V1`,
the exact revision, a SHA-256 digest over the files listed in receipt.py and six
eligible closed theorems. These are the [dispersion examples](../observatory/followup/).
The preceding Lean job checks the axioms and runs fresh kernel replay. The Python
inventory checks wiring and fingerprints source bytes. Its output alone cannot
authenticate CI, a source, an institution, a grant relationship or intent.
A rerun of unchanged proofs produces the same digest with a different revision
when a merge creates a new commit. A change to proof inputs requires fresh review.
Adding a new theorem requires explicit audit, fresh replay and an update of the
private allowlist. No statistical screen, funding projection or linkage suffices.

## Review before merge

1. Confirm the current original publication or registry version, exact locator,
   units, rounding, population, denominators, and the match to every encoded input.
   Preserve the source capture and its digest privately. Have a second reviewer
   independently reproduce the result. Check corrections, retractions, author
   explanations and other plausible models, including missing data or standard
   errors. Hold unresolved, corrected or misidentified cases.
2. Document why the office has jurisdiction. For a multinational study, establish
   the particular U.S. award's support for this work or the institution's role in
   it. Do not infer it from citizenship, coauthorship, an affiliation, a CMS payment
   or an associated grant total. Verify each office on its own official website.
3. Prepare a separate, plain-text, single-recipient draft per authorized route.
   Use subject `FraudLib <ticket>` with a random 32-character lowercase hex ticket.
   Keep a stable ticket per matter and destination across revisions. No attachments,
   CC, BCC, personal contacts or patient data. Include exact public source links,
   dates, table and rows, arithmetic, assumptions, independent check, proof permalink
   at the PR head, limitations, correction search, verified U.S. role and a request
   for assessment. Avoid attributing fault or quantifying losses. Request a secure
   channel if more information is needed.
4. Review that exact draft and authorize once in private. A separate unsent
   plain-text control draft addressed only to the mailbox owner has subject
   `FraudLib release PR N` (replace N with the PR number) and a single JSON
   object. One control per destination. Only the owner or an assistant acting on
   their explicit approval of the exact draft may stage a control. Never send the
   control. Delete it to cancel. An edit of the outgoing draft changes its
   [message ID](https://developers.google.com/workspace/gmail/api/guides/drafts)
   and invalidates consent. Close the editor before approving.

The control uses these string fields. See the synthetic [tests](test_release.py)
for a fixture. Never use a fixture to authorize delivery.

| Fields | Meaning |
| --- | --- |
| pr, head, receipt | Decimal PR number, full PR head SHA, 64-hex digest from its green receipt |
| draft_id, message_id, ticket | Saved outbound Gmail draft ID, immutable current message ID, random ticket |
| expires | UTC YYYY-MM-DDTHH:MMZ, maximum 72 hours ahead |
| recipient, office_page | One lowercase official mailbox and independently verified HTTPS contact page |
| route, nexus, theorem | See below. Use the full name printed by CI for a case |
| review | Exact sentence in ATTEST in release.py after completing every check |

| Route | Nexus | Scope |
| --- | --- | --- |
| ori | phs-award | [HHS ORI](https://ori.hhs.gov/handling-allegations), verified PHS support, specific theorem |
| rio | us-institution | Verified U.S. research integrity office where the work occurred, specific theorem. Manually review government domains or external intake portals. |
| director | aggregate | [NIH Executive Secretariat](https://execsec.od.nih.gov/WhatWeDo), theorem field `methods`, aggregate methods correspondence only. No case allegations. |

Select a competent intake office. Avoid duplicate filings. Use [NIH guidance](https://grants.nih.gov/policy-and-compliance/policy-topics/research-misconduct/reporting-concern)
for reporting questions. Do not route funding fraud allegations to a scientific
office solely on an arithmetic flag. Keep financial, safety and other specialist
reports in their appropriate channels.

## Merge and private checks

Use the GitHub merged-PR event. Authenticate the repository, main branch, PR,
head and merge SHA. Require successful proof and evidence workflows for the PR
head and the exact main push. Match the receipt log lines, including revision,
digest and theorem. Hold on a newer main tip, changed source, expired consent,
missing evidence, ambiguity, a duplicate ticket or a failed check.

For an offline check, run `python3 -B referrals/release.py` with a JSON object on
stdin containing `approval`, `draft` and `event` as in the tests. Use a trusted
pinned copy outside CI. The draft uses mailbox metadata. Each CI entry uses
the exact SHA, trigger, digest and job conclusions, with `evidence` the entire
evidence workflow conclusion. The checker validates supplied values, so fetch
them from authenticated services. Domain matching cannot establish office identity.

Immediately before sending, re-read the approval and mailbox envelope, current
message ID, main tip and prior sent mail. Release only the original reviewed
draft once. A check and Gmail send are separate operations. Avoid concurrent
edits or operators. If a result is uncertain, reconcile Sent manually and never
retry automatically. Keep receipts privately. If evidence changes after delivery,
prepare a separately reviewed correction for the same office.

Run the offline suite from the root with `python3 -B -m unittest discover -s referrals -v`.
