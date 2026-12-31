# SPDX-License-Identifier: 0BSD
"""Source-bound check of two published pooled-variance contrast tests.

The printed formula assumes independent normal group observations with equal
variance. This check reproduces the supplied R computation and compares against
its printed denominator. It does not adjudicate intent or experimental validity.
"""
import argparse
import csv
import hashlib
import math
import pathlib
import subprocess
import tempfile
import urllib.request

ROOT = "https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0224137"
FILES = {
    "study.pdf": ("&type=printable", "de659555224f7608ea1880b354cb1643539790b196c81b1a32d6cd35e2404ba6"),
    "supplement.pdf": (".s001&type=supplementary", "7343a49ca6d0d1b88845e0e08f88d0e5fe3407598fe1b62c96475c7207bcf484"),
    "s002.csv": (".s002&type=supplementary", "42183a52ae8e6731920ca787070c9263cd65ebed0532c48301cb8794ad7d0987"),
    "s003.csv": (".s003&type=supplementary", "f917fe6a0e19356f9f3751835ff20917f0bcf23673a70f6fb85e46ec0ede18cd"),
    "s004.csv": (".s004&type=supplementary", "3cb9583ab164eec2506c44b07295488635e8d40e57cdfc055e0e63bb0ea74c73"),
}

def verify_sources(directory, download):
    for name, (suffix, expected) in FILES.items():
        path = directory / name
        if download:
            with urllib.request.urlopen(ROOT+suffix, timeout=45) as resp:
                path.write_bytes(resp.read())
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == expected, (name, digest, "SOURCE CHANGED; review before updating pin")
        print("SOURCE", name, digest)

def text(path):
    return subprocess.check_output(["pdftotext", "-layout", str(path), "-"]).decode()

def t8_two_sided(t):
    # Substitute u=|t|/sqrt(8+t²) in the Student t density; integral of
    # (1-u²)^3 from 0 to u divided by its integral on [0,1].
    u = abs(t)/math.sqrt(8+t*t)
    integral = u-u**3+3*u**5/5-u**7/7
    return 1-integral/(16/35)

def contrast(path, coeffs):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert set(row["Treatment"] for row in rows) == set(coeffs)
    groups = {k:[math.log(float(r["SF"])) for r in rows if r["Treatment"]==k] for k in coeffs}
    means = {k:math.fsum(x)/len(x) for k,x in groups.items()}
    residual_ss = math.fsum((y-means[k])**2 for k,x in groups.items() for y in x)
    df = sum(map(len,groups.values())) - len(groups)
    d = math.fsum(coeffs[k]**2/len(x) for k,x in groups.items())
    numerator = math.fsum(coeffs[k]*means[k] for k in groups)
    mse = residual_ss/df
    assert df == 8 and mse > 0 and d > 0
    source_t = numerator/math.sqrt(mse)/d
    printed_t = numerator/math.sqrt(mse*d)
    assert math.isclose(source_t,printed_t/math.sqrt(d),rel_tol=1e-14)
    return d,source_t,t8_two_sided(source_t),printed_t,t8_two_sided(printed_t)

def run(directory):
    s = text(directory/"supplement.pdf")
    article = text(directory/"study.pdf")
    assert "tss=(y1+y2-y3)/sqrt(sum(sy)/dft)/denf" in s
    assert "tss=(y1+y2-y3-y0)/sqrt(sum(sy)/dft)/denf" in s
    assert "p = 0.172" in article and "p = 0.129" in article
    for name, coeffs, targets in [
        ("s002.csv", {"A":1,"B":1,"AB":-1}, (0.1721660950145524,0.2082835014509234)),
        ("s003.csv", {"C":-1,"A":1,"B":1,"AB":-1}, (0.12939087012276962,0.08671434416988327)),
    ]:
        d, t_source, p_source, t_formula, p_formula = contrast(directory/name,coeffs)
        assert math.isclose(p_source,targets[0],rel_tol=1e-12)
        assert math.isclose(p_formula,targets[1],rel_tol=1e-12)
        print(f"CONTRAST {name} factor={d:.12f} code_t={t_source:.12f} code_p={p_source:.12f} formula_t={t_formula:.12f} formula_p={p_formula:.12f}")
        assert p_source > .05 and p_formula > .05
        print("POSITIVE ONE-SIDED IF PRESPECIFIED", p_source/2, p_formula/2)
    # Exact file content vs named S4 attachment: not proof that raw data don't exist.
    with (directory/"s004.csv").open(newline="") as f:
        reader=csv.reader(f); header=next(reader); count=sum(1 for _ in reader)
    assert header==["Group","BKM120 (uM)","Fulv (uM)","Replicate 1","Replicate 2","Replicate 3"]
    assert count==21
    assert "S4 File. Raw data on tumor growth in mice analyzed by a linear mixed model" in article
    assert 'names(da)=c("week","id","tv","tr")' in s
    print("ATTACHMENT MISMATCH S4",header,"rows",count,"vs code expects week/id/tv/tr; claimed data unavailable within this attachment")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--local-dir",type=pathlib.Path,help="Use pinned local sources instead of downloading")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        directory=args.local_dir or pathlib.Path(temp)
        verify_sources(directory,args.local_dir is None)
        run(directory)

if __name__=="__main__":
    main()
