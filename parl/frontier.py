"""Agent-generated offline experiments for public FrontierOR problem families."""

import argparse
import json
import random
import time
from collections import deque
from fractions import Fraction
from pathlib import Path

try:
    from . import packing
except ImportError:
    import packing  # standalone folder


def crew(d, improve, deadline):
    """Algorithm X. Merge equal columns only in the absence of base constraints."""
    n = d["dimensions"]["num_rows"]
    costs = d["cost_vector"]
    cols = d["constraint_matrix_A"]["columns"]
    bases = d.get("base_constraints") if d["has_base_constraints"] else None
    if (
        any(c < 0 for c in costs)
        or not all(cols)
        or (d["has_base_constraints"] and not bases)
    ):
        raise ValueError("unsupported crew data")
    masks = [sum(1 << i for i in col) for col in cols]
    ids = sorted(range(len(cols)), key=lambda j: (costs[j] / len(cols[j]), j))
    if not bases:
        ids = list({masks[j]: j for j in reversed(ids)}.values())[::-1]
    rows = [0] * n
    for r, j in enumerate(ids):
        for i in cols[j]:
            rows[i] |= 1 << r
    best, optimum, seen = None, float("inf"), {}
    visits = 0

    def feasible(path):
        if not bases:
            return True
        return all(
            Fraction(str(lo))
            <= sum(Fraction(str(row[j])) for j in path)
            <= Fraction(str(hi))
            for row, lo, hi in zip(
                bases["D_matrix"]["rows"],
                bases["lower_bounds_d1"],
                bases["upper_bounds_d2"],
                strict=True,
            )
        )

    def dfs(left, active, path, cost):
        nonlocal best, optimum, visits
        visits += 1
        if (
            visits > 80000
            or time.monotonic() > deadline
            or (not improve and best is not None)
        ):
            return
        if cost >= optimum or (not bases and cost >= seen.get(left, float("inf"))):
            return
        if not left:
            if feasible(path):
                best, optimum = path, cost
            return
        if not bases:
            seen[left] = cost
        choices = min(
            (rows[i] & active for i in range(n) if left >> i & 1), key=int.bit_count
        )
        while choices and visits < 80000 and time.monotonic() < deadline:
            bit = choices & -choices
            choices -= bit
            j = ids[bit.bit_length() - 1]
            nxt = active
            for i in cols[j]:
                nxt &= ~rows[i]
            dfs(left ^ masks[j], nxt, path + [j], cost + costs[j])
            if not improve and best is not None:
                break

    # Sparse covers benefit from an exact reduced set-partitioning MIP.
    # Never trust floating point feasibility, even if the solver reports success.
    if (
        improve
        and not bases
        and len(ids) > 100
        and sum(len(cols[j]) for j in ids) < 6 * len(ids)
    ):
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import csc_matrix
        from itertools import accumulate

        a = csc_matrix(
            (
                np.ones(sum(len(cols[j]) for j in ids)),
                [i for j in ids for i in cols[j]],
                list(accumulate((len(cols[j]) for j in ids), initial=0)),
            ),
            shape=(n, len(ids)),
        )
        import warnings

        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="Unrecognized options detected.*threads"
            )
            r = milp(
                [costs[j] for j in ids],
                integrality=1,
                bounds=Bounds(0, 1),
                constraints=LinearConstraint(a, 1, 1),
                options={
                    "time_limit": max(0.01, min(2.0, deadline - time.monotonic())),
                    "threads": 1,
                    "mip_rel_gap": 0.0,
                },
            )
        if r.x is not None:
            trial = [j for j, x in zip(ids, r.x) if x > 0.5]
            if sorted(i for j in trial for i in cols[j]) == list(range(n)):
                best, optimum = trial, sum(costs[j] for j in trial)
    dfs((1 << n) - 1, (1 << len(ids)) - 1, [], 0)
    if best is None:
        raise ValueError("no cover found within budget")
    used = set(best)
    return dict(
        objective_value=optimum,
        selected_rotations=sorted(best),
        variable_values={str(j): int(j in used) for j in range(len(cols))},
    )


def orienteer(d, improve, deadline, seed):
    n, budget, depot = d["n"], d["t0"], d["depot"]
    prize = [0] + [d["prizes"][str(i)] for i in range(1, n + 1)]
    dist = [[0] * (n + 1) for _ in range(n + 1)]
    for key, v in d["travel_times"].items():
        i, j = map(int, key[1:-1].split(","))
        dist[i][j] = dist[j][i] = v
    nodes = set(range(1, n + 1)) - {depot}

    def length(path):
        return sum(dist[i][j] for i, j in zip(path, path[1:]))

    def quality(path):
        return sum(prize[i] for i in path), -length(path)

    def insert(path):
        remaining = nodes - set(path)
        # Maintain best insertion edge by city, refreshing only removed edges.
        cache = {}
        cost = length(path)
        while remaining and time.monotonic() < deadline:
            best = None
            for k in sorted(remaining):
                if k not in cache:
                    cache[k] = min(
                        (dist[i][k] + dist[k][j] - dist[i][j], i, j)
                        for i, j in zip(path, path[1:])
                    )
                delta, i, j = cache[k]
                if delta + cost <= budget:
                    key = (prize[k] / max(0.25, delta), -delta, prize[k], k)
                    if best is None or key > best:
                        best = key
            if not best:
                break
            k = best[-1]
            delta, i, j = cache[k]
            path.insert(path.index(i) + 1, k)
            remaining.remove(k)
            cost += delta
            for u in remaining:
                if cache[u][1:] == (i, j):
                    del cache[u]
                else:
                    cache[u] = min(
                        cache[u],
                        (dist[i][u] + dist[u][k] - dist[i][k], i, k),
                        (dist[k][u] + dist[u][j] - dist[k][j], k, j),
                    )
        return path

    def shorten(path):
        for _ in range(12):
            if time.monotonic() > deadline:
                break
            delta, a, b = min(
                (
                    (
                        dist[path[i - 1]][path[j]]
                        + dist[path[i]][path[j + 1]]
                        - dist[path[i - 1]][path[i]]
                        - dist[path[j]][path[j + 1]],
                        i,
                        j,
                    )
                    for i in range(1, len(path) - 2)
                    for j in range(i + 1, len(path) - 1)
                ),
                default=(0, 0, 0),
            )
            if delta >= 0:
                break
            path[a : b + 1] = reversed(path[a : b + 1])
        return path

    rng = random.Random(seed)
    tour = insert([depot, depot])
    if len(tour) < 4:
        tour = min(
            ([depot, i, j, depot] for i in nodes for j in nodes if i < j), key=length
        )
        if length(tour) > budget:
            raise ValueError("no feasible starting triangle")
    if improve and n <= 27:
        # Label dominance on (mask,last). Nonmetric travel times are allowed.
        memo = {}

        def visit(path, mask, t, gain):
            nonlocal tour
            if time.monotonic() > deadline or len(memo) >= 180000:
                return
            i = path[-1]
            if memo.get((mask, i), budget + 1) <= t:
                return
            memo[mask, i] = t
            if (
                len(path) >= 3
                and t + dist[i][depot] <= budget
                and (gain, -t - dist[i][depot]) > quality(tour)
            ):
                tour = path + [depot]
            for j in nodes:
                if not (mask >> j) & 1 and t + dist[i][j] <= budget:
                    visit(path + [j], mask | 1 << j, t + dist[i][j], gain + prize[j])

        visit([depot], 0, 0, 0)
    elif improve:
        for _ in range(70):
            if time.monotonic() > deadline:
                break
            path = tour.copy()
            pos = rng.randrange(1, len(path) - 1)
            del path[pos : min(pos + rng.randint(1, 12), len(path) - 1)]
            path = insert(shorten(path))
            if (
                len(path) >= 4
                and length(path) <= budget
                and quality(path) > quality(tour)
            ):
                tour = path
    return dict(
        tour=tour,
        edges=[[i, j] for i, j in zip(tour, tour[1:])],
        visited_nodes=tour[:-1],
        objective_value=quality(tour)[0],
    )


def network(d, improve, deadline, seed):
    """Start with the published reject-all example. Route unsplit demands by residual BFS."""
    arcs = d["network"]["arcs"]
    coms = d["commodities"]["commodity_list"]
    if any(a["cost"] for a in arcs):
        raise ValueError("nonzero physical cost")
    adj = {i: [] for i in d["network"]["nodes"]}
    for a in arcs:
        adj[a["from_node"]].append((a["to_node"], a["arc_id"]))

    def price(c):
        return c["artificial_arc_cost"] * c["demand"]

    pool = {}
    best, result = sum(map(price, coms)), {}
    rng = random.Random(seed)
    for attempt in range(64 if improve else 0):
        if time.monotonic() > deadline:
            break
        cap = {a["arc_id"]: a["capacity"] for a in arcs}
        for v in adj.values():
            rng.shuffle(v)
        paths, cost = {}, 0
        order = sorted(
            coms,
            key=lambda c: -price(c) * (1 if not attempt else rng.uniform(0.45, 1.55)),
        )
        for c in order:
            s, t = c["origin"], c["destination"]
            queue, pred = deque([s]), {s: None}
            while queue and t not in pred:
                i = queue.popleft()
                for j, a in adj[i]:
                    if cap[a] >= c["demand"] and j not in pred:
                        pred[j] = i, a
                        queue.append(j)
            if t not in pred:
                cost += price(c)
                continue
            path = []
            while t != s:
                i, a = pred[t]
                path.append({"from": i, "to": t, "arc_id": a})
                cap[a] -= c["demand"]
                t = i
            k = c["commodity_id"]
            paths[k] = path[::-1]
            pool[k, tuple(e["arc_id"] for e in paths[k])] = paths[k]
        if cost < best:
            best, result = cost, paths
    if pool and time.monotonic() + 0.5 < deadline:
        # Recombine distinct feasible paths from independent greedy traversals.
        # Binary columns consume a commodity slot and demand on every path arc.
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import csc_matrix
        import warnings

        off = len(coms)
        idx = {a["arc_id"]: off + j for j, a in enumerate(arcs)}
        rhs = [1] * off + [a["capacity"] for a in arcs]
        position = {c["commodity_id"]: j for j, c in enumerate(coms)}
        costs, values, rows, ptr = [], [], [], [0]
        for k, path in pool:
            c = coms[position[k]]
            costs.append(-price(c))
            rows.append(position[k])
            values.append(1)
            for arc in path:
                rows.append(idx[arc])
                values.append(c["demand"])
            ptr.append(len(values))
        mat = csc_matrix((values, rows, ptr), shape=(len(rhs), len(pool)))
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="Unrecognized options detected.*threads"
            )
            fit = milp(
                costs,
                integrality=1,
                bounds=Bounds(0, 1),
                constraints=LinearConstraint(mat, 0, rhs),
                options={
                    "threads": 1,
                    "time_limit": max(0.01, min(deadline - time.monotonic(), 2.0)),
                    "mip_rel_gap": 0.0,
                },
            )
        if fit.x is not None:
            chosen = np.array(fit.x > 0.5, dtype=int)
            cost = sum(map(price, coms)) + int(chosen @ costs)
            if cost < best and np.all(mat @ chosen <= rhs):
                best = cost
                result = {k: pool[k, path] for (k, path), x in zip(pool, chosen) if x}
    return dict(
        objective_value=best,
        commodities=[
            dict(commodity_id=i, rejected=i not in result, path_arcs=result.get(i, []))
            for i in (c["commodity_id"] for c in coms)
        ],
    )


def solve(slug, data, improve=True, seconds=5, seed=698):
    end = time.monotonic() + seconds
    if slug == "wei2020":
        return packing.solve(data, improve, seed)
    if slug == "hoffman1993":
        return crew(data, improve, end)
    if slug == "fischetti1998":
        return orienteer(data, improve, end, seed)
    if slug == "barnhart2000":
        return network(data, improve, end, seed)
    raise ValueError("unknown problem")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--problem", required=True)
    p.add_argument("--instance", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--time-limit", type=int, required=True)
    args = p.parse_args()
    data = json.loads(args.instance.read_bytes())
    ans = solve(args.problem, data, seconds=max(0.01, args.time_limit - 3))
    args.output.write_text(json.dumps(ans, allow_nan=False))
