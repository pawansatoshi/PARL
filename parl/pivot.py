"""Exact-cover branching on mandatory rows only. Singletons complete optional rows."""

from pathlib import Path
import resource, time, random
from .refine import Journal


def search(j, seed):
    d = j.data
    cost, cols = d["cost_vector"], d["constraint_matrix_A"]["columns"]
    n = d["dimensions"]["num_rows"]
    singleton = {}
    for i in sorted(range(len(cols)), key=lambda i: -cost[i]):
        if len(cols[i]) == 1:
            singleton[cols[i][0]] = i
    hard = set(range(n)) - set(singleton)
    required = sum(1 << v for v in hard)
    masks = [sum(1 << v for v in c) for c in cols]
    rng = random.Random(seed + 698)

    def priority(i):
        c = cols[i]
        k = len(hard.intersection(c))
        soft = len(c) - k
        # Favor columns with a high fraction of mandatory rows. Remaining
        # singleton costs are charged only at leaves.
        return (
            (
                soft * [1, 2, 3, 1, 5, 2][seed % 6]
                + cost[i] / [40, 25, 15, 30, 8, 55][seed % 6]
                + 0.2
            )
            * rng.uniform(0.7, 1.3)
            / k
        )

    ids = sorted(
        [i for i, c in enumerate(cols) if not hard.isdisjoint(c)], key=priority
    )
    rows = [0] * n
    for r, i in enumerate(ids):
        for v in cols[i]:
            rows[v] |= 1 << r
    bans = [0] * len(cols)
    for i in ids:
        for v in cols[i]:
            bans[i] |= rows[v]
    end = time.monotonic() + 4.0
    nodes = leaves = 0
    best = {}
    path = []

    def dfs(unused, active, spent, depth):
        nonlocal nodes, leaves
        nodes += 1
        if spent >= j.score or spent >= best.get(unused, 10**9):
            return
        best[unused] = spent
        left = unused & required
        if not left:
            leaves += 1
            selection = set(path)
            for v, i in singleton.items():
                if unused >> v & 1:
                    selection.add(i)
            total = sum(cost[i] for i in selection)
            if total < j.score:
                j.offer(
                    dict(
                        objective_value=total,
                        selected_rotations=sorted(selection),
                        variable_values={
                            str(i): int(i in selection) for i in range(len(cols))
                        },
                    )
                )
            return
        size = len(ids) + 1
        while left:
            bit = left & -left
            left -= bit
            group = rows[bit.bit_length() - 1] & active
            if not group:
                return
            count = group.bit_count()
            if count < size:
                options, size = group, count
        trials = 0
        while options and time.monotonic() < end and nodes < 250000:
            bit = options & -options
            options -= bit
            i = ids[bit.bit_length() - 1]
            path.append(i)
            dfs(unused ^ masks[i], active & ~bans[i], spent + cost[i], depth + 1)
            path.pop()
            trials += 1
            if trials >= [4, 9, 15, 30][min(depth, 3)]:
                break

    dfs((1 << n) - 1, (1 << len(ids)) - 1, 0, 0)
    return dict(nodes=nodes, leaves=leaves, seed=seed + 698, required=len(hard))


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (2200 * 2**20,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (65, 68))
    j = Journal("hoffman1993", Path("runs/refine"), Path("data/open"))
    for k in range(12):
        j.step("pivot-" + str(k), lambda: search(j, k))
