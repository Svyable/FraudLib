"""Offline verification and optional raw-source replay of aggregate statistics only.
No import or execution of upstream R code. Python 3.10+ standard library.
"""
import argparse
import csv
import hashlib
import io
import json
import xml.etree.ElementTree as ET
from decimal import Decimal as D, ROUND_HALF_EVEN, getcontext
from pathlib import Path
from urllib.request import urlopen

getcontext().prec = 80
HERE = Path(__file__).resolve().parent
REPO = "SamirRachidZaim/binomialRF_simulationStudy"
REV = "116886606cae1b9ae13df9776af4de53d5bf2562"
FOLDER = "results/simulations_mainEffects"
PMC = "https://pmc-oa-opendata.s3.amazonaws.com/PMC7456085.1/PMC7456085.1.xml"
COLUMNS = ["Precision", "Recall", "TestError", "ModelSize"]


def check(test, why):
    if not test:
        raise ValueError(why)


def read_url(url):
    with urlopen(url, timeout=45) as response:
        return response.read()


def published(data):
    article = ET.fromstring(data)
    table = article.findall("./body//table-wrap")[2]
    out = {}
    for tr in table.findall(".//tbody/tr"):
        name, *cells = [" ".join("".join(x.itertext()).split()) for x in tr]
        if not cells:
            section = name[:2]
            out[section] = {}
            continue
        if name == "PIMPa":
            name = "PIMP"
        out[section][name] = [x.removesuffix(")").split(" (") for x in cells]
    return out


def aggregate(files, method_names, get_bytes):
    # Each value has three exact sufficient statistics, n, sum, sum of squares.
    moments = {name: [[0, D(0), D(0)] for col in COLUMNS] for name in method_names}
    complete = [[0, D(0), D(0)] for col in COLUMNS]
    missing = {"NA": 0, "NaN": 0}
    for file in files:
        path = file["path"]
        data = get_bytes(path)
        check(hashlib.sha256(data).hexdigest() == file["sha256"], path)
        rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
        head = next(rows)
        count = errors = 0
        if head == ["", "V1"]:
            for record in rows:
                check(len(record) == 2 and "Error" in record[1], path)
                errors += 1
        else:
            check(head == ["", *COLUMNS, "Model"], path)
            for record in rows:
                check(len(record) == 6, path)
                method = record[5]
                if method not in moments:
                    check("Error" in record[1], path)
                    errors += 1
                    continue
                count += 1
                complete_pimp = method == "PIMP" and record[1] not in missing
                for i, raw in enumerate(record[1:5]):
                    if raw in missing:
                        check(i == 0 and method == "PIMP" and record[4] == "0", path)
                        missing[raw] += 1
                        continue
                    x = D(raw)
                    check(x.is_finite() and (i != 3 or x == int(x)), path)
                    dest = [moments[method][i]]
                    if complete_pimp:
                        dest.append(complete[i])
                    for target in dest:
                        target[0] += 1
                        target[1] += x
                        target[2] += x*x
        check((count, errors) == (file["numeric_rows"], file["error_rows"]), path)
    def pack(row):
        return [[n, str(s), str(q)] for n, s, q in row]
    return {"all": {k: pack(v) for k, v in moments.items()},
            "pimp_complete": pack(complete), "missing_precision": missing}


def summarize(row):
    result = []
    for n, total, squares in row:
        s, q = D(total), D(squares)
        mean = s / n
        sd = ((n*q - s*s) / (n*(n-1))).sqrt()
        result.append([v.quantize(D(".01"), rounding=ROUND_HALF_EVEN) for v in (mean, sd)])
    return result


def validate(manifest, receipt):
    files = manifest["files"]
    check((manifest["repo"], manifest["commit"]) == (REPO, REV), "pin")
    check(len(files) == len({f["path"] for f in files}) == 32, "manifest size")
    check(sum(f["numeric_rows"] for f in files) == 128040, "numeric rows")
    check(sum(f["error_rows"] for f in files) == 3196, "error rows")
    check(sum(f["numeric_rows"] == 0 for f in files) == 6, "error files")
    check(list(manifest["tables"]) == ["3A", "3B"], "source labels")
    check([len(t) for t in manifest["tables"].values()] == [10, 6], "source rows")
    # All model-size pairs, including 3B, conditional on one unscaled integer
    # per observation and a conventional SD. Keep original decimal precision.
    for table in manifest["tables"].values():
        for name, cells in table.items():
            m, sd = map(D, cells[3])
            def half(x):
                return D(".5").scaleb(x.as_tuple().exponent)
            distance = abs(m % 1 - D(".5")) + half(m)
            check((sd + half(sd))**2 < D(".25") - distance**2, name)
    printed = manifest["tables"]["3A"]
    full = {k: summarize(v) for k, v in receipt["all"].items()}
    check(set(full) == set(printed), "methods")
    for name, row in receipt["all"].items():
        check([a[0] for a in row] == [2625 if name == "PIMP" else 12804, 12804, 12804, 12804], name)
    check(sum(receipt["missing_precision"].values()) == 10179, "missing precision")
    check(all(x[0] == 2625 for x in receipt["pimp_complete"]), "complete rows")
    candidates = dict(full)
    candidates["PIMP complete"] = summarize(receipt["pimp_complete"])
    for target, row in printed.items():
        shown = [list(map(D, pair)) for pair in row]
        check(full[target][:3] == shown[:3], target + " first three summaries")
        matches = [method for method, source in candidates.items()
                   if [source[3][0], source[2][1]] == shown[3]]
        check(len(matches) == 1 and matches[0] != target, target + " alternative match")
        print(f"{target:<12} printed {row[3][0]} ({row[3][1]})   "
              f"pooled {full[target][3][0]} ({full[target][3][1]})   "
              f"size mean and test-error SD match {matches[0]}")
    print("30/30 other summaries reproduced. 16/16 size pairs fail if integer-count SD.")
    print("Only Table 3A has matched public accuracy exports. Cause undetermined.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true", help="verify XML and pinned CSVs online")
    source.add_argument("--checkout", type=Path, help="path to pinned source repository")
    parser.add_argument("--xml", type=Path, help="local PMC7456085.1.xml")
    args = parser.parse_args()
    manifest = json.loads((HERE/"model_size_manifest.json").read_text())
    receipt = json.loads((HERE/"model_size_moments.json").read_text())
    validate(manifest,receipt)
    if args.xml or args.fetch:
        xml = args.xml.read_bytes() if args.xml else read_url(PMC)
        check(hashlib.sha256(xml).hexdigest() == manifest["xml_sha256"], "XML digest mismatch")
        check(published(xml) == manifest["tables"], "published tables")
        print("XML matched.")
    if args.checkout or args.fetch:
        if args.checkout:
            def read(p):
                return (args.checkout/p).read_bytes()
            names = {str(p.relative_to(args.checkout)) for p in (args.checkout/FOLDER).glob("accuracy*.csv")}
            check(names == {f["path"] for f in manifest["files"]}, "file set mismatch")
        else:
            def read(p):
                return read_url(f"https://raw.githubusercontent.com/{REPO}/{REV}/{p}")
        check(aggregate(manifest["files"],manifest["tables"]["3A"],read) == receipt,"aggregate mismatch")
        print("All raw aggregate exports reproduced the frozen moments.")


if __name__ == "__main__":
    main()
