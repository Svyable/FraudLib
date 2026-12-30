"""Offline replay of the accuracy rows in the NeurIPS 2020 GPT-3 supplement, Table C.2."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[2] / "docs/trails/gpt3/index.html"
PIN = "908ce6eb5cf024a2c7a03d9d3282a8591e3e65ede1a5e9ef1011fae56cb90075"
GROUPS = ("all", "dirty", "clean")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def interval(n, tenths):
    """All integers in this closed range are candidates, including either tie."""
    low = max(0, -(-n * (2 * tenths - 1) // 2000))
    high = min(n, n * (2 * tenths + 1) // 2000)
    return range(low, high + 1)


def enumerate_counts(n, tenths):
    """Independent integer enumeration, using no division or rounding."""
    return [k for k in range(n + 1) if abs(2000 * k - 2 * tenths * n) <= n]


def check_row(row):
    sizes = [int(row[g + "_n"]) for g in GROUPS]
    require(sizes[0] == sizes[1] + sizes[2], "parts must sum to whole")
    candidates = []
    failures = []
    for g, n in zip(GROUPS, sizes):
        s = row[g + "_score"]
        if n == 0:
            require(s == "" and g == "dirty" and row["name"] == "Winogrande", "unexpected gap")
            candidates.append([0])  # no successes possible, no percentage tested
            continue
        t = int(s.replace(".", ""))
        brute = enumerate_counts(n, t)
        require(list(interval(n, t)) == brute, "interval disagrees with independent search")
        candidates.append(brute)
        if not brute:
            failures.append((row["name"], g))
    all_k, dirty_k, clean_k = candidates
    # The sum of two closed integer intervals spans every integer between its bounds.
    pairs = [(d, c) for d in dirty_k for c in clean_k if d + c in all_k]
    joint = all(candidates) and max(all_k[0], dirty_k[0] + clean_k[0]) <= min(
        all_k[-1], dirty_k[-1] + clean_k[-1])
    require(bool(pairs) == joint, "joint feasibility checks disagree")
    return pairs, failures


def controls():
    # Both half-way ties must be allowed, even at one-tenth precision.
    require(1 in interval(16, 62) and 1 in interval(16, 63), "tie handling")
    require(list(interval(953, 742)) == [707], "overall control")
    require(not interval(558, 734) and not interval(395, 753), "subgroup controls")
    for n, t, left, right in [(558, 734, 409, 410), (395, 753, 297, 298)]:
        require(2000 * left < (2*t - 1)*n < (2*t + 1)*n < 2000 * right, "strict gaps")
    # Feasible individual cells can be mutually inconsistent.
    probe = dict(name="synthetic", all_n=4, dirty_n=2, clean_n=2,
                 all_score="25.0", dirty_score="50.0", clean_score="50.0")
    require(check_row(probe) == ([], []), "joint negative control")
    avg = Fraction(558 * 734 + 395 * 753, 10 * 953)
    require(round(avg, 1) == Fraction(742, 10), "ordinary average should pass")
    # Hypotheses only. Check even the rounded share and conventional relative
    # change here. Neither ancillary column is used to screen the 32 rows.
    for dn, cn, d, c in [(1674, 1185, 1229, 892), (561, 392, 412, 295),
                         (2839, 2009, 2083, 1512)]:
        for n, k, t in [(dn, d, 734), (cn, c, 753), (dn+cn, d+c, 742)]:
            require(k in interval(n, t), "alternative counts must fit")
        require(round(Fraction(100 * cn, dn + cn)) == 41, "clean share")
        require(round(100 * (Fraction(c * (dn + cn), cn * (d + c)) - 1)) == 1,
                "relative change")


def render(rows):
    failures, incompatible, body = [], [], []
    for row in rows:
        pairs, failed = check_row(row)
        failures.extend(failed)
        if not pairs:
            incompatible.append(row["name"])
        name = escape(row["name"])
        fields = [f'<th scope="row">{name} <small>{row["split"]}</small></th>']
        for g in GROUPS:
            score = row[g + "_score"]
            n = int(row[g + "_n"])
            fields.append(f'<td>{score}% <small>of {n:,}</small></td>' if score else '<td>— <small>n = 0</small></td>')
        if pairs:
            d, c = pairs[0]
            fields.append(f'<td>{d:,} + {c:,} = {d+c:,}</td>')
        else:
            fields.append('<td>No joint count</td>')
        css = '' if pairs else ' class="flag"'
        body.append(f'<tr{css}>' + ''.join(fields) + '</tr>')
    scored = sum(bool(r[g + "_score"]) for r in rows for g in GROUPS)
    require((len(rows), scored) == (32, 95), "unexpected scope")
    require(failures == [("MultiRC", "dirty"), ("MultiRC", "clean")], "unexpected cell result")
    require(incompatible == ["MultiRC"], "unexpected row result")
    return "\n".join(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh only the HTML table body")
    args = parser.parse_args()
    data = (HERE / "scores.csv").read_bytes().replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == PIN, "unexpected transcription, review the source first")
    controls()
    rows = list(csv.DictReader(data.decode().splitlines()))
    body = render(rows)
    html = PAGE.read_text(encoding="utf-8")
    begin, end = "<!-- begin rows -->", "<!-- end rows -->"
    require(html.count(begin) == html.count(end) == 1 and html.index(begin) < html.index(end),
            "table markers missing or misplaced")
    expected = html.split(begin)[0] + begin + "\n" + body + "\n" + end + html.split(end)[1]
    if args.write:
        PAGE.write_text(expected, encoding="utf-8")
    else:
        require(html == expected, "site table stale, regenerate with --write")
    print("GPT-3 C.2 | 31/32 rows admit joint counts | 93/95 rates fit")
    print("MultiRC | all 707/953 | no single-run counts for 73.4% of 558 or 75.3% of 395")
    print("Transcription pin, enumeration, sum constraints, counterexamples and HTML table checked.")


if __name__ == "__main__":
    main()
