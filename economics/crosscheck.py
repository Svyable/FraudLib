#!/usr/bin/env python3
"""Brute-force checks of the five economics results, written without the Lean files.

Exact rational arithmetic, small cases only. Agreement here is evidence that the
statements say what the README says; the proofs are in Lean.
"""
from fractions import Fraction as F
from itertools import combinations, product
from math import comb


def planner():
    """Exact error by listing every draw, then greedy against every plan."""
    def mse(pops, plan):
        # joint draws are independent, so list the full product
        tot = F(0)
        count = 0
        groups = [list(combinations(p, k)) for p, k in zip(pops, plan)]
        for s in product(*groups):
            e = sum(F(len(p) * sum(x), len(x)) - sum(p) for p, x in zip(pops, s))
            tot += e * e
            count += 1
        return tot / count
    cases = 0
    for sizes in [(1, 4), (2, 5), (3, 4), (1, 2, 3), (2, 2, 4)]:
        truths = [[(1,) * a + (0,) * (n - a) for a in range(n + 1)] for n in sizes]
        plans = list(product(*[range(1, n + 1) for n in sizes]))
        worst = {k: max(mse(t, k) for t in product(*truths)) for k in plans}
        def v(n, k):
            return F(0) if n == k else F(n * n // 4 * (n - k), (n - 1) * k)
        for k in plans:
            assert worst[k] == sum(v(n, a) for n, a in zip(sizes, k))
        reach = {tuple(1 for _ in sizes)}
        while reach:
            nxt = set()
            for k in reach:
                assert all(worst[k] <= worst[q] for q in plans if sum(q) <= sum(k))
                gains = {j: v(sizes[j], k[j]) - v(sizes[j], k[j] + 1)
                         for j in range(len(sizes)) if k[j] < sizes[j]}
                for j in gains:                       # every way to break ties
                    if gains[j] == max(gains.values()):
                        nxt.add(k[:j] + (k[j] + 1,) + k[j + 1:])
                cases += 1
            reach = nxt
    return cases


def funding():
    cases = 0
    for lists in product(range(5), repeat=3):
        for r in (1, 2, 3):
            for u in range(sum(lists) + 2):
                if u > 6:
                    continue
                # number of units with each membership pattern
                pats = [p for p in product((0, 1), repeat=3) if 1 <= sum(p) <= r]
                states = {(0, 0, 0, 0)}
                for p in pats:
                    states = {tuple(a + c * b for a, b in zip(s, (*p, 1)))
                              for s in states for c in range(u + 1)
                              if s[3] + c <= u
                              and all(a + c * b <= t for a, b, t in zip(s, p, lists))}
                real = (*lists, u) in states
                rule = max(max(lists), -(-sum(lists) // r)) <= u <= sum(lists)
                assert real == rule, (lists, r, u)
                cases += 1
    return cases


def credit():
    cases, low = 0, {}
    for k in (1, 2, 3):
        for n in (1, 2, 3, 4):
            picks = list(product(range(n), repeat=k))
            for v in product(range(4), repeat=n):
                best = max(sum(v[j] for j in set(a)) for a in picks)
                for a in picks:
                    got = sum(v[j] for j in set(a))
                    def split(b, i):
                        return F(v[b[i]], b.count(b[i]))
                    def first(b, i):
                        return v[b[i]] if b[i] not in b[:i] else 0
                    def settled(pay):
                        return all(pay(a[:i] + (j,) + a[i + 1:], i) <= pay(a, i)
                                   for i in range(k) for j in range(n))
                    if settled(split):
                        assert k * best <= (2 * k - 1) * got
                        if best:
                            low[k] = min(low.get(k, F(1)), F(got, best))
                    if settled(first):
                        assert got == best
                    cases += 1
    assert low == {1: F(1), 2: F(2, 3), 3: F(3, 5)}, low
    return cases


def timing():
    cases = 0
    for h, r, c in [(10, 2, 24), (5, 0, 7), (3, 2, 1), (7, 6, 5)]:
        star = F(c, h - r)
        def harm(t, T):
            return h * T if t is None or T < t else h * t + c + r * (T - t)
        def best(T):
            return min(F(h * T), c + r * T)
        target = 2 - F(r, h)
        ends = [star * F(i, 12) for i in range(1, 400)]
        assert max(F(harm(star, T)) / best(T) for T in ends) == target
        for i in list(range(1, 60)) + [None]:
            t = None if i is None else star * F(i, 12)
            far = ends + ([star * 10 ** 4] if t is None else [t])
            ratio = max(F(harm(t, T)) / best(T) for T in far)
            assert ratio > target or t == star, (h, r, c, i)
            cases += 1
    return cases


def joint():
    """Best adaptive plan by dynamic programming over everything read so far."""
    cases = 0
    pays = [((0, 0), (-1, 1)), ((2, -3), (-1, 4), (0, 0)), ((5, 1), (0, 7), (3, 3))]
    for n in (1, 2, 3, 4):
        worlds = list(product((0, 1), repeat=n))
        for pay in pays:
            m = max(a[0] for a in pay) + max(a[1] for a in pay)
            b = max(sum(a) for a in pay)
            for cost in (0, F(1, 7), F(1, 3), 1, 3):
                def value(seen, may_finish):
                    left = [w for w in worlds if all(w[i] == x for i, x in seen.items())]
                    stop = max(sum(a[sum(w) % 2] for w in left) for a in pay)
                    if len(seen) == n:
                        return stop if may_finish else None
                    go = []
                    for i in range(n):
                        if i in seen:
                            continue
                        parts = [value({**seen, i: x}, may_finish) for x in (0, 1)]
                        if None not in parts:
                            go.append(sum(parts) - cost * len(left))
                    return max([stop] + go)
                full = 2 * value({}, True)
                assert full == 2 ** n * max(m - 2 * cost * n, b)
                assert 2 * value({}, False) == 2 ** n * b
                cases += 1
    return cases


for f in (planner, funding, credit, timing, joint):
    print(f"{f.__name__}: {f()} cases agree")
