"""One-dimensional bin packing. All bounds and constructive moves use integers."""

from random import Random
from itertools import accumulate


def first_fit(w, cap):
    bins, loads = [], []
    for i in sorted(range(len(w)), key=lambda i: -w[i]):
        for j, v in enumerate(loads):
            if v + w[i] <= cap:
                bins[j].append(i)
                loads[j] += w[i]
                break
        else:
            bins.append([i])
            loads.append(w[i])
    return bins


def bounds(w, c):
    """Volume, threshold, and prefix-weight bounds on bin count."""
    if not w or any(type(x) != int or not 0 < x <= c for x in w):
        raise ValueError("unsupported weights")
    v = sorted(w)
    p = [0, *accumulate(v)]
    n = len(w)
    lb = max((p[n] + c - 1) // c, sum(2 * x > c for x in w))
    if sum(v[:3]) > c and n >= 3:
        lb = max(lb, (n + 1) // 2)
    if n >= 4 and p[4] > c:
        # No bin can hold four items. At least n-2b triples are needed.
        t = max(i for i in range(n // 3 + 1) if p[3 * i] <= i * c)
        lb = max(lb, (n - t + 1) // 2)
    # Each item above c-k forces a separate bin inaccessible to items >= k.
    from bisect import bisect_left, bisect_right

    for k in set(v):
        if k * 2 <= c:
            j = bisect_right(v, c - k)
            lb = max(lb, n - j + (p[j] - p[bisect_left(v, k)] + c - 1) // c)
    if 4 * v[0] > c and v[-1] * 2 > c:
        # With no room for two small partners, maximize the chosen partner
        # greedily. The residue is componentwise minimal (see proof notes).
        small = [x for x in v if 2 * x <= c]
        big = [x for x in v if 2 * x > c]
        for x in reversed(big):
            j = bisect_right(small, c - x)
            if j:
                small.pop(j - 1)
        if small:
            lb = max(lb, len(big) + bounds(small, c))
    return lb


def triples(items, w, c, rng, limit):
    """Balance three sorted strata. Repair overloaded triples by stochastic exchanges."""
    k = len(items) // 3
    groups = [[i] for i in items[2 * k :]]
    for start in (0, k):
        groups.sort(key=lambda g: -sum(w[i] for i in g))
        for g, i in zip(groups, items[start : start + k]):
            g.append(i)
    load = [sum(w[i] for i in g) for g in groups]
    bad = {j for j, a in enumerate(load) if a > c}
    for step in range(limit):
        if not bad:
            return groups
        a = rng.choice(sorted(bad))
        excess = load[a] - c
        best = None
        # Sample a neighbourhood, prefer strictly less total overload.
        for _ in range(60):
            b = rng.randrange(k)
            if a == b or load[b] >= c:
                continue
            for i, x in enumerate(groups[a]):
                for j, y in enumerate(groups[b]):
                    diff = w[x] - w[y]
                    if diff <= 0:
                        continue
                    score = max(0, excess - diff) + max(0, load[b] + diff - c)
                    opt = (score, abs(2 * diff - load[a] + load[b]), b, i, j, diff)
                    if best is None or opt < best:
                        best = opt
            if best and best[0] == 0:
                break
        if best is None:
            return None
        cost, _, b, i, j, delta = best
        if cost > excess and step % 13:
            continue
        groups[a][i], groups[b][j] = groups[b][j], groups[a][i]
        load[a] -= delta
        load[b] += delta
        if load[a] <= c:
            bad.remove(a)
        if load[b] > c:
            bad.add(b)
    return groups if not bad else None


def solve(d, improve=True, seed=698):
    w, c = d["weights"], d["c"]
    if (
        d.get("conflicts")
        or d.get("problem_type", "1D-BPP") != "1D-BPP"
        or d["n"] != len(w)
    ):
        raise ValueError("only plain packing supported")
    lb = bounds(w, c)
    bins = first_fit(w, c)
    if improve and lb < len(bins) and max(w) * 2 <= c:
        rng = Random(seed)
        order = sorted(range(len(w)), key=w.__getitem__)
        # Any leftover pair fits. Try most triples first, then relax.
        for t in range(min(len(w) // 3, len(w) - 2 * lb + 1), 0, -1):
            if t + (len(w) - 3 * t + 1) // 2 >= len(bins):
                break
            if sum(w[i] for i in order[: 3 * t]) > t * c:
                continue
            g = triples(order[: 3 * t], w, c, rng, 1200)
            if g:
                bins = g + [order[i : i + 2] for i in range(3 * t, len(w), 2)]
                break
    return {"bins": bins, "objective_value": len(bins)}
