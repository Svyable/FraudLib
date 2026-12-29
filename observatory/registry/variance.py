"""A second, conservative SD screen on the eligible age tables. All bounds are exact."""
import argparse
import gzip
import json
import math
import os
from collections import Counter
from pathlib import Path

import audit

ROOT = Path(__file__).resolve().parent
HEADER = 'largest_arm_bound\tsummed_arm_bound\ttotal_ceiling\tmean_flag\ttrials\n'


def bounds(counts, spreads):
    """Scale all three squared-deviation bounds by one common positive factor."""
    if len(counts) != len(spreads) or len(counts) < 3 or min(counts) < 1:
        raise ValueError('Invalid group dimensions')
    if sum(counts[:-1]) != counts[-1]:
        raise ValueError('Non-additive counts')
    lower = [(n - 1) * max(0, x - r)**2 for n, (x, r) in zip(counts[:-1], spreads[:-1])]
    upper = counts[-1] * sum(spreads[-1])**2
    if upper <= 0:
        raise ValueError('Invalid total upper bound')
    values = max(lower), sum(lower), upper
    scale = math.lcm(*(x.denominator for x in values))
    row = tuple(int(x * scale) for x in values)
    divisor = math.gcd(*row)
    return tuple(x // divisor for x in row)


def screen(baseline, age):
    measure = next(m for m in baseline['measures'] if m['title'] == 'Age, Continuous')
    if measure.get('dispersionType') != 'STANDARD_DEVIATION':
        return None
    rows = measure['classes'][0]['categories'][0]['measurements']
    by_id = {row['groupId']: row.get('spread') for row in rows}
    (diff, radius), details = age
    spreads = [audit.number(by_id[i]) for i in details['group_ids']]
    if None in spreads:
        return None
    return (*bounds(details['counts'], spreads), int(diff > radius))


def project(folder):
    # Require the same full source replay as the first screen before joining flags.
    receipt, margins, _ = audit.project(folder)
    source_summary = audit.verify(receipt, margins)
    hist, queue = Counter(), []
    for page in receipt['pages']:
        raw = gzip.decompress((folder / f"page-{page['page']:03d}.json.gz").read_bytes())
        if audit.sha(raw) != page['sha256']:
            raise ValueError('Source changed during replay')
        for trial in json.loads(raw)['studies']:
            b = trial.get('resultsSection', {}).get('baselineCharacteristicsModule', {})
            age = audit.check(b)
            if isinstance(age, str):
                continue
            row = screen(b, age)
            if row is None:
                continue
            hist[row] += 1
            if row[1] > row[2]:
                queue.append(dict(nct=trial['protocolSection']['identificationModule']['nctId'],
                                  single_arm=row[0] > row[2], mean_flag=bool(row[3])))
    table = HEADER + ''.join('\t'.join(map(str, (*k, n))) + '\n' for k, n in sorted(hist.items()))
    return receipt, margins, source_summary, table, queue


def verify(table, source):
    if not table.startswith(HEADER):
        raise ValueError('Invalid variance header')
    seen = set()
    eligible = mean = single = both_single = summed = both_summed = 0
    for line in table.splitlines()[1:]:
        a, b, c, m, k = map(int, line.split('\t'))
        key = a, b, c, m
        if (key in seen or not 0 <= a <= b or c <= 0 or k <= 0 or m not in (0, 1)
                or math.gcd(a, b, c) != 1 or (a == 0 and b != 0)):
            raise ValueError('Invalid variance frequency')
        seen.add(key)
        eligible += k
        mean += m * k
        if a > c:
            single += k
            both_single += m * k
        if b > c:
            summed += k
            both_summed += m * k
    age_n, flagged = source['eligible'], source['incompatible']
    if not (0 <= flagged - mean <= age_n - eligible):
        raise ValueError('Variance cohort does not nest in the primary cohort')
    return dict(source=source['source'], dataTimestamp=source['dataTimestamp'],
                mean_eligible=age_n, mean_incompatible=flagged, sd_eligible=eligible,
                sd_excluded=age_n-eligible, sd_eligible_with_mean_flag=mean,
                single_arm=single, single_arm_and_mean=both_single,
                summed_arms=summed, summed_arms_and_mean=both_summed,
                additional=summed-both_summed, unique_review=flagged+summed-both_summed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, help='Replay the private registry capture')
    parser.add_argument('--output', type=Path, help='Add to a matching primary projection')
    args = parser.parse_args()
    if args.output and not args.capture:
        parser.error('--output requires --capture')
    root = args.output or ROOT
    receipt = json.loads((root / 'queries.json').read_text())
    margins = (root / 'margins.tsv').read_text()
    primary = audit.verify(receipt, margins)
    if primary != json.loads((root / 'summary.json').read_text()):
        raise ValueError('Primary summary mismatch')
    if args.capture:
        rec, dist, summary, table, queue = project(args.capture)
        if (rec, dist, summary) != (receipt, margins, primary):
            raise ValueError('Different source cohort')
        if args.output:
            if args.capture.resolve().is_relative_to(ROOT.parents[1]):
                raise ValueError('Use an external private capture')
            os.umask(0o077)
            result = verify(table, primary)
            (args.capture / 'variance-review.json').write_text(audit.encode(queue))
            (root / 'variance.tsv').write_text(table)
            (root / 'variance.json').write_text(audit.encode(result))
        elif table != (root / 'variance.tsv').read_text():
            raise ValueError('Variance replay mismatch')
    result = verify((root / 'variance.tsv').read_text(), primary)
    if result != json.loads((root / 'variance.json').read_text()):
        raise ValueError('Variance summary mismatch')
    print(audit.encode(result), end='')


if __name__ == '__main__':
    main()
