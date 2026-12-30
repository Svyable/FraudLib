"""Check two specific archived PDFs with Poppler. No network or writes required."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import json

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1] / "docs/trails"
ART = "https://www.uspreventiveservicestaskforce.org/home/getfilebytoken/TjDzC7rzm3WzCDHFC4sJhQ"
REPORT = "https://www.uspreventiveservicestaskforce.org/Home/GetFile/1/4260/type2finales/pdf"
PINS = {ART: "d178cd5b601dfd0ceeeaa1e7c40060d850e079a44c624d830bfb4fec30e7d786",
        REPORT: "77bd3bcb16614256c990719ff2504f6f2eef702a5dfa86f235ea78cfa59537c4"}

def page(pdf, number):
    text = subprocess.check_output(["pdftotext", "-raw", "-f", str(number), "-l", str(number),
                                    str(pdf), "-"]).decode()
    return " ".join(text.split())

# Labels are assigned by visual review, in print order. Missing comparisons stay absent.
ENDPOINTS = {
    "ABCD (H)": ("all", "mi", "kidney"),
    "ABCD (N)": ("all", "cv", "stroke", "mi", "chf"),
    "ACCORD": ("all", "cv", "stroke", "mi", "hf", "vision", "screen"),
    "ADVANCE": ("all", "cv", "renal", "retina", "kidney"),
    "HOT": ("all", "cv", "stroke", "mi"),
    "UKPDS 8y": ("all", "stroke", "mi", "dm"),
    "UKPDS 16y": ("all", "stroke", "mi", "dm"),
}
PAIR = re.compile(r"(\d+)% \((\d+)/(\d+)\) vs\. (\d+)% \((\d+)/(\d+)\); "
                  r"(\d+\.\d+) \((\d+\.\d+) to (\d+\.\d+)\)")
TRIPLE = re.compile(r"RR, (\d+\.\d+) \[CI, (\d+\.\d+) to (\d+\.\d+)\]")

def extract(article, report):
    for path, url in ((article, ART), (report, REPORT)):
        if sha256(Path(path).read_bytes()).hexdigest() != PINS[url]:
            raise ValueError(f"Different PDF at {url}. Review the new version separately.")
    table = page(article, 22).replace(",", "")
    positions = list(re.finditer(r"(ABCD \([HN]\)|ACCORD|ADVANCE|HOT|UKPDS)\*? (\d+) n=(\d+)", table))
    assert len(positions) == len(ENDPOINTS)
    records = []
    for i, (name, fields) in enumerate(ENDPOINTS.items()):
        header = positions[i]
        assert name.startswith(header[1])
        end = positions[i+1].start() if i+1 < len(positions) else len(table)
        block = table[header.end():end]
        values = PAIR.findall(block)
        assert len(re.findall(r"\(\d+/\d+\)", block)) == 2 * len(fields)
        for endpoint, row in zip(fields, values, strict=True):
            p, a, n, q, b, m = map(int, row[:6])
            records.append(dict(trial=name, ref=int(header[2]), sample=int(header[3]),
                                endpoint=endpoint, arms=[[a,n,p],[b,m,q]], estimate=list(row[6:])))
    body = page(article, 4)
    body = body[body.index("One recent large trial"):body.index("Results from older studies")]
    assert "11 140) (72, 73)" in body and "4732) (71)" in body
    prose = [dict(trial=t, endpoint=e, estimate=list(v)) for (t,e),v in zip(
        [("ACCORD","all"),("ACCORD","cv"),("ADVANCE","all"),("ADVANCE","cv")],
        TRIPLE.findall(body), strict=True)]
    for number, anchors in [(20, ["In HOT,", "0.33 [95% CI, 0.15 to 0.74]"]),
                            (34, ["The ADVANCE trial", "0.82 [95% CI, 0.69 to 0.98]"]),
                            (199, ["521/2363(2%) vs. 551/2371 (2%)", "150/2363", "144/2371"])]:
        text = page(report, number)
        for anchor in anchors:
            assert anchor in text, (number, anchor)
    return dict(pins=PINS, table=records, prose=prose)

if __name__ == "__main__":
    data = extract(*sys.argv[1:])
    assert data == json.loads((SITE / "appendix.json").read_text())
    print("Both PDF pins, 32 rows, four narrative estimates and report anchors reproduced.")
