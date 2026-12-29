# Contributor ledger

[Public interface](https://svyable.github.io/FraudLib/contributors.html) · [Data](../docs/credits.json)

A credit describes a documented contribution, never evidence of culpability. This is a curated exception for positive, public attribution to the default synthetic-only practice. Never publish investigative queues, unsupported priority claims or private identities. No automatic nomination from a flag or retraction. The names in credits.json were explicitly credited for their work in public sources. Teams retain team credit.

## Changes and corrections

Send a repository pull request with a public source, date, stable work identifier, role, exact contribution and any contradictory or later record. No allegations, private information, emails or unpublished files. A second reviewer should confirm the role, identity, title variants and source. Preserve source history. Use a consistent work ID for a paper, correction and resolution. To supersede credit, append a withdrawal keyed by role, by and work with a reason and source URL. The interface excludes that key in all ranks. Add corrected records with the supported identity or role. Never use an exact name match alone to combine different people.

The unit is a distinct contributor–role–work triple. One work can represent a survey. Tied counts share a rank. There is no total score. Reports, discoveries, independent reproduction, corrections, exoneration, preservation, review and community credit remain separate. An initial survey counts as discovery of observations, not priority over all prior reports. Reproduction here concerns a computational observation, not experimental replication. Closure needs an explicit finding. A negative scan is insufficient. A single multi-work investigation can cover many works.

The 45 selected Frontiers notices were identified through Europe PMC retraction title searches for publisher thanks and auditing-team language. Title grouping strips leading retraction and correction prefixes and normalizes case. Three paired correction records collapse into their corresponding work groups. The rest of the ledger uses separately sourced examples. Source digests, when present, describe downloaded XML or cited repository receipts. The editorial clearance links to the published notice. The sample cannot measure global contributor output.

## Screening

The public paper file contains titles, article and figure identifiers, topics, PMC IDs where available, and processing states only. Eight PLOS title queries covered breast, lung, prostate, colorectal and ovarian cancer, leukemia, glioblastoma and melanoma with western blot in body text. Only research articles are counted. Indexing is independent of any finding. P is pending, S entered the machine screen, U means unavailable in this snapshot. No hit counts, allegations, risk scores or suspect designations are published.

The ORB screen uses up to 300 features per image. It proposes pairs with at least four feature matches at Hamming distance at most 16 via four 16-bit bands, skipping buckets larger than 256. It fits a similarity transform to mutual matches within distance 34 and requires five inliers with at least 110 pixels of hull area on both sides. Overcrowded bins, textureless images, text and composite layouts limit transfer to published figures. The BioFors pair test uses only external duplication test pairs with both images available. Labels match either ordering. Missing images do not count as negative examples. This is a partial pair-classification test, not a segmentation benchmark. The 122 source folders were determined by availability and not randomly sampled.

Run `node --test contributors/test.cjs` from the repository root.
