"""Render locally after verification. Only use trusted input snapshots."""
from pathlib import Path
import json
import re

docs = Path(__file__).resolve().parents[2]/"docs"
src, out = docs/"award-timing.json", docs/"award-timing.html"
data = json.loads(src.read_text())
for r in data["timing"]["events"] + data["awards"]:
    assert r["article"].isdigit() and r["notice"].isdigit()
    if "source" in r:
        assert re.fullmatch(r'https://www\.govinfo\.gov/content/pkg/FR-[\d-]+/html/[\w.-]+',r["source"])
    else:
        assert isinstance(r["application"],int)
template = Path(__file__).with_name("report.html").read_text()
out.write_text(template.replace("__DATA__",json.dumps(data).replace("<","\\u003c")))
