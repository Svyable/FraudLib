"""Public checks of the summary. Supply --private to recompute on an authorized review."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import argparse
import json
import re

SUMMARY = Path(__file__).with_name("summary.json")
CATEGORIES = {
    "arms": "reported_arm_means", "subpopulation": "subpopulation",
    "different_sample": "different_or_partial_sample", "overall": "overall_only",
    "no_age": "no_comparable_ages", "different_statistic": "no_comparable_ages",
    "context": "background_or_protocol", "protocol": "background_or_protocol",
    "indirect_only": "no_verified_join", "unresolved": "no_verified_join",
    "identifier_conflict": "no_verified_join", "title_candidate": "no_verified_join",
    "other_registry": "another_registry",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def half_step(x):
    return F(1, 2 * 10**len(x.partition(".")[2]))


def compatible(counts, means, total):
    """Closed rounding intervals for all group means and the proposed total."""
    check(len(counts) == len(means) and min(counts) > 0, "invalid denominator")
    left = sum(n * (F(m) - half_step(m)) for n, m in zip(counts, means))
    right = sum(n * (F(m) + half_step(m)) for n, m in zip(counts, means))
    low = (F(total) - half_step(total)) * sum(counts)
    high = (F(total) + half_step(total)) * sum(counts)
    return left <= high and low <= right


def summarize(rows):
    categories = Counter()
    nct_hits = hits = references = fields = reviews = overlaps = 0
    notices = set()
    ids = set()
    reported_ids = set()
    numeric = 0
    for key, row in rows.items():
        check(re.fullmatch(r"NCT[0-9]{8}", key), "invalid registry identifier")
        search = row["search"]
        nct_hits += bool(search["hits"])
        hits += search["hits"]
        ids.update(search["candidate_pmids"])
        references += bool(search["registered_pmids"])
        reported_ids.update(search["registered_pmids"])
        categories[CATEGORIES[row["quality"]]] += 1
        notices.update(n["notice"] for n in row["corrections"])
        reviews += bool(row["corrections"])
        figures = row["figures"]
        numeric += bool(figures.get("age_years"))
        reg = row["registry"]
        n, m = reg["n"][:-1], reg["means"][:-1]
        total = reg["means"][-1]
        check(sum(n) == reg["n"][-1], "counts do not partition total")
        check(abs(sum(c * (F(x) - F(total)) for c, x in zip(n, m))) > sum(n),
              "outside prespecified cohort")
        if row["quality"] not in {"arms", "subpopulation"}:
            continue
        positions = figures.get("registry_positions", [])
        if positions[:len(n)] != list(range(1, len(n) + 1)):
            continue
        check(figures["n"][:len(n)] == n, "group counts differ")
        is_match = compatible(n, figures["age_years"][:len(n)], total)
        check(is_match == row["published_calculation"]["compatible_with_total"],
              "independent interval calculation disagrees")
        fields += 1
        overlaps += is_match
    return dict(studies=len(rows), registry_references=references,
                unique_registry_pmids=len(reported_ids), europe_pmc_nonempty=nct_hits,
                europe_pmc_hits=hits, unique_europe_pmc_pmids=len(ids),
                review_categories=dict(sorted(categories.items())), age_values_recorded=numeric,
                complete_mean_profiles=fields, mean_intervals_overlap=overlaps,
                mean_intervals_disjoint=fields-overlaps, related_notice_studies=reviews,
                related_corrections=len(notices))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, help="local authorized result.json")
    args = parser.parse_args()
    s = json.loads(SUMMARY.read_text(encoding="utf-8"))
    check(sum(s["review_categories"].values()) == s["studies"] == 89, "cohort changed")
    check(s["mean_intervals_overlap"] + s["mean_intervals_disjoint"] ==
          s["complete_mean_profiles"] == 17, "mean comparison totals disagree")
    check(s["unique_europe_pmc_pmids"] <= s["europe_pmc_hits"] and
          s["related_notice_studies"] <= s["related_corrections"], "invalid counts")
    check(compatible([2, 3], ["10", "20"], "16"), "compatible example")
    check(compatible([1, 1], ["10", "12"], "12"), "closed boundary example")
    check(not compatible([1, 9], ["10.0", "20.0"], "15.0"), "weighting example")
    print("Public totals and synthetic rounding controls passed.")
    if args.private:
        rows = json.loads(args.private.read_text(encoding="utf-8"))
        check(summarize(rows) == s, "summary does not reproduce")
        print("Private review counts and interval comparisons reproduced.")


if __name__ == "__main__":
    main()
