"""Offline receipt check. Pass --live to compare NIH RePORTER and the lung paper."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request
import xml.etree.ElementTree as ET

data = json.loads(Path(__file__).with_name("awards.json").read_text())
rows = data["projects"]
assert len({r["appl_id"] for r in rows}) == len(rows) == 21
named = {"R01AR070752", "R01DK106394", "R01AG056919"}
assert sum(r["award_amount"] for r in rows if r["core_project_num"] in named) == 6558175
assert sum(r["award_amount"] for r in rows if r["appl_id"] in {8072530, 8451488, 8261897, 8465245}) == 6973444
# Removing two from 20 with eight positives can leave only six through eight.
assert {8-a-b for a in (0, 1) for b in (0, 1)} == {6, 7, 8}
print("Offline checks passed")
if "--live" in sys.argv:
    def query(endpoint, criteria):
        req = urllib.request.Request("https://api.reporter.nih.gov/v2/"+endpoint+"/search",
            json.dumps({"criteria": criteria, "limit": 100}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.load(response)
        assert len(result["results"]) == result["meta"]["total"]
        return result["results"]

    for pmid, links in data["publications"].items():
        assert sorted(query("publications", {"pmids": [int(pmid)]}), key=lambda r: r["applid"]) == links
    live = query("projects", {"appl_ids": [r["appl_id"] for r in rows]})
    assert len(live) == len(rows)
    for row in rows:
        hit = next(x for x in live if x["appl_id"] == row["appl_id"])
        assert all((hit["organization"]["org_name"] if k == "recipient" else hit[k]) == v for k, v in row.items())
    url = "https://pmc-oa-opendata.s3.amazonaws.com/PMC8439062.1/PMC8439062.1.xml"
    raw = urllib.request.urlopen(url, timeout=60).read()
    assert hashlib.sha256(raw).hexdigest() == "48e1109a177f7ba985f4ec6332b5ce8cffe15a98076e5c73936a00f877e26c14"
    text = " ".join("".join(ET.fromstring(raw).itertext()).split())
    assert all(s in text for s in ["10 out of 18 mice", "8 (8/20) lung tissues", "R01-AR070752", "R01AG056919", "R01DK106394"])
    print("Live checks passed")
