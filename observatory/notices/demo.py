"""Render only a deterministic synthetic taxonomy demo; no user/private input."""
from html import escape
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from capture import compact
from taxonomy import FAMILIES, aggregate, classify
from reconcile import kind
from collections import Counter


def fixture(types=(), refs=()):
    row = ET.Element("PubmedArticle")
    citation = ET.SubElement(row, "MedlineCitation")
    article = ET.SubElement(citation, "Article")
    if types is not None:
        types_node = ET.SubElement(article, "PublicationTypeList")
        for t in types:
            ET.SubElement(types_node, "PublicationType").text = t
    links = ET.SubElement(citation, "CommentsCorrectionsList")
    for ref, target in refs:
        node = ET.SubElement(links, "CommentsCorrections", RefType=ref)
        if target is not None:
            ET.SubElement(node, "PMID").text = target
    return compact(row)


def synthetic():
    # Arbitrary fabricated records, never a cohort or a representative sample.
    rows = [fixture(refs=[(ref, "99999999")])
            for pair in FAMILIES for ref in pair[:2]]
    return rows + [
        fixture(types=["Published Erratum"]),
        fixture(types=["Expression of Concern"]),
        fixture(types=["Corrected and Republished Article"]),
        fixture(types=None),
        fixture(types=["Retraction Notice"], refs=[("ErratumIn", "99999999")]),
        fixture(refs=[("ExpressionOfConcernFor", None)]),
        fixture(refs=[("CorrectedandRepublishedIn", "not-a-pmid")]),
        fixture(refs=[("ErratumIn", "99999999"), ("ExpressionOfConcernIn", "99999999")]),
    ]


def render():
    records = synthetic()
    info = aggregate(records)
    transitions = Counter((kind(r), classify(r)["role"]) for r in records)
    role_rows = "".join(f'<div class="barrow"><span>{escape(role.title())}</span>'
                        f'<meter aria-label="{escape(role.title())}: {count} of {info["records"]} fabricated records" min="0" max="{info["records"]}" value="{count}">{count}</meter>'
                        f'<b>{count}</b></div>'
                        for role, count in sorted(info["roles"].items()))
    action_rows = "".join(f'<li>{escape(action.replace("_", " ").title())}: <strong>{count}</strong></li>'
                          for action, count in sorted(info["editorial_action_evidence"].items()))
    transition_rows = "".join(f'<div class="transition"><span>{escape(old.replace("_", " "))}</span>'
                              f'<span aria-hidden="true">→</span><b>{escape(role)}</b><strong>{n}</strong></div>'
                              for (old, role), n in sorted(transitions.items()))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FraudLib · Editorial evidence roles</title>
<style>
:root{{color-scheme:dark;--bg:#10151f;--panel:#192330;--line:#36455b;--fg:#ecf0fa;--muted:#b8c7da;--accent:#8ee9c9}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif}}
main,footer,header{{max-width:940px;margin:auto;padding:clamp(16px,4vw,34px)}}a{{color:var(--accent);display:inline-flex;align-items:center;min-height:44px}}a:focus-visible{{outline:3px solid var(--accent)}}
h1{{font-size:clamp(1.8rem,6vw,3.6rem);line-height:1.05;margin:.5rem 0}}h2{{font-size:1.25rem}}p{{color:var(--muted)}}.kicker{{color:var(--accent);font-weight:700;letter-spacing:.08em}}.panel{{margin:18px 0;padding:clamp(14px,3vw,26px);background:var(--panel);border:1px solid var(--line);border-radius:18px}}.barrow{{display:grid;grid-template-columns:minmax(88px,1fr) minmax(0,2fr) 32px;gap:8px;align-items:center;margin:12px 0}}meter{{width:100%;height:25px}}.transition{{display:grid;grid-template-columns:minmax(0,1fr) 18px minmax(0,1fr) 28px;gap:6px;border-top:1px solid var(--line);padding:8px 0;align-items:center;overflow-wrap:anywhere}}.transition b{{color:var(--accent)}}ul{{padding-left:1.3em}}.note{{border-left:3px solid var(--accent);padding-left:12px}}footer{{color:var(--muted)}}
</style></head>
<body><header><a href="./">← FraudLib</a></header><main>
<p class="kicker">METHODS LAB / SYNTHETIC DEMONSTRATION</p>
<h1>Separate the record.<br>Preserve the action.</h1>
<p>One citation may be an original, a notice, a replacement, or have insufficient or competing role evidence. This example uses {info["records"]} fabricated records, not live PubMed data, and measures metadata interpretation, not misconduct.</p>
<section class="panel" aria-labelledby="roles"><h2 id="roles">Role evidence · one count per record</h2>{role_rows}
<p>Uncertain means insufficient or multiple role candidates. It is not clearance.</p></section>
<section class="panel" aria-labelledby="actions"><h2 id="actions">Original-side editorial action evidence</h2><ul>{action_rows}</ul><p>Counts can overlap; a published notice or a missing link is not evidence that its own citation has undergone that action. A request, title, or missing action is not a completed editorial action.</p></section>
<section class="panel" aria-labelledby="transitions"><h2 id="transitions">Frozen v1 label → v2 role</h2><p>Reclassification of synthetic inputs only; Not a longitudinal timeline. This is not a correction to any real cohort.</p>{transition_rows}</section>
<section class="panel"><h2>Confidence boundary</h2><p class="note">{info["missing_or_invalid_target_observations"]} missing or invalid editorial targets; {info["records_without_observed_type_list"]} record(s) without an observed publication type list. Directional metadata with no valid target cannot establish a verified pair.</p>
<p>Multiple role evidence may be real historical complexity; it is held for review. Corrected republication and retracted republication are separate action categories. The shared replacement publication type alone cannot distinguish them.</p>
<a href="https://www.nlm.nih.gov/bsd/policy/errata.html">NLM editorial linkage policy ↗</a><br>
<a href="https://github.com/Svyable/FraudLib/tree/audit/notice-direction/observatory/notices">Read parent methodology ↗</a></section>
</main><footer>Generated from fabricated XML fixtures only. No names, paper identifiers or individual results are shown.<br><a class="liblib-link" href="https://svyable.github.io/LibLib/">Explore LibLib ↗</a></footer></body></html>
"""


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[2] / "docs" / "notice-roles.html"
    content = render()
    if "--check" in sys.argv:
        if output.read_text() != content:
            raise SystemExit("synthetic demo stale")
    else:
        output.write_text(content)
