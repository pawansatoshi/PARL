"""Path column generation with a rigorously rounded dual certificate."""

import time
from heapq import heappop, heappush
import random
import warnings
from scipy.optimize import linprog
from scipy.sparse import csc_matrix
from .refine import mip
from .verify import require


class Paths:
    def __init__(self, j):
        self.j = j
        self.arcs = j.data["network"]["arcs"]
        self.com = j.data["commodities"]["commodity_list"]
        self.n = len(self.com)
        self.price = [c["artificial_arc_cost"] * c["demand"] for c in self.com]
        self.adj = {v: [] for v in j.data["network"]["nodes"]}
        self.capacity = [a["capacity"] for a in self.arcs]
        for i, a in enumerate(self.arcs):
            require(i == a["arc_id"] and a["cost"] == 0)
            self.adj[a["from_node"]].append((a["to_node"], i))
        require(all(c["commodity_id"] == i for i, c in enumerate(self.com)))
        self.pool = {}
        self.seed()

    def seed(self):
        self.warm = {
            (c["commodity_id"], tuple(a["arc_id"] for a in c["path_arcs"]))
            for c in self.j.best["commodities"]
            if not c["rejected"]
        }
        for key in sorted(self.warm):
            self.pool[key] = 1

    def routes(self, prices):
        # All costs are nonnegative. Arc pruning uses only the unsplit demand.
        cache = {}
        for i, c in enumerate(self.com):
            s, t, d = c["origin"], c["destination"], c["demand"]
            if (s, d) not in cache:
                dist, paths = {s: 0}, {s: ()}
                q = [(0, s)]
                while q:
                    du, u = heappop(q)
                    if du != dist[u]:
                        continue
                    for v, a in self.adj[u]:
                        cand = du + prices[a]
                        if self.capacity[a] >= d and (v not in dist or cand < dist[v]):
                            dist[v] = cand
                            paths[v] = paths[u] + (a,)
                            heappush(q, (cand, v))
                cache[s, d] = dist, paths
            dist, paths = cache[s, d]
            if t in dist:
                yield i, paths[t], d * dist[t]

    def matrix(self):
        costs, cols = [], []
        for i, path in self.pool:
            costs.append(-self.price[i])
            cols.append([(i, 1)] + [(self.n + a, self.com[i]["demand"]) for a in path])
        return costs, cols, [1] * self.n + self.capacity

    def bound(self, ip, scale):
        # Lagrangian upper bound on routed revenue, independently of path pool.
        require(all(type(p) is int and p >= 0 for p in ip))
        upper = sum(p * c for p, c in zip(ip, self.capacity, strict=True))
        upper += sum(
            max(0, scale * self.price[i] - cost) for i, _, cost in self.routes(ip)
        )
        return sum(self.price) - upper // scale

    def pricing(self):
        for i, path, _ in self.routes([1] * len(self.arcs)):
            self.pool[i, path] = 1
        start = time.monotonic()
        for it in range(35):
            costs, cols, rhs = self.matrix()
            coords = [(r, k, d) for k, col in enumerate(cols) for r, d in col]
            ri, ci, values = zip(*coords)
            mat = csc_matrix((values, (ri, ci)), shape=(len(rhs), len(cols)))
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Unrecognized options.*")
                fit = linprog(
                    costs,
                    A_ub=mat,
                    b_ub=rhs,
                    method="highs-ds",
                    options={"threads": 1, "time_limit": 3.0},
                )
            require(fit.success)
            self.dual = [max(0.0, -v) for v in fit.ineqlin.marginals[self.n :]]
            old = len(self.pool)
            for i, path, cost in self.routes(self.dual):
                if self.price[i] - cost + fit.ineqlin.marginals[i] > 1e-7:
                    self.pool[i, path] = 1
            if old == len(self.pool) or time.monotonic() - start > 12:
                break
        scale = 10**7
        integers = [round(v * scale) for v in self.dual]
        self.j.record(
            "dual",
            prices=integers,
            scale=scale,
            lower=self.bound(integers, scale),
            iterations=it + 1,
        )
        print(
            "certified lower",
            self.bound(integers, scale),
            "paths",
            len(self.pool),
            flush=True,
        )
        return dict(
            columns=len(self.pool),
            iterations=it + 1,
            dual=integers,
            scale=scale,
            pool=[[k, list(p)] for k, p in self.pool],
        )

    def search(self, k):
        self.seed()
        rng = random.Random(698 + k)
        for _ in range([0, 4, 12, 20, 20, 30, 40, 55][k]):
            amplitude = [0.2, 0.2, 0.2, 0.2, 0.8, 1.7, 2.8, 4.0][k]
            costs = [
                max(0.001, p + rng.uniform(-amplitude, amplitude)) for p in self.dual
            ]
            for i, path, v in self.routes(costs):
                if v <= self.price[i] + self.com[i]["demand"] * (1 if k < 4 else 3):
                    self.pool[i, path] = 1
        self.j.record("paths", pool=[[i, list(p)] for i, p in self.pool], seed=698 + k)
        costs, cols, rhs = self.matrix()
        keys = list(self.pool)

        def offer(indices):
            total = sum(self.price) + sum(costs[m] for m in indices)
            if total >= self.j.score:
                return
            paths = dict(keys[m] for m in indices)
            out = []
            for i in range(self.n):
                path = [
                    {
                        "from": self.arcs[a]["from_node"],
                        "to": self.arcs[a]["to_node"],
                        "arc_id": a,
                    }
                    for a in paths.get(i, ())
                ]
                out.append(
                    dict(commodity_id=i, rejected=i not in paths, path_arcs=path)
                )
            self.j.offer(dict(objective_value=total, commodities=out))

        return mip(
            cols,
            costs,
            [0] * len(rhs),
            rhs,
            [x in self.warm for x in keys],
            13.0,
            698 + k,
            offer,
        )


def network(j, count):
    model = Paths(j)
    j.step("price-0", model.pricing)
    import json

    if not hasattr(model, "dual"):
        for path in sorted((j.root / "history").glob("*.json")):
            r = json.loads(path.read_bytes())
            if r["kind"] == "paths":
                model.pool.update({(k, tuple(route)): 1 for k, route in r["pool"]})
            if r["kind"] == "complete" and r["task"] == "price-0":
                stats = r["stats"]
                model.dual = [p / stats["scale"] for p in stats["dual"]]
                model.pool.update({(k, tuple(route)): 1 for k, route in stats["pool"]})
    for k in range(min(8, count)):
        if j.score < 4951:
            break
        j.step(f"pool-{k}", lambda: model.search(k))
