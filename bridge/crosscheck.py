"""Bounded arithmetic cross-check of the SharedCoverage theorem, no external data."""
from itertools import product


def compare(n_a, n_b, yes_a, yes_b, private_a, private_b, shared):
    """Return (guaranteed higher A, possibly higher A) for a fixed review criterion."""
    inputs = n_a, n_b, yes_a, yes_b, private_a, private_b, shared
    if not all(type(i) is int and i >= 0 for i in inputs):
        raise ValueError("Expected nonnegative integers")
    if not n_a or not n_b:
        raise ValueError("A rate requires a positive denominator")
    if yes_a + private_a + shared > n_a or yes_b + private_b + shared > n_b:
        raise ValueError("Counts exceed cohort size")

    def higher(x, y, z):
        return (yes_b + y + z) * n_a < (yes_a + x + z) * n_b

    return (
        higher(0, private_b, 0) and higher(0, private_b, shared),
        higher(private_a, 0, 0) or higher(private_a, 0, shared),
    )


def cohorts(shared, limit):
    for size in range(max(1, shared), limit + 1):
        for known in range(size - shared + 1):
            for private in range(size - shared - known + 1):
                yield size, known, private


def crosscheck(limit=6):
    """Enumerate each feasible pair and all assignments of unresolved counts."""
    from fractions import Fraction
    pairs = assignments = 0
    for s in range(limit + 1):
        for (a, ya, ua), (b, yb, ub) in product(cohorts(s, limit), repeat=2):
            pairs += 1
            outcomes = [
                Fraction(ya + x + z, a) > Fraction(yb + y + z, b)
                for x, y, z in product(range(ua + 1), range(ub + 1), range(s + 1))
            ]
            assignments += len(outcomes)
            given = a, b, ya, yb, ua, ub, s
            if compare(*given) != (all(outcomes), any(outcomes)):
                raise RuntimeError(given)
    print(f"Agreement on {pairs} pairs and {assignments} assignments")


if __name__ == "__main__":
    crosscheck()
