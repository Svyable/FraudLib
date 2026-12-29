"""Section-aware opt-in regression and isolated rollover test; only synthetic records."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

import scan
import ingest


def citation(pid, sections):
    return f"<PubmedArticle><MedlineCitation IndexingMethod='NotIndexed'><PMID>{pid}</PMID><Article><Abstract>" + sections + \
        "</Abstract></Article></MedlineCitation></PubmedArticle>"


def write_xml(folder, name, children):
    p = folder / name
    p.write_bytes(gzip.compress(("<PubmedArticleSet>" + children + "</PubmedArticleSet>").encode()))
    checksum = hashlib.md5(p.read_bytes()).hexdigest()
    (folder / (name + ".md5")).write_text(f"MD5({name})= {checksum}\n")
    return p


FIRST = (
    citation(101, '<AbstractText Label="Same">1/8</AbstractText>'
                  '<AbstractText Label="Same">(20%)</AbstractText>') +
    citation(102, '<AbstractText Label="Empty" />'
                  '<AbstractText Label="Results" NlmCategory="RESULTS">1/<b>8</b>   (20%)</AbstractText>') +
    citation(103, '<AbstractText Label="Results">1 of 8 (12%)</AbstractText>') +
    citation(104, '<AbstractText>20%</AbstractText><AbstractText>(1/8)</AbstractText>') +
    citation(105, '<AbstractText>   </AbstractText>') +
    '<PubmedBookArticle><BookDocument><PMID>111</PMID></BookDocument></PubmedBookArticle>'
)
SECOND = (
    citation(102, '<AbstractText Label="Revised">1/8 (13%)</AbstractText>') +
    citation(106, '<AbstractText>13·1% (1/8)</AbstractText>') +
    '<DeleteCitation><PMID>101</PMID><PMID>999</PMID></DeleteCitation>'
)


class SectionScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.exe = cls.folder / "stream"
        subprocess.run(["g++", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        str(ingest.HERE / "stream.cpp"), "-lexpat", "-lz", "-o", str(cls.exe)], check=True)
        cls.first = write_xml(cls.folder, "pubmed27n0001.xml.gz", FIRST)
        cls.second = write_xml(cls.folder, "pubmed27n0002.xml.gz", SECOND)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_section_boundary_and_provenance(self):
        old = list(scan.events(self.first))
        new = list(scan.events(self.first, section_aware=True))
        self.assertEqual([h[-1] for h in old[0]["hits"]], ["outside"])
        self.assertEqual(old[3]["hits"][0][-1], "outside")
        self.assertEqual(new[0]["hits"], [])
        self.assertEqual(new[3]["hits"], [])
        self.assertEqual(new[1]["hits"], [[2, 0, 1, 8, "20", "outside"]])
        self.assertEqual(new[1]["sections"][1],
                         dict(ordinal=2, label="Results", category="RESULTS", text="1/8 (20%)"))
        self.assertEqual(new[1]["sections"][0]["ordinal"], 1)
        self.assertEqual(new[2]["hits"], [[1, 0, 1, 8, "12", "within"]])
        self.assertFalse(new[4]["abstract"])
        self.assertEqual(new[1]["text"], "")

    def test_cpp_protocol_and_projection(self):
        raw = subprocess.check_output([str(self.exe), "--section-aware", str(self.first)])
        rows = raw.split(b"\n")
        _, _, payload = rows[1].split(b"\t", 2)
        sections = scan.projection_sections(payload)
        self.assertEqual(sections[1],
                         dict(ordinal=2, label="Results", category="RESULTS", text="1/8 (20%)"))
        self.assertEqual(next(scan.extract_sections(sections)), [2, 0, 1, 8, "20", "outside"])
        with self.assertRaises(ValueError):
            ingest.project([rows[1] + b"\n"])
        with self.assertRaises(ValueError):
            scan.projection_sections(b"S2\x1f2\x1e\x1e\x1etext")
        old, old_counts = ingest.project_file(self.exe, self.first)
        new, new_counts = ingest.project_file(self.exe, self.first, section_aware=True)
        self.assertEqual(old_counts["outside"], 3)
        self.assertEqual(new_counts, dict(articles=5, books=1, deletes=0, within=1, outside=1, context=0, markup_context=0))
        self.assertEqual(list(ingest.EVENT.iter_unpack(new)),
                         [(101,3),(102,7),(103,7),(104,3),(105,1),(111,2048)])
        self.assertEqual(list(ingest.EVENT.iter_unpack(old))[0], (101,7))
        second, counts = ingest.project_file(self.exe, self.second, section_aware=True)
        self.assertEqual(counts, dict(articles=2, books=0, deletes=2, within=1, outside=1, context=0, markup_context=0))
        self.assertEqual(list(ingest.EVENT.iter_unpack(second)), [(102,7),(106,7),(101,0),(999,0)])
        broken = self.folder / "truncated.xml.gz"
        broken.write_bytes(self.first.read_bytes()[:-8])
        with self.assertRaises(ValueError):
            ingest.project_file(self.exe, broken, section_aware=True)

    def test_script_boundaries_preserve_evidence(self):
        children = (
            citation(201, '<AbstractText>1/8<sup>2</sup> (12%)</AbstractText>') +
            citation(202, '<AbstractText>12% (1/8<sub>2</sub>)</AbstractText>') +
            citation(203, '<AbstractText><sup>1</sup>2/80 (3%)</AbstractText>') +
            citation(204, '<AbstractText><b>1</b>/<i>8</i> (12%)<sup>1</sup></AbstractText>') +
            citation(205, '<AbstractText>12% (<b>1</b>/<i>8</i>)</AbstractText>') +
            citation(206, '<AbstractText>1/8<sup><b>2</b></sup> (20%)</AbstractText>'
                          '<AbstractText>1/8 (20%)</AbstractText>') +
            citation(207, '<AbstractText>α    1/8<sub>2</sub> (12%)</AbstractText>')
        )
        sample = write_xml(self.folder, "pubmed27n0003.xml.gz", children)
        data, counts = ingest.project_file(self.exe, sample, section_aware=True)
        rows = list(scan.events(sample, section_aware=True))
        self.assertEqual(rows[0]["hits"], [[1,0,1,82,"12","markup_context"]])
        self.assertEqual(rows[0]["sections"][0]["text"], "1/82 (12%)")
        self.assertEqual(rows[0]["sections"][0]["script_spans"], [[3,4]])
        self.assertEqual(rows[1]["hits"][0][-1], "markup_context")
        self.assertEqual(rows[2]["hits"][0][-1], "markup_context")
        self.assertEqual(rows[3]["hits"], [[1,0,1,8,"12","within"]])
        self.assertEqual(rows[4]["hits"], [[1,0,1,8,"12","within"]])
        self.assertEqual([h[-1] for h in rows[5]["hits"]], ["markup_context", "outside"])
        self.assertEqual(rows[6]["hits"], [[1,2,1,82,"12","markup_context"]])
        self.assertEqual(rows[6]["sections"][0]["script_spans"], [[5,6]])
        self.assertEqual(counts, dict(articles=7, books=0, deletes=0, within=2,
                                      outside=1, context=0, markup_context=5))
        self.assertEqual(list(ingest.EVENT.iter_unpack(data)),
                         [(201,3),(202,3),(203,3),(204,7),(205,7),(206,7),(207,3)])
        self.assertEqual(scan.report(rows)["totals"]["tested"], 3)
        self.assertEqual(scan.report(rows)["tests"]["markup_context"], 5)
        raw = subprocess.check_output([str(self.exe), "--section-aware", str(sample)])
        sections = scan.projection_sections(raw.split(b"\n")[0].split(b"\t",2)[2])
        self.assertEqual(sections, rows[0]["sections"])
        with self.assertRaises(ValueError):
            scan.projection_sections(b"S2M\x1f1\x1e\x1e\x1etext\x1d")

    def test_exact_beta_encoding_alias_and_guards(self):
        # NLM preview 26n0009 declares encoding="ascii". The bytes remain
        # unmodified; an XML character reference supplies the middle dot.
        article = citation(107, '<AbstractText>13&#183;1% (1/8)</AbstractText>')
        xml = ('<?xml version="1.0" encoding="ascii"?><PubmedArticleSet>' +
               article + '</PubmedArticleSet>').encode("ascii")
        source = self.folder / "alias.xml.gz"
        source.write_bytes(gzip.compress(xml))
        data, counts = ingest.project_file(self.exe, source, section_aware=True)
        self.assertEqual(counts["outside"], 1)
        self.assertEqual(list(ingest.EVENT.iter_unpack(data)), [(107,7)])
        self.assertEqual(next(scan.events(source, section_aware=True))["hits"],
                         [[1,0,1,8,"13.1","outside"]])
        with self.assertRaises(ValueError):
            ingest.project_file(self.exe, source)
        for bad in (xml.replace(b"&#183;", b"\xc2\xb7"),
                    xml.replace(b'encoding="ascii"', b'encoding="unregistered"'),
                    xml.replace(b"<PubmedArticleSet>", b"<!DOCTYPE PubmedArticleSet "
                                b"[<!ENTITY unused 'x'>]><PubmedArticleSet>")):
            source.write_bytes(gzip.compress(bad))
            with self.assertRaises(ValueError):
                ingest.project_file(self.exe, source, section_aware=True)

    def test_real_window_entrypoint_and_isolation(self):
        # Production flags and records are never modified. Separate 27-series fixture
        # uses the actual CLI and must never share the v1 output directory.
        cli = [sys.executable, "-B", str(ingest.HERE / "scan.py"), str(self.folder), "27", "1", "2"]
        subprocess.run(cli + ["--section-aware"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(cli, check=True, stdout=subprocess.DEVNULL)
        v2 = self.folder / "27-1-2-section-v2"
        v1 = self.folder / "27-1-2"
        summary = json.loads((v2 / "summary.json").read_text())
        legacy = json.loads((v1 / "summary.json").read_text())
        self.assertEqual(summary["screen_format"], 2)
        self.assertNotIn("screen_format", legacy)
        self.assertEqual(summary["tests"], {"within": 2, "outside": 1})
        self.assertEqual(legacy["tests"], {"within": 2, "outside": 2})
        self.assertEqual(summary["sources"][1]["replaced"], 1)
        self.assertEqual(summary["sources"][1]["removed"], 1)
        self.assertEqual(summary["sources"][1]["deletions"], 2)
        self.assertEqual(summary["totals"]["records"], 5)
        with gzip.open(v2 / "private.jsonl.gz", "rt") as stream:
            records = {row["pmid"]: row for row in map(json.loads, stream)}
        self.assertNotIn("101", records)
        self.assertNotIn("999", records)
        self.assertEqual(records["102"]["hits"], [[1,0,1,8,"13","within"]])
        self.assertEqual(records["106"]["sections"][0]["text"], "13·1% (1/8)")
        self.assertEqual(records["104"]["hits"], [])
        self.assertEqual(summary["sources"][0]["sha256"], hashlib.sha256(self.first.read_bytes()).hexdigest())
        with self.assertRaises(FileExistsError):
            scan.run(self.folder, 27, 1, 2, False, section_aware=True)
        with self.assertRaises(ValueError):
            scan.run(self.folder, 27, 1, 2, True, section_aware=True)


if __name__ == "__main__":
    unittest.main()
