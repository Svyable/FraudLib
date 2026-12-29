from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from receipt import ROOT, INPUTS, AUDIT, MODULE, inventory
from release import ATTEST, check, unique

NOW = datetime(2026, 12, 29, tzinfo=timezone.utc)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        digest, names = inventory()
        self.a = dict(pr="17", head="a"*40, receipt=digest, expires="2026-12-30T00:00Z",
                      route="ori", office_page="https://ori.hhs.gov/handling-allegations",
                      recipient="askori@hhs.gov", draft_id="r-123", message_id="abcd",
                      ticket="1"*32, theorem=names[0], nexus="phs-award", review=ATTEST)
        self.d = dict(draft_id="r-123", message_id="abcd", to=[self.a["recipient"]],
                      cc=[], bcc=[], has_attachment=False, subject="FraudLib " + "1"*32)
        jobs = dict.fromkeys(["proof", "pooling", "dispersion", "referral-receipt", "evidence"], "success")
        self.e = dict(repository="Svyable/FraudLib", base="main", pr="17", merged=True,
                      head="a"*40, merge="b"*40, tip="b"*40, sent_match=False, unique_approval=True,
                      head_ci=dict(jobs, sha="a"*40, event="pull_request", receipt=digest),
                      merge_ci=dict(jobs, sha="b"*40, event="push", receipt=digest))

    def reject(self, obj, **changes):
        for key, val in changes.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                old = obj[key]
                obj[key] = val
                try:
                    check(self.a, self.e, self.d, NOW)
                finally:
                    obj[key] = old

    def test_routes(self):
        self.assertTrue(check(self.a, self.e, self.d, NOW))
        self.a.update(route="rio", recipient="rio@example.edu", nexus="us-institution",
                      office_page="https://research.example.edu/integrity")
        self.d["to"] = [self.a["recipient"]]
        self.assertTrue(check(self.a, self.e, self.d, NOW))
        self.reject(self.a, office_page="https://example.edu.evil.org", nexus="phs-award")
        self.a.update(route="director", recipient="nihexecsec@nih.gov", office_page="https://execsec.od.nih.gov/")
        self.d["to"] = [self.a["recipient"]]
        with self.assertRaises(ValueError):
            check(self.a, self.e, self.d, NOW)
        self.a.update(nexus="aggregate", theorem="methods")
        self.assertTrue(check(self.a, self.e, self.d, NOW))

    def test_ci(self):
        self.reject(self.e, base="dev", merged=False, repository="fork/FraudLib", pr="18",
                    head="b"*40, tip="f"*40, sent_match=True, unique_approval=False)
        for stage in ("merge_ci", "head_ci"):
            self.reject(self.e[stage], sha="e"*40, receipt="f"*64, event="workflow_dispatch",
                        proof="failure", dispersion="cancelled", pooling="pending", evidence="skipped",
                        **{"referral-receipt": "neutral"})

    def test_envelope(self):
        self.reject(self.d, draft_id="other", message_id="def0", subject="changed", cc=["other"],
                    bcc=["other"], to=["other"], has_attachment=True)
        self.reject(self.a, expires="2026-12-29T00:00Z", review="yes", theorem="FraudLib.Margins.check",
                    recipient="other@hhs.gov", nexus="us-institution", route="unknown")
        self.reject(self.a, expires="2027-01-02T00:00Z", recipient="a@b.edu\nBcc: a@b.edu")
        with self.assertRaises(ValueError):
            json.loads('{"pr":"6","pr":"7"}', object_pairs_hook=unique)

    def test_proof_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in INPUTS:
                (root/name).parent.mkdir(parents=True, exist_ok=True)
                (root/name).write_bytes((ROOT/name).read_bytes())
            self.assertEqual(inventory(root), inventory())
            with (root/MODULE).open("a") as f:
                f.write("\n")
            self.assertNotEqual(inventory(root), inventory())
            audit = (root/AUDIT).read_text()
            for token in ("#print axioms FraudLib.Dispersion.high₁", "leanchecker --fresh --verbose Dispersion"):
                (root/AUDIT).write_text(audit.replace(token, ""))
                with self.assertRaises(ValueError):
                    inventory(root)
