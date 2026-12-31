# SPDX-License-Identifier: 0BSD
"""Offline tests. All network calls are replaced with synthetic public metadata."""
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import links, replay
else:
    import links, replay


def paper(pmid, *refs):
    rows = "".join(f'<CommentsCorrections RefType="{kind}"><PMID>{target}</PMID>'
                   '</CommentsCorrections>' for kind, target in refs)
    return (f'<PubmedArticle><MedlineCitation><PMID>{pmid}</PMID>'
            f'<Article><ArticleTitle>Never project me</ArticleTitle></Article>'
            f'<CommentsCorrectionsList>{rows}</CommentsCorrectionsList>'
            '</MedlineCitation></PubmedArticle>')


def response(*rows):
    return ("<PubmedArticleSet>" + "".join(rows) + "</PubmedArticleSet>").encode()


class LinkChecks(unittest.TestCase):
    pair = ("1", "2", "Retraction")
    key = "1/2/Retraction"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.window = Path(folder.name) / "window.gz"
        data = {
            "sources": [{"file": f"pubmed26n{i}.xml.gz"} for i in range(1766, 1782)],
            "notices": [
                ["1", "", "", ["retracted"], [["retracted", "2"]]],
                ["3", "", "", ["corrected"], [["corrected", "4"]]],
                ["4", "", "", ["erratum"], [["erratum", "3"]]],
                ["5", "", "", ["concern"], [["concern", ""]]],
                ["6", "", "", ["concern_notice"], [["concern_notice", "5"]]],
            ],
        }
        self.window.write_bytes(gzip.compress(json.dumps(data).encode()))
        fake = patch.object(links, "_fetch", side_effect=AssertionError("unexpected request"))
        self.fetch = fake.start()
        self.addCleanup(fake.stop)

    def test_window_positive_only(self):
        triples = [self.pair, self.pair, ("3", "4", "Correction"), ("5", "6", "Expression of concern"),
                   ("2", "1", "Retraction"), ("4", "3", "Retraction"), ("5", "8", "Correction"),
                   ("1", "1", "Retraction"), ("1", "2", "Reinstatement"),
                   ("1", "2&", "Retraction"), ("01", "2", "Correction"), (None, "2", "Correction")]
        out = links.check(triples, self.window)
        self.assertEqual(out["eligible"], 6)
        self.assertEqual({key: row["directions"] for key, row in out["checks"].items()},
                         {self.key: 1, "3/4/Correction": 3, "5/6/Expression of concern": 2})
        for row in out["checks"].values():
            self.assertEqual(row["source"], "window")
            self.assertEqual(row["date"], "2026-12-28")
            self.assertEqual(row["sha256"], hashlib.sha256(self.window.read_bytes()).hexdigest())
        self.fetch.assert_not_called()

    def test_live_exact_type_direction_and_complete_zero(self):
        triples = [self.pair, ("3", "4", "Correction"), ("5", "6", "Expression of concern"),
                   ("7", "8", "Retraction")]
        raw = response(paper(2, ("RetractionOf", 1)), paper(1, ("RetractionIn", 2)),
                       paper(3, ("ErratumIn", 4)), paper(4, ("ErratumFor", 9)),
                       paper(5), paper(6, ("ExpressionOfConcernFor", 5)),
                       paper(7, ("ErratumIn", 8)), paper(8, ("RetractionIn", 7)))
        self.fetch.side_effect = [raw]
        out = links.check(triples, self.window, live=True)
        self.assertEqual(out["pending"], 0)
        self.assertEqual(out["refreshed"], 4)
        for triple, bits in zip(triples, [3, 1, 2, 0]):
            row = out["checks"]["/".join(triple)]
            self.assertEqual(row["directions"], bits)
            self.assertEqual(row["source"], "efetch")
            self.assertEqual(row["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertNotIn("Never project", json.dumps(out))
        again = links.check(triples, self.window, out, live=True)
        self.assertEqual(again["checks"], out["checks"])
        self.assertEqual(again["attempted"], 0)

    def test_duplicate_missing_and_failures_do_not_erase_prior(self):
        old = str(dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=31))
        prev = {"schema": 1, "checks": {self.key: dict(source="efetch", date=old,
                                                        directions=3, sha256="a"*64)}}
        for raw in (response(paper(1), paper(1), paper(2)), response(paper(2)),
                    response(paper(1), paper(2), paper(22)), b"<error/>", b"<",
                    TimeoutError("Do not expose private details")):
            self.fetch.side_effect = [raw]
            out = links.check([self.pair], self.window, prev, live=True)
            self.assertEqual(out["checks"], prev["checks"])
            self.assertEqual(out["failed"], 1)
            self.assertTrue(out["warnings"])
            self.assertNotIn("private details", json.dumps(out))
            self.assertEqual(links.check([self.pair], self.window, out, live=True)["attempted"], 0)

    def test_partial_batch_and_no_fabricated_negatives(self):
        triples = [self.pair, ("7", "8", "Correction"), ("7", "9", "Retraction")]
        self.fetch.side_effect = [response(paper(1), paper(7), paper(8))]
        out = links.check(triples, self.window, live=True)
        self.assertEqual(out["failed"], 2)
        self.assertEqual(out["checks"][self.key]["source"], "window")
        self.assertEqual(out["checks"]["7/8/Correction"]["directions"], 0)
        self.assertNotIn("7/9/Retraction", out["checks"])
        self.fetch.assert_called_once_with(["1", "2", "7", "8", "9"])

    def test_oldest_attempt_then_caller_priority(self):
        self.fetch.side_effect = lambda ids: response(*(paper(i) for i in ids))
        now = dt.datetime.now(dt.timezone.utc).date()
        triples = [(str(i), str(i+1), "Correction") for i in [10, 12, 14, 16]]
        previous = {"schema": 1, "checks": {
            "/".join(t): dict(source="efetch", directions=1, sha256="a"*64,
                              date=str(now - dt.timedelta(days=age)))
            for t, age in zip(triples, [35, 40, 40])}}
        links.check(triples, self.window, previous, live=True)
        self.fetch.assert_called_once_with(["16", "17", "12", "13", "14", "15", "10", "11"])

    def test_versions_do_not_count_as_retractions(self):
        self.fetch.side_effect = [response(paper(1, ("UpdateIn", 2)), paper(2, ("UpdateOf", 1)))]
        result = links.check([self.pair], self.window, live=True)
        row = result["checks"][self.key]
        self.assertEqual(row["directions"], 0)
        self.assertEqual(row["other"], ["UpdateIn"])
        self.assertEqual(links.check([self.pair], self.window, result)["checks"][self.key], row)
        self.assertFalse(links.other_links({"1": {("UpdateIn", "2")}, "2": set()}, self.pair))

    def test_pubmed_identifiers(self):
        data = response(paper(1).replace('</PubmedArticle>', '<PubmedData><ArticleIdList>'
            '<ArticleId IdType="doi">10.1234/ABC</ArticleId><ArticleId IdType="pii">abc</ArticleId>'
            '</ArticleIdList></PubmedData></PubmedArticle>'), paper(2))
        self.fetch.side_effect = [data]
        result = links.check([self.pair], self.window, live=True)
        self.assertEqual(result['checks'][self.key]['dois'], [['10.1234/abc'], []])
        again = links.check([self.pair], self.window, result)
        self.assertEqual(result['checks'], again['checks'])

    def test_independent_replay(self):
        raw = response(paper(1, ("UpdateIn", 2)), paper(2, ("UpdateOf", 1)))
        batch = dict(ids=['1','2'], sha256=hashlib.sha256(raw).hexdigest(),
                     pairs=[['1', '2', 'Retraction', ['UpdateIn'], ['UpdateOf'], [], []]])
        with patch.object(replay, '_fetch', return_value=raw):
            out = replay.replay({'batches':[batch]})
            self.assertEqual(out['same directed fields'], 1)
            batch['pairs'][0][-1] = ['10.1234/mismatch']
            self.assertEqual(replay.replay({'batches':[batch]})['changed'], 1)

    def test_receipts(self):
        checks = links.seed(Path(__file__).with_name("relations.json"))["checks"]
        self.assertEqual(len(checks), 861)
        self.assertEqual(sum(v["directions"] == 3 for v in checks.values()), 39)
        self.assertEqual(sum(bool(v.get("other")) and not v["directions"] for v in checks.values()), 480)
        self.assertEqual(checks["38244228/41235429/Correction"]["other"], ["RetractionIn"])

    def test_time_budget_does_not_consume_pending_pairs(self):
        with patch.object(links.time, "monotonic", side_effect=[0, 121]):
            result = links.check([self.pair], self.window, live=True, batches=20)
        self.assertEqual((result["attempted"], result["pending"]), (0, 1))
        self.assertTrue(result["warnings"])
        self.fetch.assert_not_called()

    def test_caps_progress_and_changed_keys(self):
        self.fetch.side_effect = lambda ids: response(*(paper(i) for i in ids))
        triples = [(str(i), str(i+1), "Correction") for i in range(10, 510, 2)]
        first = links.check(triples, self.window, live=True)
        self.assertEqual(self.fetch.call_count, 4)
        self.assertTrue(all(len(call.args[0]) <= 120 for call in self.fetch.call_args_list))
        self.assertEqual(first["pending"], 10)
        self.assertEqual(self.fetch.call_args_list[0].args[0][:2], ["10", "11"])
        second = links.check(triples[::-1], self.window, first, live=True)
        self.assertEqual(second["refreshed"], 10)
        self.assertEqual(second["pending"], 0)
        self.assertEqual(links.check([self.pair], self.window, second)["checks"][self.key]["source"],
                         "window")
        broken = {"schema": 1, "checks": {self.key: {"source": "efetch", "directions": 4}}}
        out = links.check([self.pair], self.window, broken)
        self.assertTrue(out["warnings"])
        self.assertEqual(out["checks"][self.key]["source"], "window")


if __name__ == "__main__":
    unittest.main()
