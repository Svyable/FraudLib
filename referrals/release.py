"""Offline authorization check. No network, mail, subprocesses or input file writes."""
from datetime import datetime, timedelta, timezone
import json
import re
import sys
from urllib.parse import urlsplit

from receipt import CLOSED

ATTEST = "I reviewed this exact draft, sources, independent reproduction, assumptions, alternatives, corrections, US nexus and recipient. Send once after merge."
OFFICES = {
    "ori": "askori@hhs.gov",
    "director": "nihexecsec@nih.gov",
}
REQUIRED = {"pr", "head", "receipt", "expires", "route", "office_page", "recipient",
            "draft_id", "message_id", "ticket", "theorem", "nexus", "review"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(a, now):
    require(set(a) == REQUIRED and all(type(v) is str and v.strip() == v and v.isprintable()
                                       and 0 < len(v) <= 512 for v in a.values()), "fields")
    require(a["review"] == ATTEST, "review")
    for key, pattern in (("pr", "[1-9][0-9]*"), ("head", "[a-f0-9]{40}"),
                         ("ticket", "[a-f0-9]{32}"), ("receipt", "[a-f0-9]{64}"),
                         ("draft_id", r"[A-Za-z0-9_-]+"), ("message_id", "[a-f0-9]+"),
                         ("expires", r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z")):
        require(re.fullmatch(pattern, a[key]), key)
    expiry = datetime.strptime(a["expires"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    require(now < expiry <= now + timedelta(hours=72), "expiry")
    route, address, nexus = a["route"], a["recipient"], a["nexus"]
    require(re.fullmatch(r"[A-Za-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}", address), "address")
    domain = address.split("@")[1]
    site = urlsplit(a["office_page"])
    require(site.scheme == "https" and site.netloc == site.hostname and
            (site.hostname == domain or site.hostname.endswith("." + domain)), "office page")
    if route in OFFICES:
        require(address == OFFICES[route], "federal mailbox")
    else:
        require(route == "rio" and not domain.endswith(".gov"), "institutional route")
    if route == "director":
        require(nexus == "aggregate" and a["theorem"] == "methods", "methods only")
    else:
        require(nexus in ({"phs-award"} if route == "ori" else {"us-institution"}), "jurisdiction")
        require(a["theorem"] in {"FraudLib.Dispersion." + n for n in CLOSED}, "proof")


def check(a, event, draft, now):
    """One route. The private operator must authenticate inputs and assess the evidence."""
    validate(a, now)
    require(event["repository"] == "Svyable/FraudLib" and event["base"] == "main"
            and event["merged"] is True and event["pr"] == a["pr"]
            and event["head"] == a["head"], "wrong PR")
    require(re.fullmatch("[a-f0-9]{40}", event["merge"]) and event["merge"] == event["tip"],
            "stale merge")
    for stage in ("head", "merge"):
        result = event[stage + "_ci"]
        require(result["sha"] == event[stage] and result["receipt"] == a["receipt"]
                and result["event"] == ("push" if stage == "merge" else "pull_request"),
                "revision or replay drift")
        for job in ("proof", "pooling", "dispersion", "referral-receipt", "evidence"):
            require(result[job] == "success", "incomplete checks")
    require(event["sent_match"] is False and event["unique_approval"] is True, "duplicate")
    require(draft["draft_id"] == a["draft_id"] and draft["message_id"] == a["message_id"],
            "draft changed")
    require(draft["to"] == [a["recipient"]] and draft["cc"] == [] and draft["bcc"] == []
            and draft["has_attachment"] is False and draft["subject"] == "FraudLib " + a["ticket"],
            "envelope")
    return "eligible for final mailbox and source recheck"


def unique(items):
    require(len(items) == len(dict(items)), "duplicate key")
    return dict(items)


if __name__ == "__main__":
    try:
        bundle = json.load(sys.stdin, object_pairs_hook=unique)
        print(check(bundle["approval"], bundle["event"], bundle["draft"], datetime.now(timezone.utc)))
    except (ValueError, TypeError, KeyError, AttributeError):
        sys.exit("HOLD: incomplete, stale or mismatched private review")
