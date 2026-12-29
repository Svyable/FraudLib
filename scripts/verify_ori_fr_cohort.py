"""Offline citation and action-overlap checks for the published 12-paper cohort."""
import json
import hashlib
import re
from collections import Counter
from pathlib import Path

def sha(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def count_links(rec, typ, pmid):
    return sum(x.get("type")==typ and x.get("pmid")==pmid for x in rec["links"])

def require(condition, message):
    if not condition:
        raise ValueError(message)

def analyze(data):
    rows=data["rows"]
    require(len(rows)==12,"wrong complete case scope")
    fr=data["federal_register"]
    require(len(fr)==2 and len({x["doc"] for x in fr})==2 and len({x["pmid"] for x in fr})==2,"distinct FR records required")
    require(all(x["date"]=="2023-09-13" for x in fr),"unexpected FR publication date")
    authority_ids={x["pmid"] for x in fr}
    other={r["pmid"]:r for r in data["other_records"]}
    original_ids, notice_ids, doi_set=set(),set(),set()
    event_set=set()
    source_counts=Counter()
    source_unique=set()
    notice_months=Counter()
    pub_labels=Counter()
    concern_count=0
    for pair in rows:
        orig, notice=pair["original"],pair["notice"]
        o,n=orig["pmid"],notice["pmid"]
        od,nd=orig["doi"].lower(),notice["doi"].lower()
        require(o!=n and o not in original_ids and o not in notice_ids and n not in original_ids and n not in notice_ids,"duplicate or reused PMID")
        require(od!=nd and od not in doi_set and nd not in doi_set,"duplicate DOI")
        original_ids.add(o); notice_ids.add(n); doi_set.update((od,nd))
        require(orig["types"]==["Retracted Publication"] and notice["types"]==["Retraction Notice"],"swapped/missing publication roles")
        require(count_links(orig,"RetractionIn",n)==1 and count_links(notice,"RetractionOf",o)==1,"missing or duplicated reciprocal retraction link")
        require({x["pmid"] for x in orig["links"] if x["type"]=="RetractionIn"}=={n},"extra retraction target")
        require({x["pmid"] for x in notice["links"] if x["type"]=="RetractionOf"}=={o},"extra retraction target")
        for aid in authority_ids:
            require(count_links(orig,"CommentIn",aid)==1 and count_links(other[aid],"CommentOn",o)==1,"missing authority reciprocal comment edge")
        for e in orig["links"]:
            if e["type"]=="ExpressionOfConcernIn":
                require(e["pmid"] in other and count_links(other[e["pmid"]],"ExpressionOfConcernFor",o)==1,"missing reciprocal concern")
                concern_count+=1
        month=notice["pubdate"]["Year"]+"-"+notice["pubdate"]["Month"]
        notice_months[month]+=1
        meta=pair["publisher_metadata"]
        require(meta["doi"].lower()==nd,"publisher deposit notice DOI mismatch")
        require(re.fullmatch("[0-9a-f]{64}",meta["response_sha256"]) is not None,"invalid raw receipt hash")
        found=set()
        for e in meta["update_to"]:
            require(e["target_doi"].lower()==od,"unexpected original DOI in update-to")
            require(e["source"] in {"publisher","retraction-watch"},"unknown source type")
            require(e["type"] in {"retraction","withdrawal"},"unexpected relation type")
            source_counts[e["source"]]+=1
            if e["source"]=="publisher":
                pub_labels[e["type"]]+=1
            source_unique.add((nd,od,e["source"],e["type"],json.dumps(e["date"],separators=(",",":"))))
            event_set.add((nd,od))
            found.add(e["source"])
        require(found=={"publisher","retraction-watch"},"missing metadata source")
    for aid in authority_ids:
        require({x["pmid"] for x in other[aid]["links"] if x["type"]=="CommentOn"}==original_ids,"authority finding links differ from complete cohort")
    require(data["grant_identifiers_per_official_notice"]==9 and data["unique_grant_identifiers"]==9,"unexpected source grant counts")
    return {"originals":len(original_ids),"retraction_notices":len(notice_ids),"unique_original_notice_events":len(event_set),"retraction_directional_edges":2*len(rows),"federal_notice_records":len(authority_ids),"federal_notice_original_association_edges":len(authority_ids)*len(rows),"reciprocal_federal_comment_links":2*len(authority_ids)*len(rows),"concern_events":concern_count,"raw_update_rows":sum(source_counts.values()),"publisher_rows":source_counts["publisher"],"retraction_watch_rows":source_counts["retraction-watch"],"unique_update_source_type_date_rows":len(source_unique),"duplicate_same_source_type_date_rows":sum(source_counts.values())-len(source_unique),"publisher_raw_labels":dict(pub_labels),"notice_issue_months":dict(sorted(notice_months.items()))}

def verify(data):
    require(data["schema"]=="ori-fr-cohort-v1","wrong schema")
    require(data["projection_sha256"]==sha({k:v for k,v in data.items() if k not in {"projection_sha256","computed"}}),"projection digest mismatch")
    require(data["computed"]==analyze(data),"stored aggregate mismatch")
    return data["computed"]

if __name__=="__main__":
    path=Path(__file__).resolve().parents[1]/"observatory"/"ori-fr-2023-cohort.json"
    print(json.dumps(verify(json.loads(path.read_text(encoding="utf-8"))),indent=2))
