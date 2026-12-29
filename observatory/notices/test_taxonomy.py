"""Synthetic tests only; no network, external records or personal data."""
import unittest
from xml.etree import ElementTree as ET
from capture import compact, merge_records
from demo import fixture, synthetic, render
from taxonomy import VERSION, FAMILIES, aggregate, classify
from reconcile import audit, direction, overlay, kind


class TaxonomyTests(unittest.TestCase):
    def test_all_directional_families(self):
        for forward, backward, action, back_role in FAMILIES:
            with self.subTest(forward=forward):
                a = classify(fixture(refs=[(forward, "123")]))
                b = classify(fixture(refs=[(backward, "123")]))
                self.assertEqual(a["role"], "original")
                self.assertEqual(set(a["editorial_action_evidence"]), {action})
                self.assertEqual(b["role"], back_role)
                self.assertEqual(b["editorial_action_evidence"], {})

    def test_type_only_and_unknown(self):
        for pt in ("Published Erratum", "Expression of Concern", "Retraction Notice"):
            result = classify(fixture(types=[pt]))
            self.assertEqual(result["role"], "notice")
            self.assertEqual(result["editorial_action_evidence"], {})
        replacement = classify(fixture(types=["Corrected and Republished Article"]))
        self.assertEqual(replacement["role"], "replacement")
        self.assertEqual(replacement["editorial_action_evidence"], {})
        self.assertEqual(classify(fixture(types=["Retracted Publication"]))["role"], "original")
        self.assertEqual(classify(fixture(types=["Journal Article"]))["role"], "uncertain")
        self.assertFalse(classify(fixture(types=None))["publication_types_observed"])

    def test_missing_invalid_and_conflicting(self):
        r = fixture(refs=[("ExpressionOfConcernFor", None), ("ExpressionOfConcernFor", "bad")])
        self.assertEqual(r["ExpressionOfConcernFor"], [])
        self.assertEqual(r["relation_observations"], [["ExpressionOfConcernFor", None],
                                                       ["ExpressionOfConcernFor", "bad"]])
        result = classify(r)
        self.assertEqual(result["role"], "notice")
        self.assertEqual(result["relation_evidence"]["ExpressionOfConcernFor"],
                         dict(valid_targets=0, missing_or_invalid=2))
        self.assertEqual(result["editorial_action_evidence"], {})
        both = fixture(types=["Retraction Notice"], refs=[("ErratumIn", "123")])
        result = classify(both)
        self.assertEqual(result["role"], "uncertain")
        self.assertEqual(result["reason"], "multiple_roles")
        self.assertEqual(set(result["role_evidence"]), {"original","notice"})
        self.assertEqual(set(result["editorial_action_evidence"]), {"correction"})
        rep = fixture(refs=[("CorrectedandRepublishedIn", "123"), ("RetractedandRepublishedFrom", "124")])
        self.assertEqual(classify(rep)["role"], "uncertain")

    def test_primary_scope(self):
        record = ET.fromstring("""<PubmedArticle><MedlineCitation><Article>
            <PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>
            </Article></MedlineCitation><PubmedData>
            <ArticleIdList><ArticleId IdType="doi">10.5555/main</ArticleId></ArticleIdList>
            <ReferenceList><PublicationType>Retraction Notice</PublicationType>
            <CommentsCorrections RefType="RetractionOf"><PMID>456</PMID></CommentsCorrections>
            </ReferenceList></PubmedData></PubmedArticle>""")
        r = compact(record)
        self.assertEqual(r["doi"], "10.5555/main")
        self.assertEqual(r["publication_types"], ["Journal Article"])
        self.assertEqual(classify(r)["role"], "uncertain")
        self.assertNotIn("RetractionOf",r)

    def test_role_gate_and_overlay_quarantine(self):
        db = {"1": fixture(types=["Retraction Notice"], refs=[("RetractionOf", "2")]),
              "2": fixture(types=["Retracted Publication"], refs=[("RetractionIn", "1")]),
              "3": fixture(types=["Published Erratum"]),
              "4": fixture(types=["Corrected and Republished Article"]),
              "5": fixture(types=None),
              "9": fixture()}
        for p in ("1","2","3","4","5"):
            db[p]["CommentIn"] = ["9"]
        db["9"]["CommentOn"] = ["1","2","3","4","5"]
        db["1"]["doi"] = "10.5555/notice"
        db["2"]["doi"] = "10.5555/original"
        row = ["8", "1", "2", db["1"]["doi"], db["2"]["doi"]]
        data = dict(records=db, rw=[row], findings=["9"], notice_ids=["1"],
                    total=1, total_retractions=1, notice_count=1, taxonomy_version=VERSION)
        summary, pairs, work = audit(data)
        self.assertEqual(summary["target_types"], {"notice":2,"original":1,"replacement":1,"uncertain":1})
        self.assertEqual([a[0] for a in work], ["2"])
        self.assertEqual(pairs[0][5], "opposed")
        self.assertEqual(direction("2","1",db,taxonomy_version=VERSION), "aligned")
        self.assertEqual(summary["retraction_with_reverse"], 1)
        self.assertEqual(sum(x["records"] for x in summary["role_transitions"]),5)
        db["1"]["ErratumIn"] = ["7"]  # notice itself corrected: role conflict
        self.assertEqual(direction("1","2",db,taxonomy_version=VERSION), "role_hold")
        summary,pairs,work = audit(data)
        self.assertEqual(summary["role_holds"],1)
        self.assertEqual(summary["retraction_with_reverse"],0)
        self.assertTrue(work[0][-1])
        with self.assertRaises(ValueError):
            overlay(pairs,[dict(rw_id="8",snapshot=row[1:],notice="1",evidence="https://example.org")])
        self.assertEqual(direction("1","2",db), "opposed")  # frozen v1
        # Independent aligned pair is not accidentally held by the endpoint rule.
        db["6"] = fixture(types=["Retracted Publication"], refs=[("RetractionIn","7")])
        db["7"] = fixture(types=["Retraction Notice"], refs=[("RetractionOf","6")])
        db["6"]["doi"] = "10.5555/unrelated"
        db["7"]["doi"] = "10.5555/unrelated-notice"
        db["6"]["CommentIn"] = ["9"]
        db["9"]["CommentOn"].append("6")
        data["rw"].append(["10","6","7",db["6"]["doi"],db["7"]["doi"]])
        data["total"] = data["total_retractions"] = 2
        summary, pairs, work = audit(data)
        by_pmid = {a[0]: a for a in work}
        self.assertTrue(by_pmid["2"][-1])
        self.assertFalse(by_pmid["6"][-1])
        self.assertEqual(by_pmid["6"][4], "7")
        self.assertEqual(direction("6","7",db,taxonomy_version=VERSION), "aligned")

    def test_schema_and_drift_guards(self):
        old = dict(records={"9": {}}, findings=["9"], taxonomy_version=VERSION)
        with self.assertRaisesRegex(ValueError, "reproject preserved XML"):
            audit(old)
        db = {"1": fixture()}
        merge_records(db, {"1": fixture()})
        with self.assertRaisesRegex(ValueError, "record drift"):
            merge_records(db, {"1": fixture(types=["Published Erratum"])})

    def test_synthetic_aggregate_and_historical_classifier(self):
        rows = synthetic()
        summary = aggregate(rows)
        self.assertEqual(summary["records"],18)
        self.assertEqual(sum(summary["roles"].values()),18)
        self.assertEqual(summary["missing_or_invalid_target_observations"],2)
        self.assertEqual(summary["records_without_observed_type_list"],1)
        self.assertEqual(kind(fixture(types=["Published Erratum"])), "no_selected_link")
        html = render()
        self.assertIn("18 fabricated records",html)
        self.assertIn("SYNTHETIC DEMONSTRATION",html)
        self.assertNotIn("99999999",html)


if __name__ == "__main__":
    unittest.main()
