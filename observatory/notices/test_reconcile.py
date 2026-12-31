import json
from pathlib import Path
import unittest
from reconcile import audit, direction, dual_doi, kind, overlay


class TestReconciliation(unittest.TestCase):
    def setUp(self):
        self.db = {"1": dict(doi="10.5555/one", RetractionOf=["2"], notice=True),
                   "2": dict(doi="10.5555/two", RetractionIn=["1"], notice=False, retracted=True,
                             CommentIn=["3", "4"]),
                   "3": dict(CommentOn=["2"]), "4": dict(CommentOn=["2"])}
        self.row = ["9", "1", "2", "10.5555/one", "10.5555/two"]
        self.data = dict(records=self.db, rw=[self.row], findings=["3", "4"], notice_ids=["1"],
                         total=1, total_retractions=1, notice_count=1)

    def test_direction(self):
        self.assertEqual(direction("1", "2", self.db), "opposed")
        self.assertEqual(direction("2", "1", self.db), "aligned")
        self.assertEqual(direction("1", "1", self.db), "hold")
        self.db["1"]["RetractionIn"] = ["2"]
        self.db["2"]["RetractionOf"] = ["1"]
        self.assertEqual(direction("1", "2", self.db), "cycle")
        self.assertEqual(audit(self.data)[0]["opposed"], 0)

    def test_missing(self):
        self.db["2"]["RetractionIn"] = []
        self.assertEqual(direction("1", "2", self.db), "hold")
        self.assertEqual(kind(dict(notice=False, RetractionOf=[])), "notice")
        self.assertEqual(kind(dict(notice=False, retracted=False, ErratumIn=[])), "correction")
        self.assertFalse(dual_doi(["9", "1", "2", "", ""], self.db))

    def test_dedup(self):
        summary, pairs, works = audit(self.data)
        self.assertEqual(len(works), 1)
        self.assertEqual(summary["comment_edges"], 2)
        self.assertEqual(summary["opposed"], 1)
        self.db["2"]["CommentIn"] = ["3"]
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_review(self):
        pairs = audit(self.data)[1]
        item = dict(rw_id="9", snapshot=self.row[1:], notice="1", evidence="https://example.org")
        self.assertEqual(overlay(pairs, [item])[0]["article"], "2")
        self.assertEqual(overlay(pairs, [{**item, "notice": "2"}])[0]["article"], "1")
        for bad in [[item, item], [{**item, "snapshot": []}], [{**item, "notice": "0"}]]:
            with self.assertRaises(ValueError):
                overlay(pairs, bad)
        self.assertEqual(self.row[1], "1")

    def test_projection(self):
        data = json.loads(Path(__file__).with_name("summary.json").read_text())
        self.assertEqual(sum(data["target_types"].values()), data["distinct_targets"])
        self.assertEqual(data["article_candidates"] + data["target_types"]["notice"],
                         data["distinct_targets"])
        self.assertLessEqual(data["two_distinct_dois"], data["opposed"])
        self.assertLessEqual(data["cycles"] + data["opposed"], data["catalog_retractions_screened"])
        self.assertLessEqual(data["retraction_with_reverse"], data["target_types"]["retraction"])


if __name__ == "__main__":
    unittest.main()
