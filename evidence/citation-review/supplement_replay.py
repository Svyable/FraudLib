# SPDX-License-Identifier: 0BSD
"""Independent, source-bound reconstruction of the published pseudo-logrank tests.

Does not estimate treatment effects or infer intent. The original trial's risk
counts are not individual event/censoring times. No third-party code is run.
"""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from math import erfc, sqrt
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import re

SUPPLEMENT = (
    "https://journals.plos.org/plosone/article/file?"
    "id=10.1371%2Fjournal.pone.0224137.s001&type=supplementary"
)
TRIAL = (
    "https://cinj.org/sites/cinj/files/documents/Combined%20Nivolumab%20and%20"
    "Ipilimumab%20or%20Monotherapy%20in%20Untreated%20Melanoma.pdf"
)
SOURCES = {
    "supplement.pdf": (SUPPLEMENT, "7343a49ca6d0d1b88845e0e08f88d0e5fe3407598fe1b62c96475c7207bcf484"),
    "original.pdf": (TRIAL, "23892fc13522a3d900badd0c60b9a55299ad1385be051a91ec506a825383ca28"),
}

def get_text(directory, name, download):
    path = directory / name
    url, expected = SOURCES[name]
    if download:
        with urlopen(url, timeout=45) as response:
            path.write_bytes(response.read())
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == expected, (name, digest, "SOURCE CHANGED: review before updating pin")
    print("SOURCE", name, digest)
    return check_output(["pdftotext", "-layout", str(path), "-"]).decode()

def groups(supplement, trial):
    raw = re.findall(r"\bni=c\(([^)]+)\)\s*niip=c\(([^)]+)\)\s*ip=c\(([^)]+)\)", supplement)
    assert len(raw) == 2
    panels = re.findall(
        r"No\. at Risk\s*\n\s*Nivolumab\s+([\d ]+)\n\s*Nivolumab plus ipilimumab\s+([\d ]+)\n\s*Ipilimumab\s+([\d ]+)",
        trial,
    )
    assert len(panels) == 3
    for group, (g, panel) in enumerate(zip(raw, (panels[0], panels[2])), 1):
        rows = [[int(x) for x in row.split(",")] for row in g]
        direct = [[int(x) for x in row.split()] for row in panel]
        for arm, (r, d) in enumerate(zip(rows, direct)):
            assert len(r) == 22
            if (group, arm) == (2, 2):
                # The source code omits the trial's month-nine count of 31.
                assert d[9] == 31 and r[9] == 26
                shifted = d[:9] + d[10:]
                assert r[:len(shifted)] == shifted and not any(r[len(shifted):])
                print("SOURCE TRANSCRIPTION: one omitted PD-L1-negative ipilimumab count (month 9, 31); subsequent entries shifted")
            else:
                assert r[:len(d)] == d and not any(r[len(d):])
            assert all(x >= y >= 0 for x, y in zip(r, r[1:]))
        yield rows, [d+[0]*(22-len(d)) for d in direct]

def logrank(d1, d2):
    """Group 1 observed-minus-expected and hypergeometric variance, exact rationals."""
    R1, R2 = sum(d1), sum(d2)
    z = v = Fraction(0)
    for x, y in zip(d1, d2):
        n, d = R1 + R2, x + y
        if n:
            z += x - Fraction(d * R1, n)
            if n > 1:
                v += Fraction(R1 * R2 * d * (n-d), n*n*(n-1))
        R1, R2 = R1-x, R2-y
    assert R1 == R2 == 0 and v > 0
    chi2 = z*z/v
    return chi2, erfc(sqrt(float(chi2)/2))

def replay(supplement, trial):
    for g, ((a, c, b), (_, _, source_b)) in enumerate(groups(supplement, trial), 1):
        # Observed count fractions and the published independent-action expression.
        risk = [1-(1-Fraction(x,a[0]))*(1-Fraction(y,b[0])) for x,y in zip(a,b)]
        observed = [c[i-1]-c[i] for i in range(1,len(c))]
        # Replicate the source's common multiplier 315 and its conditional increment.
        pseudo = [round(315*(risk[i-1]-risk[i])) if c[i]<c[i-1] else 0 for i in range(1,len(c))]
        chi2, p = logrank(observed,pseudo)
        assert round(p,2) == (0.58,0.37)[g-1]
        assert abs(p-(0.5843171878634927,0.3720145137780732)[g-1]) < 1e-12
        print(f"PUBLISHED REPLAY group={g} observed_pseudo_events={sum(observed)} expected_pseudo_events={sum(pseudo)} chi2={float(chi2):.12f} p={p:.12f}")
        assert Fraction(c[9],c[0]) < Fraction(1,2)
        print("MONTH_NINE", Fraction(c[9],c[0]))
        if g == 2:
            corrected_risk = [1-(1-Fraction(x,a[0]))*(1-Fraction(y,source_b[0])) for x,y in zip(a,source_b)]
            corrected = [round(315*(corrected_risk[i-1]-corrected_risk[i])) if c[i]<c[i-1] else 0 for i in range(1,len(c))]
            print("SENSITIVITY ONLY; restore omitted count, still pseudo-events", sum(corrected), f"{logrank(observed, corrected)[1]:.12f}")
        for name, counts in (
            ("matched baseline, same conditional", [round(c[0]*(risk[i-1]-risk[i])) if c[i]<c[i-1] else 0 for i in range(1,len(c))]),
            ("matched baseline, all intervals", [round(c[0]*(risk[i-1]-risk[i])) for i in range(1,len(c))]),
        ):
            print("SENSITIVITY ONLY; NOT CORRECTED TEST", name, sum(counts), f"{logrank(observed, counts)[1]:.12f}")
    # Identical risk count at each observed time, different KM estimates:
    # two subjects at t0, one departure before t1, other subject still at risk.
    # If departure is an event (d=1), KM=1/2; if censored (d=0), KM=1.
    assert Fraction(2-1,2) == Fraction(1,2) < Fraction(2-0,2) == 1
    print("RISK COUNTS NONIDENTIFICATION WITNESS: (2,1), KM 1/2 or 1")

def main():
    parser = ArgumentParser()
    parser.add_argument("--local-dir", type=Path, help="Use the two already downloaded exact PDF sources")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        d = args.local_dir or Path(tmp)
        replay(*(get_text(d, name, args.local_dir is None) for name in SOURCES))

if __name__ == "__main__":
    main()
