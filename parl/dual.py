"""Demand-specific Lagrange prices. Validation is integer-only and independent of LP quality."""

import json
from pathlib import Path
from heapq import heappop, heappush
import warnings, resource
from .verify import require
from .refine import Journal
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


def routes(d, prices):
    adj = {u: [] for u in d["network"]["nodes"]}
    for i, a in enumerate(d["network"]["arcs"]):
        adj[a["from_node"]].append((i, a["to_node"], a["capacity"]))
    for i, c in enumerate(d["commodities"]["commodity_list"]):
        source, target, w = c["origin"], c["destination"], c["demand"]
        dist = {source: 0}
        q = [(0, source, ())]
        while q:
            cost, u, path = heappop(q)
            if cost != dist[u]:
                continue
            if u == target:
                yield i, path, cost
                break
            for e, v, cap in adj[u]:
                alt = cost + prices[e][w - 1]
                if w <= cap and (v not in dist or alt < dist[v]):
                    dist[v] = alt
                    heappush(q, (alt, v, path + (e,)))


def lower(d, price, scale):
    """Independent integer certificate with all-pairs Floyd-Warshall and unbounded knapsack."""
    arcs = d["network"]["arcs"]
    com = d["commodities"]["commodity_list"]
    nodes = d["network"]["nodes"]
    require(nodes == list(range(len(nodes))) and type(scale) is int and scale > 0)
    require(len(arcs) == len(price) and all(a["cost"] == 0 for a in arcs))
    require(
        all(len(v) == 5 and all(type(x) is int and x >= 0 for x in v) for v in price)
    )
    n = len(nodes)
    slack = 0
    for a, p in zip(arcs, price):
        dp = [0]
        for k in range(1, a["capacity"] + 1):
            dp.append(
                max([dp[-1]] + [dp[k - w] + p[w - 1] for w in range(1, min(k, 5) + 1)])
            )
        slack += dp[-1]
    loss = -slack
    require(all(1 <= c["demand"] <= 5 for c in com))
    for w in range(1, 6):
        # Truncating distances at a sufficiently large outside option is safe.
        inf = (
            1
            + sum(p[w - 1] for p in price)
            + max(c["artificial_arc_cost"] * w for c in com) * scale
        )
        dist = [[inf if i != j else 0 for i in nodes] for j in nodes]
        for a, p in zip(arcs, price):
            i, j = a["from_node"], a["to_node"]
            if w <= a["capacity"]:
                dist[i][j] = min(dist[i][j], p[w - 1])
        for k in nodes:
            for row in dist:
                old = row[k]
                for j in nodes:
                    row[j] = min(row[j], old + dist[k][j])
        for c in com:
            if c["demand"] == w:
                loss += min(
                    c["artificial_arc_cost"] * w * scale,
                    dist[c["origin"]][c["destination"]],
                )
    return -(-loss // scale)


def solve(j):
    d = j.data
    arcs = d["network"]["arcs"]
    com = d["commodities"]["commodity_list"]
    n = len(com)
    m = len(arcs)

    # z[e] is above every unbounded knapsack load of prices, one per arc.
    def patterns(cap, start=1):
        if not cap:
            yield []
        for w in range(start, min(5, cap) + 1):
            for p in patterns(cap - w, w):
                yield [w] + p

    rows = []
    rhs = []

    def add(xs, b):
        rows.extend((len(rhs), i, v) for i, v in xs)
        rhs.append(b)

    for e, a in enumerate(arcs):
        for p in patterns(a["capacity"]):
            add([(n + e, -1)] + [(n + m + 5 * e + w - 1, 1) for w in p], 0)
    prices = [[1] * 5 for _ in arcs]
    seen = set()
    best = 0
    for it in range(25):
        before = len(rhs)
        for i, path, _ in routes(d, prices):
            if (i, path) in seen:
                continue
            seen.add((i, path))
            c = com[i]
            w = c["demand"]
            add(
                [(i, -1)] + [(n + m + 5 * e + w - 1, -1) for e in path],
                -w * c["artificial_arc_cost"],
            )
        if before == len(rhs):
            break
        ri, ci, x = zip(*rows)
        mat = coo_matrix((x, (ri, ci)), shape=(len(rhs), n + 6 * m)).tocsc()
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Unrecognized options.*")
            fit = linprog(
                [1] * (n + m) + [0] * (5 * m),
                A_ub=mat,
                b_ub=rhs,
                method="highs-ds",
                options={"time_limit": 2.0, "threads": 1},
            )
        require(fit.success)
        prices = fit.x[n + m :].reshape((m, 5)).clip(0).tolist()
        scale = 10**7
        ip = [[round(v * scale) for v in row] for row in prices]
        value = lower(d, ip, scale)
        if value > best:
            j.record("integer_dual", lower=value, prices=ip, scale=scale, iteration=it)
            best = value
            print("lower", it, best, flush=True)
    return dict(iterations=it + 1, paths=len(seen), lower=best)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (65, 70))
    j = Journal("barnhart2000", Path("runs/refine"), Path("data/open"))
    j.step("knapsack-dual-0", lambda: solve(j))
