"""Synthetic controls and released pilot row reconciliation."""
import copy
import json
import unittest
from pathlib import Path
from verify_nsf_closeouts import INDEX,digest,summarize,validate

def sample(rank=1,ident=1,classification=None,actions=None,day="2026-12-01"):
    p={"rank":rank,"report_id":ident,"close_date":day,"source_url":f"{INDEX}?selectedReport={ident}&viewReport=true","classifications":classification if classification is not None else ["Grant Fraud"],"actions":actions if actions is not None else ["Unsubstantiated"],"detail_verified":True}
    p["metadata_sha256"]=digest(p)
    return p

def update_digest(row):
    row["metadata_sha256"]=digest({k:v for k,v in row.items() if k!="metadata_sha256"})
    return row

class Controls(unittest.TestCase):
    def test_issue_does_not_imply_finding(self):
        got=summarize([sample()])
        self.assertEqual(got["classifications"]["Grant Fraud"],1)
        self.assertNotIn("Research Misconduct Finding",got["actions"])
        self.assertEqual(got["actions"]["Unsubstantiated"],1)

    def test_multiple_actions_and_missing_not_finding(self):
        rows=[sample(actions=["Questionable Practice","Warning Letter"]),sample(2,2,["Fabrication"],[])]
        got=summarize(rows)
        self.assertEqual(got["rows"],2)
        self.assertEqual(got["missing_action_field"],1)
        self.assertEqual(sum(got["actions"].values()),2)
        self.assertNotIn("Research Misconduct Finding",got["actions"])

    def test_explicit_finding_preserved(self):
        got=summarize([sample(actions=["Research Misconduct Finding"])])
        self.assertEqual(got["actions"]["Research Misconduct Finding"],1)

    def test_unknown_labels_duplicate_rank_or_identity_and_field(self):
        bad=[[sample(actions=["Research Misconduct"])],[sample(actions=["Warning Letter","Warning Letter"])],[sample(),sample(2,1)],[sample(),sample(4,2)],[sample(),sample(2,2,day="2026-12-02")],[update_digest(dict(sample(),person="dummy"))]]
        for rows in bad:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError): summarize(rows)

    def test_payload_digest_and_bad_source_link(self):
        row=sample()
        row["actions"]=[]
        with self.assertRaises(ValueError): summarize([row])
        row=update_digest(dict(sample(),source_url="https://example.invalid/1"))
        with self.assertRaises(ValueError): summarize([row])

    def test_release(self):
        p=Path(__file__).resolve().parents[1]/"observatory"/"nsf-oig-closeouts.json"
        snapshot=json.loads(p.read_text(encoding="utf-8"))
        got=validate(snapshot)
        self.assertEqual(got["rows"],25)
        self.assertEqual(got["missing_action_field"],1)
        self.assertEqual(got["actions"]["Unsubstantiated"],5)
        self.assertEqual(got["actions"]["Questionable Practice"],6)
        self.assertEqual(got["actions"]["Research Misconduct Finding"],1)
        broken=copy.deepcopy(snapshot)
        broken["summary"]["actions"]["Research Misconduct Finding"]=25
        with self.assertRaises(ValueError): validate(broken)

if __name__=="__main__":
    unittest.main()
