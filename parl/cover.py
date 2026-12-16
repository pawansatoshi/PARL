"""Integer covering with variable elimination by rotation length and cost."""

from .refine import Journal
from pathlib import Path
from ortools.sat.python import cp_model as cp
import resource


def sat(j, k):
    d = j.data
    cols = d["constraint_matrix_A"]["columns"]
    cost = d["cost_vector"]
    chosen = set(j.best["selected_rotations"])
    limit = [40, 70, 110, 140, 180, 200][k]
    useful = [
        i
        for i, c in enumerate(cols)
        if i in chosen or (cost[i] <= limit and len(c) <= 10 + k)
    ]
    model = cp.CpModel()
    x = {i: model.new_bool_var("") for i in useful}
    rows = [[] for _ in range(d["dimensions"]["num_rows"])]
    for i in useful:
        for r in cols[i]:
            rows[r].append(x[i])
        model.add_hint(x[i], int(i in chosen))
    for r in rows:
        model.add_exactly_one(r)
    total = sum(cost[i] * x[i] for i in useful)
    model.add(total < j.score)
    model.minimize(total)

    class Callback(cp.CpSolverSolutionCallback):
        def on_solution_callback(self):
            trial = {i for i in useful if self.value(x[i])}
            j.offer(
                dict(
                    objective_value=sum(cost[i] for i in trial),
                    selected_rotations=sorted(trial),
                    variable_values={str(i): int(i in trial) for i in range(len(cols))},
                )
            )

    solver = cp.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 698 + k
    solver.parameters.max_time_in_seconds = 7
    solver.parameters.max_deterministic_time = 4.0
    solver.parameters.linearization_level = 0 if k % 2 == 0 else 1
    status = solver.solve(model, Callback())
    return dict(
        columns=len(useful),
        status=solver.status_name(status),
        branches=solver.num_branches,
    )


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (3 * 2**30,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (60, 62))
    j = Journal("hoffman1993", Path("runs/refine"), Path("data/open"))
    for k in range(6):
        j.step(f"sat-{k}", lambda: sat(j, k))
