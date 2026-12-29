# Joining two payment panels

The Lean model counts a payment exactly once under its source dataset and record identifier. It assumes a frozen release, unique keys in each panel and a single nonnegative amount in cents per key. The construction produces another duplicate-free panel and retains the overlap keys. If two rows for one key disagree, stop and resolve the discrepancy before applying the result.

For a valuation W, the theorem proves

    W(merged) + W(shared) = W(left) + W(right)

The sum of the two panels overstates the merged total if and only if there is at least one shared key carrying a strictly positive value. The model proves order independence and invariance under re-import. It does not interpret a payment relationship or assign an amount to a researcher.

The included numerical application assumes the two panel totals and the exact intersection. On that input, 1,029 primary disclosures and 966 trial disclosures share two rows worth USD 13,167.00. The union contains 1,993 rows totaling USD 19,112,521.00. This arithmetic total combines payment categories and recipients. It cannot measure personal compensation or a clinical trial budget. A separate USD 834,137.75 link duplication occurs within the primary panel and is already removed from its input total.

## Verification

Run the following command from the directory containing this module with Lean 4.36.0 on PATH. No Mathlib or Lake project is needed.

```sh
bash verify_payments.sh --fresh
```

The script uses only Init and the installed toolchain. It treats warnings as errors, checks the axiom sets of 15 declarations, then runs standalone and fresh transitive kernel replays. For a faster check omit the final flag.

If both external panel extracts are available in a separate private directory, validate the numerical premises with Python 3.11+.

```sh
python3 verify_panel.py /path/to/private/cms
```

The optional input check verifies unique dataset and record identifier pairs, matching CMS query URLs, the supplied overlap and values, aggregate cents and repeated investigator links. It reads the two files named in panel.log. No personal details are emitted. The Lean kernel checks the conditional implication. Source collection, record identity and link interpretation remain external.
