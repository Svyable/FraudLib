"""Independent expected-count and mutation controls; no live queries."""
import copy,json,unittest
from pathlib import Path
from verify_ori_fr_cohort import analyze,verify,sha

class CohortTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((Path(__file__).resolve().parents[1]/"observatory"/"ori-fr-2023-cohort.json").read_text(encoding="utf-8"))
    def test_reconciliation(self):
        r=verify(self.data)
        self.assertEqual((r["originals"],r["retraction_notices"],r["unique_original_notice_events"]),(12,12,12))
        self.assertEqual((r["federal_notice_records"],r["federal_notice_original_association_edges"],r["reciprocal_federal_comment_links"]),(2,24,48))
        self.assertEqual((r["raw_update_rows"],r["publisher_rows"],r["retraction_watch_rows"],r["duplicate_same_source_type_date_rows"]),(32,20,12,8))
        self.assertEqual(r["unique_update_source_type_date_rows"],24)
        self.assertEqual(r["concern_events"],1)
    def test_wrong_original_and_reversed_roles_rejected(self):
        d=copy.deepcopy(self.data);d["rows"][0]["publisher_metadata"]["update_to"][0]["target_doi"]="10.0000/wrong"
        with self.assertRaises(ValueError): analyze(d)
        d=copy.deepcopy(self.data);d["rows"][0]["original"]["types"]=["Retraction Notice"]
        with self.assertRaises(ValueError): analyze(d)
    def test_missing_reciprocal_rejected(self):
        d=copy.deepcopy(self.data);d["rows"][0]["notice"]["links"]=[]
        with self.assertRaises(ValueError): analyze(d)
    def test_duplicate_pmid_and_collapsed_authority_rejected(self):
        d=copy.deepcopy(self.data);d["rows"][1]["notice"]["pmid"]=d["rows"][0]["notice"]["pmid"]
        with self.assertRaises(ValueError): analyze(d)
        d=copy.deepcopy(self.data);d["federal_register"][1]["pmid"]=d["federal_register"][0]["pmid"]
        with self.assertRaises(ValueError): analyze(d)
    def test_exact_duplicate_updates_are_not_new_event(self):
        d=copy.deepcopy(self.data)
        d["rows"][0]["publisher_metadata"]["update_to"].append(copy.deepcopy(d["rows"][0]["publisher_metadata"]["update_to"][0]))
        self.assertEqual(analyze(d)["unique_original_notice_events"],12)
        self.assertEqual(analyze(d)["raw_update_rows"],33)
        self.assertEqual(analyze(d)["duplicate_same_source_type_date_rows"],9)
        with self.assertRaises(ValueError): verify(d)

if __name__=="__main__": unittest.main()
