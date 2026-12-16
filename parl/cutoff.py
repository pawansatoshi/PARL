"""Try to refute the published cost with an explicit strict objective cutoff."""

import json
from pathlib import Path
import resource
from .refine import Journal, mip
from .paths import Paths


def test_cut(j, model, routes, k):
    model.pool = {key: 1 for key in sorted(routes)}
    model.seed()
    costs, cols, rhs = model.matrix()
    keys = list(model.pool)
    target = sum(model.price) - 4950
    for col, c in zip(cols, costs):
        col.append((len(rhs), -c))

    def save(indices):
        chosen = dict(keys[i] for i in indices)
        score = sum(model.price) + sum(costs[i] for i in indices)
        if score > 4950 or score >= j.score:
            return
        commands = []
        for i in range(model.n):
            path = [
                {
                    "from": model.arcs[a]["from_node"],
                    "to": model.arcs[a]["to_node"],
                    "arc_id": a,
                }
                for a in chosen.get(i, ())
            ]
            commands.append(
                dict(commodity_id=i, rejected=i not in chosen, path_arcs=path)
            )
        j.offer(dict(objective_value=score, commodities=commands))

    return mip(
        cols,
        costs,
        [0] * len(rhs) + [target],
        rhs + [sum(model.price)],
        [x in model.warm for x in keys],
        12.0,
        698 + k,
        save,
    )


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (55, 60))
    resource.setrlimit(resource.RLIMIT_AS, (2500 * 2**20,) * 2)
    j = Journal("barnhart2000", Path("runs/refine"), Path("data/open"))
    model = Paths(j)
    route_sets = {}
    for f in (j.root / "history").glob("*.json"):
        rec = json.loads(f.read_bytes())
        if rec["kind"] == "paths":
            route_sets[rec["task"]] = {(i, tuple(path)) for i, path in rec["pool"]}
    for k in [4, 5, 7]:
        j.step(
            "strict-4950-" + str(k),
            lambda: test_cut(j, model, route_sets["pool-" + str(k)], k),
        )
