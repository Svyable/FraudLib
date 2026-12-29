#!/usr/bin/env python3
"""Replay a source-bound count/label consistency check, not a misconduct test."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ARMS = ("chemo", "endocrine")
HERE = Path(__file__).resolve().parent

def compare(eligible, withdrawn, analyzed):
    if any(type(x) is not int or x < 0 for m in (eligible, withdrawn, analyzed) for x in m.values()):
        raise ValueError("counts require nonnegative integers")
    if any(eligible[a] < withdrawn[a] for a in ARMS):
        raise ValueError("withdrawal count exceeds eligible count")
    return {a: eligible[a] - withdrawn[a] - analyzed[a] for a in ARMS}

def verify_raw(path, r, f):
    raw = Path(path).read_bytes()
    assert len(raw) == r["raw_bytes"]
    assert hashlib.sha256(raw).hexdigest() == r["raw_sha256"]
    d = json.loads(raw)
    assert d["protocolSection"]["identificationModule"]["nctId"] == r["id"]
    assert d["protocolSection"]["statusModule"]["lastUpdatePostDateStruct"]["date"] == r["record_last_updated"]
    actual = d["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"][0]
    assert actual["title"] == r["first_outcome_title"]
    prose = actual["populationDescription"]
    assert r["population_description_excerpt"] in prose
    m = re.search(r"(\d+) in the chemo and endocrine arm, and (\d+) in the endocrine alone arm", prose)
    assert m
    assert dict(zip(ARMS, map(int, m.groups()))) == r["withdrawal_prose"]
    flow = d["resultsSection"]["participantFlowModule"]
    fm = next(m for p in flow["periods"] for m in p["milestones"] if m["type"] == "STARTED")
    fg = {a["groupId"]: int(a["numSubjects"]) for a in fm["achievements"]}
    assert {a: fg[r["flow_group_ids"][a]] for a in ARMS} == r["eligible"]
    assert actual["type"] == "PRIMARY"
    denoms = next(x for x in actual["denoms"] if x["units"] == "Participants")
    ng = {a["groupId"]: int(a["value"]) for a in denoms["counts"]}
    assert {a: ng[r["outcome_group_ids"][a]] for a in ARMS} == r["analyzed"]
    assert {g["id"]: g["title"] for g in flow["groups"]} == {"FG000": "Chemo and Endocrine Therapy", "FG001": "Endocrine Therapy Alone"}
    assert {g["id"]: g["title"] for g in actual["groups"]} == {"OG000": "Chemo and Endocrine Therapy", "OG001": "Endocrine Therapy Alone"}
    for cls, key in zip(actual["classes"], ("pre", "post")):
        assert cls["title"] == {"pre":"Premenopausal", "post":"Postmenopausal"}[key]
        measured = {m["groupId"]: m["value"] for m in cls["categories"][0]["measurements"]}
        expected = f["outcomes_match"][key]
        assert measured["OG000"] == expected["survival5yr_percent_chemo"]
        assert measured["OG001"] == expected["survival5yr_percent_endocrine"]
        ana = next(a for a in actual["analyses"] if a["groupDescription"] == "This analysis includes only " + cls["title"].lower() + " participants.")
        assert (ana["paramValue"], [ana["ciLowerLimit"], ana["ciUpperLimit"]], ana["pValue"]) == (expected["hazard_ratio"], expected["ci95"], expected["p"])
    print("PASS exact official raw bytes, both group labels, primary row, two subgroup outcome receipts")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", help="Optional archived exact ClinicalTrials.gov JSON to verify")
    args = p.parse_args()
    f = json.loads((HERE / "source-fields.json").read_text())
    r, a = f["registry"], f["article"]
    if args.raw:
        verify_raw(args.raw, r, f)
    assert a["eligible"] == r["eligible"]
    assert a["analyzed"] == r["analyzed"]
    assert sum(a["withdrawals"].values()) == sum(r["withdrawal_prose"].values()) == 34
    print("Prose-implied count minus reported analyzed count:", compare(r["eligible"], r["withdrawal_prose"], r["analyzed"]))
    assert compare(r["eligible"], r["withdrawal_prose"], r["analyzed"]) == {"chemo":14,"endocrine":-14}
    assert compare(a["eligible"], a["withdrawals"], a["analyzed"]) == {"chemo":0,"endocrine":0}
    # Negative control: correcting the labels removes the discrepancy, even without changing totals.
    swapped = dict(chemo=r["withdrawal_prose"]["endocrine"], endocrine=r["withdrawal_prose"]["chemo"])
    assert swapped == a["withdrawals"]
    assert compare(r["eligible"], swapped, r["analyzed"]) == {"chemo":0,"endocrine":0}
    # Positive control: balanced total errors can hide at the pooled level.
    assert sum(compare(r["eligible"], r["withdrawal_prose"], r["analyzed"]).values()) == 0
    print("PASS arithmetic controls; labels differ, not evidence of misconduct or altered clinical outcomes")

if __name__ == "__main__":
    main()
