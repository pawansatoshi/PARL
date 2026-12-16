"""Independent witness validators. Never import solver functions."""

from collections import Counter
from fractions import Fraction
from functools import cache
from itertools import accumulate
from math import ceil


def require(test):
    if not test:
        raise ValueError("witness rejected")


def packing_lb(d):
    """Independent lower bound using mandatory order statistics, not greedy matching."""
    c = d["c"]
    w = sorted(d["weights"])
    n = len(w)
    bound = ceil(Fraction(sum(w), c))
    for k in {1, c // 2, *w}:
        if 0 < 2 * k <= c:
            units = sum(c if x > c - k else x if x >= k else 0 for x in w)
            bound = max(bound, (units + c - 1) // c)
    if n >= 3 and sum(w[:3]) > c:
        bound = max(bound, (n + 1) // 2)
    if 4 * w[0] > c:
        heavy = [x for x in w if 2 * x > c]
        # Each big bin has at most one small partner. At each threshold
        # count small items above it minus even the possible partner slots.
        forced = []
        for i, x in enumerate((x for x in reversed(w) if 2 * x <= c), 1):
            missing = i - sum(x + h <= c for h in heavy)
            if missing > len(forced):
                forced.extend([x] * (missing - len(forced)))
        prefix = list(accumulate(reversed(forced), initial=0))
        t = max(i for i in range(len(forced) // 3 + 1) if prefix[3 * i] <= c * i)
        bound = max(bound, len(heavy) + (len(forced) - t + 1) // 2)
    return bound


def check(slug, d, s):
    if slug == "wei2020":
        bins = s["bins"]
        require(all(b and all(type(i) is int for i in b) for b in bins))
        require(sorted(i for b in bins for i in b) == list(range(d["n"])))
        require(all(sum(d["weights"][i] for i in b) <= d["c"] for b in bins))
        require(not d.get("conflicts") and d.get("problem_type", "1D-BPP") == "1D-BPP")
        v = len(bins)
        require(packing_lb(d) <= v)
    elif slug == "fischetti1998":
        t = s["tour"]
        require(len(t) >= 4 and t[0] == t[-1] == d["depot"])
        require(all(type(i) is int and 1 <= i <= d["n"] for i in t))
        require(
            len(set(t)) == len(t) - 1 and sorted(t[:-1]) == sorted(s["visited_nodes"])
        )
        edges = [sorted(pair) for pair in zip(t, t[1:])]
        require(sorted(edges) == sorted(sorted(e) for e in s["edges"]))
        require(sum(d["travel_times"][f"({i},{j})"] for i, j in edges) <= d["t0"])
        v = sum(d["prizes"][str(i)] for i in t[:-1])
    elif slug == "hoffman1993":
        a = s["selected_rotations"]
        n = d["dimensions"]["num_cols"]
        require(len(set(a)) == len(a) and all(type(i) is int and 0 <= i < n for i in a))
        require(s["variable_values"] == {str(i): int(i in a) for i in range(n)})
        require(
            Counter(k for i in a for k in d["constraint_matrix_A"]["columns"][i])
            == Counter(range(d["dimensions"]["num_rows"]))
        )
        if d["has_base_constraints"]:
            b = d["base_constraints"]
            for i in range(b["num_bases"]):
                x = sum(Fraction(str(b["D_matrix"]["rows"][i][j])) for j in a)
                require(
                    Fraction(str(b["lower_bounds_d1"][i]))
                    <= x
                    <= Fraction(str(b["upper_bounds_d2"][i]))
                )
        v = sum(d["cost_vector"][i] for i in a)
    elif slug == "barnhart2000":
        arcs = {a["arc_id"]: a for a in d["network"]["arcs"]}
        c = {q["commodity_id"]: q for q in d["commodities"]["commodity_list"]}
        require(sorted(x["commodity_id"] for x in s["commodities"]) == sorted(c))
        flow, v = Counter(), 0
        for r in s["commodities"]:
            q = c[r["commodity_id"]]
            require(type(r["rejected"]) is bool)
            if r["rejected"]:
                require(r["path_arcs"] == [])
                v += q["demand"] * q["artificial_arc_cost"]
            else:
                u = q["origin"]
                seen = {u}
                for e in r["path_arcs"]:
                    a = arcs[e["arc_id"]]
                    require(
                        u == e["from"] == a["from_node"] and e["to"] == a["to_node"]
                    )
                    u = e["to"]
                    require(u not in seen)
                    seen.add(u)
                    flow[e["arc_id"]] += q["demand"]
                    v += q["demand"] * a["cost"]
                require(u == q["destination"])
        require(all(flow[i] <= a["capacity"] for i, a in arcs.items()))
    else:
        raise ValueError("unknown problem")
    require(type(s["objective_value"]) in (int, float) and s["objective_value"] == v)
    return v


def schedule_oracle(jobs, m):
    """Subset partition DP, independent of lab's incumbent-based assignment search."""
    weights = [
        sum(x for i, x in enumerate(jobs) if mask >> i & 1)
        for mask in range(1 << len(jobs))
    ]

    @cache
    def dp(mask, k):
        if k == 1 or not mask:
            return weights[mask]
        best = weights[mask]
        part = mask
        while part:
            if part & -mask and weights[part] < best:
                best = min(best, max(weights[part], dp(mask ^ part, k - 1)))
            part = (part - 1) & mask
        return best

    return dp(len(weights) - 1, m)


def chain_oracle(n):
    """Iterative deepening with admissible maximum-doubling bound."""

    def feasible(c, r):
        if c[-1] == n:
            return True
        if not r or c[-1] << r < n:
            return False
        for i, x in enumerate(c):
            for y in c[: i + 1]:
                if c[-1] < x + y <= n and feasible(c + [x + y], r - 1):
                    return True
        return False

    return next(k for k in range(n) if feasible([1], k))


def replay_fraction(start, targets, limit, program):
    """Second interpreter. Undefined registers are absent. Exact division via fractions."""
    import operator
    import json

    ops = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.truediv,
    }
    state = dict(enumerate(map(Fraction, start)))
    values = set(state.values())
    require(
        len(program) <= 4096
        and len(json.dumps(program, separators=(",", ":")).encode()) <= 131072
    )
    for op, i, j, k in program:
        require(all(type(x) is int and 0 <= x < 48 for x in [i, j, k]))
        require(op in ops and i in state and j in state)
        z = ops[op](state[i], state[j])
        require(z.denominator == 1 and 1 <= z <= limit)
        state[k] = z
        values.add(z)
    require(set(targets) <= values)
    return len(program)
