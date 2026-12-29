"""Offline validator for bounded NSF OIG public catalog metadata.
No network, no PDF parsing, no individual inference.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

INDEX="https://oig.nsf.gov/home/group/investigations/page/case-closeout-memoranda"
ACTIONS={"Administrative Action","Criminal/Civil Action","Monetary Recovery","Questionable Practice","Research Misconduct Finding","Unsubstantiated","Warning Letter"}
CLASSIFICATIONS=["Administrative Financial Violations (PI/PS)","Antarctica","Applicant/Grantee/PI False Certification","COI (NSF)","Embezzlement, Theft, or Diversion of Grant Funds","Fabrication","False Statements","Falsification","Grant Fraud","Merit Review Violation","NSF Employee Misconduct","Plagiarism (Verbatim)","Research Security","Retaliation","SBIR"]

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()

def valid_labels(labels, allowed):
    if not isinstance(labels,list) or not all(isinstance(x,str) and x in allowed for x in labels) or len(set(labels))!=len(labels):
        raise ValueError("invalid, unknown or duplicate source labels")

def summarize(rows):
    seen=set()
    cls=Counter()
    acts=Counter()
    previous=None
    no_action=0
    for pos, row in enumerate(rows,1):
        if set(row)!={"rank","report_id","close_date","source_url","classifications","actions","detail_verified","metadata_sha256"}:
            raise ValueError("unexpected field")
        ident=row["report_id"]
        if type(ident) is not int or ident<=0 or ident in seen or type(row["rank"]) is not int or row["rank"]!=pos:
            raise ValueError("invalid/duplicate report or rank")
        seen.add(ident)
        if row["source_url"]!=f"{INDEX}?selectedReport={ident}&viewReport=true" or row["detail_verified"] is not True:
            raise ValueError("source link or detail verification missing")
        day=row["close_date"]
        if not isinstance(day,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
            raise ValueError("invalid date format")
        parsed=date.fromisoformat(day)
        if previous is not None and parsed>previous:
            raise ValueError("not in descending close date order")
        previous=parsed
        valid_labels(row["classifications"],CLASSIFICATIONS)
        valid_labels(row["actions"],ACTIONS)
        if not row["classifications"]:
            raise ValueError("missing classification")
        payload={k:v for k,v in row.items() if k!="metadata_sha256"}
        if row["metadata_sha256"]!=digest(payload):
            raise ValueError("metadata digest mismatch")
        cls.update(row["classifications"])
        acts.update(row["actions"])
        no_action+=not row["actions"]
    return {"rows":len(rows),"classifications":dict(sorted(cls.items())),"actions":dict(sorted(acts.items())),"missing_action_field":no_action}

def validate(snapshot):
    if set(snapshot)!={"schema","accessed_utc_date","index_url","observed_index_total","selection","pdf_verified_count","rows","summary","rows_sha256"}:
        raise ValueError("unexpected snapshot fields")
    if snapshot["schema"]!="nsf-closeout-metadata-v1" or snapshot["index_url"]!=INDEX+"?viewReport=false":
        raise ValueError("schema or source mismatch")
    date.fromisoformat(snapshot["accessed_utc_date"])
    rows=snapshot["rows"]
    if type(rows) is not list or not 1<=len(rows)<=25 or type(snapshot["observed_index_total"]) is not int or snapshot["observed_index_total"]<len(rows):
        raise ValueError("invalid bounded frame")
    if snapshot["selection"]!="first 25 consecutive catalog entries, displayed order, no filters" or snapshot["pdf_verified_count"]!=0:
        raise ValueError("unexpected acquisition claim")
    if snapshot["rows_sha256"]!=digest(rows) or snapshot["summary"]!=summarize(rows):
        raise ValueError("snapshot digest or aggregate mismatch")
    return snapshot["summary"]

if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/"observatory"/"nsf-oig-closeouts.json"
    print(json.dumps(validate(json.loads(path.read_text(encoding="utf-8"))),indent=2))
