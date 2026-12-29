#!/usr/bin/env python3
"""Verify two source-bound reporting-label cases, never misconduct."""
import argparse, hashlib, json, re
from datetime import date
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=json.loads((HERE/"followup-fields.json").read_text())
RX=D["rxponder"]; C=D["calgb"]
def raw(path,sha,n=None):
    x=Path(path).read_bytes()
    assert hashlib.sha256(x).hexdigest()==sha
    if n is not None: assert len(x)==n
    return json.loads(x)
def study(j): return j["protocolSection"]["identificationModule"]["nctId"]
def outcomes(j): return j["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"]
def rx_check(j):
    assert study(j)==RX["id"]
    p=outcomes(j)[0]; assert p["title"]==RX["primary_title"]
    m=re.search(r"(\d+) in the chemo and endocrine arm, and (\d+) in the endocrine alone arm",p["populationDescription"])
    assert m and dict(zip(("chemo","endocrine"),map(int,m.groups())))==RX["historical_and_current_withdrawals"]
    counts=next(n for n in p["denoms"] if n["units"]=="Participants")["counts"]
    a={x["groupId"]:int(x["value"]) for x in counts}
    assert {"chemo":a["OG000"],"endocrine":a["OG001"]}==RX["historical_and_current_analyzed"]
    assert j["protocolSection"]["statusModule"]["resultsFirstPostDateStruct"]["date"]==RX["first_results_posted"]
def strings(v):
    if isinstance(v,str): yield v
    elif isinstance(v,dict):
        for x in v.values(): yield from strings(x)
    elif isinstance(v,list):
        for x in v: yield from strings(x)
def second_check(j):
    assert study(j)==C["id"]
    assert j["protocolSection"]["statusModule"]["lastUpdatePostDateStruct"]["date"]==C["last_update"]
    p,s=outcomes(j)[0],outcomes(j)[C["secondary_index"]]
    assert p["title"]==C["primary_title"] and s["title"]==C["secondary_title"]
    assert s["timeFrame"]==C["registry_time_frame"]
    assert re.search(r"with 5 years of celecoxib",s["description"],re.I)
    assert re.search(r"alive after 3 years",s["description"],re.I)
    assert "3 years of celecoxib" in p["description"]
    assert {g["id"]:g["title"] for g in s["groups"]}==C["groups"]
    g=next(g for g in s["groups"] if g["id"]=="OG001")
    assert g["description"].count("Celecoxib was administered daily for 3 years")==2
    validate={v["groupId"]:{k:v[k] for k in ("value","lowerLimit","upperLimit")} for v in s["classes"][0]["categories"][0]["measurements"]}
    assert validate==C["os_values"]
    assert {v["groupId"]:v["value"] for v in p["classes"][0]["categories"][0]["measurements"]}==C["dfs_values"]
    assert not s.get("analyses")
    assert C["registry_grant"] in [x["id"] for x in j["protocolSection"]["identificationModule"].get("secondaryIdInfos",[])]
def main():
    p=argparse.ArgumentParser()
    for opt in ("archive","current","second"): p.add_argument("--"+opt)
    a=p.parse_args()
    assert (date.fromisoformat(D["observed_date"])-date.fromisoformat(RX["archived_capture_utc"][:10])).days==RX["days_between_dated_observations"]==695
    assert 2511-RX["historical_and_current_withdrawals"]["chemo"]-RX["historical_and_current_analyzed"]["chemo"]==14
    assert 2507-RX["historical_and_current_withdrawals"]["endocrine"]-RX["historical_and_current_analyzed"]["endocrine"]==-14
    assert C["registry_os_description_horizon_years"]==C["article_treatment_years"]!=C["article_os_horizon_years"]==C["registry_os_description_treatment_years"]
    if a.archive:
        j=raw(a.archive,RX["archived_raw_sha256"],RX["archived_raw_bytes"])
        st=j["protocolSection"]["statusModule"]["lastUpdatePostDateStruct"]
        assert (st["date"],st["type"])==(RX["archived_record_update"],RX["archived_record_update_type"])
        rx_check(j); print("PASS dated archived registry exact bytes")
    if a.current:
        j=raw(a.current,RX["current_raw_sha256"]);rx_check(j)
        assert sum(bool(re.search(r"10 in the chemo and endocrine arm, and 24 in the endocrine alone arm",v)) for v in strings(j))==RX["current_repeated_label_count"]
        print("PASS current registry exact bytes and sole phrase occurrence")
    if a.second:
        second_check(raw(a.second,C["raw_sha256"],C["raw_bytes"]));print("PASS second registry exact bytes and inconsistent time labels; published rate receipts agree")
    print("PASS projection: two observations 695 days apart; timing-label discrepancy, not a finding of fraud")
if __name__=="__main__": main()
