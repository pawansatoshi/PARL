import itertools
import json
import tempfile
import unittest
from pathlib import Path
from collections import deque
from parl import lab, packing, elf, cycle, frontier, verify, proximity, experiments


def exhaustive(weights, c):
    # Enumerate every possible bin containing index zero, then recurse.
    if not weights:
        return 0
    tail = range(1, len(weights))
    return min(
        1 + exhaustive([weights[i] for i in tail if i not in chosen], c)
        for k in range(len(weights))
        for chosen in itertools.combinations(tail, k)
        if weights[0] + sum(weights[i] for i in chosen) <= c
    )


def overwrite_oracle(start, targets, limit):
    # Includes discards and explicit persistent coverage on a reduced register file.
    q = deque([(tuple(sorted(start)), frozenset(start), 0)])
    seen = set()
    while q:
        mem, covered, depth = q.popleft()
        if set(targets) <= covered:
            return depth
        if (mem, covered) in seen:
            continue
        seen.add((mem, covered))
        for a, b in itertools.product(mem, repeat=2):
            for x in [a + b, a - b, a * b, a // b if a % b == 0 else 0]:
                if not 1 <= x <= limit:
                    continue
                for i in range(len(mem) + 1):
                    state = set(mem[:i] + (x,) + mem[i + 1 :])
                    q.append((tuple(sorted(state)), covered | {x}, depth + 1))


class Frontier(unittest.TestCase):
    def test_bounds_exhaustive(self):
        for w in itertools.combinations_with_replacement(range(1, 8), 6):
            d = dict(n=len(w), weights=w, c=7)
            opt = exhaustive(w, 7)
            self.assertLessEqual(verify.packing_lb(d), opt)
            self.assertLessEqual(packing.bounds(w, 7), opt)
            self.assertGreaterEqual(verify.check("wei2020", d, packing.solve(d)), opt)

    def test_packing_controls(self):
        d = dict(n=3, weights=[3, 3, 2], c=5)
        for b in ([[0, 1], [2]], [[0], [1], [1]], [[0], [2]], [[0], [1, 2], []]):
            with self.assertRaises(ValueError):
                verify.check("wei2020", d, dict(bins=b, objective_value=len(b)))
        with self.assertRaises(ValueError):
            packing.solve(dict(d, conflicts=[[0, 2]]))

    def test_crew(self):
        d = dict(
            dimensions=dict(num_rows=2, num_cols=3),
            cost_vector=[1, 1, 1],
            constraint_matrix_A={"columns": [[0], [1], [0, 1]]},
            has_base_constraints=True,
            base_constraints=dict(
                num_bases=1,
                D_matrix={"rows": [[0.1, 0.2, 1.0]]},
                lower_bounds_d1=[0.3],
                upper_bounds_d2=[0.4],
            ),
        )
        s = frontier.solve("hoffman1993", d)
        self.assertEqual(verify.check("hoffman1993", d, s), 2)
        s["selected_rotations"] = [2]
        with self.assertRaises(ValueError):
            verify.check("hoffman1993", d, s)

    def test_nonmetric_tour(self):
        d = dict(
            n=4,
            depot=1,
            t0=4,
            prizes={"1": 0, "2": 1, "3": 9, "4": 1},
            travel_times={
                "(1,2)": 1,
                "(1,3)": 6,
                "(1,4)": 1,
                "(2,3)": 1,
                "(2,4)": 1,
                "(3,4)": 1,
            },
        )
        s = frontier.solve("fischetti1998", d)
        self.assertEqual(verify.check("fischetti1998", d, s), 11)
        s["tour"] = [1, 2, 1, 2, 1]
        with self.assertRaises(ValueError):
            verify.check("fischetti1998", d, s)

    def test_flow(self):
        d = dict(
            network=dict(
                nodes=[1, 2],
                arcs=[dict(arc_id=4, from_node=1, to_node=2, capacity=1, cost=0)],
            ),
            commodities={
                "commodity_list": [
                    dict(
                        commodity_id=6,
                        origin=1,
                        destination=2,
                        demand=2,
                        artificial_arc_cost=5,
                    )
                ]
            },
        )
        s = frontier.solve("barnhart2000", d)
        self.assertEqual(verify.check("barnhart2000", d, s), 10)
        s["commodities"][0].update(
            rejected=False, path_arcs=[{"from": 1, "to": 2, "arc_id": 4}]
        )
        s["objective_value"] = 0
        with self.assertRaises(ValueError):
            verify.check("barnhart2000", d, s)

    def test_oracles(self):
        for m in range(2, 5):
            for w in [[3, 2, 2, 2, 8, 6], [9, 8, 7, 6, 5, 5, 4, 4], [2, 2, 3]]:
                bins = experiments.schedule_search(
                    w, m, lab.schedule(w, m, range(len(w)))
                )
                self.assertEqual(
                    lab.check_schedule(w, m, bins), verify.schedule_oracle(w, m)
                )
        for n in range(1, 33):
            self.assertEqual(verify.chain_oracle(n), len(lab.shortest_chain(n)) - 1)


class Calculator(unittest.TestCase):
    def test_worked_example(self):
        args = ([3], [1, 2, 5, 8], 9)
        self.assertEqual(
            elf.replay(
                *args, [["/", 0, 0, 1], ["-", 0, 1, 2], ["+", 0, 2, 3], ["+", 0, 3, 4]]
            ),
            4,
        )
        self.assertEqual(verify.replay_fraction(*args, elf.optimize(*args)), 4)

    def test_small_exact(self):
        for start in [[1], [3], [5]]:
            for targets in ([1, 2, 4], [1, 3, 5], [2, 3, 4, 5]):
                self.assertEqual(
                    len(elf.exact(start, targets, 5)),
                    overwrite_oracle(start, targets, 5),
                )

    def test_negative(self):
        for bad in [
            ["+", 0, 2, 1],
            ["-", 0, 0, 1],
            ["/", 0, 1, 0],
            ["*", 0, 0, 0],
            ["+", 0, 0, 48],
            ["+", False, 0, 0],
            ["+", 0, -1, 0],
            ["^", 0, 0, 0],
        ]:
            for fn in [elf.replay, verify.replay_fraction]:
                with self.assertRaises(ValueError):
                    fn([3, 2], [3], 8, [bad])
        with self.assertRaises(ValueError):
            elf.replay([3], [3], 8, [["/", 0, 0, 0]] * 4097)
        with self.assertRaises(ValueError):
            elf.replay([3], [4], 8, [])

    def test_overwrite(self):
        self.assertEqual(
            elf.replay([2, 3], [2, 3, 5, 10], 10, [["+", 0, 1, 1], ["*", 0, 1, 0]]), 2
        )
        for args in [([3] * 48, [1, 11, 10**18], 10**18), ([5], [6, 12, 18, 48], 50)]:
            v = elf.optimize(*args)
            self.assertLessEqual(
                verify.replay_fraction(*args, v), len(elf.binary(*args))
            )

    def test_common_factor(self):
        args = ([5], [123456789 * i for i in range(2, 15)], 10**12)
        self.assertLess(len(elf.optimize(*args)), len(elf.radix(*args, 16)))


class Engine(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cycle.write(
                root / "active.json",
                dict(job=["proximity"], attempt="start", revision="old"),
            )
            cycle.cycle(root, root, 1, 5, "proximity")
            old = list((root / "history").glob("*.json"))
            self.assertEqual(len(old), 2)
            cycle.cycle(root, root, 1, 5, "proximity")
            self.assertEqual(list((root / "history").glob("*.json")), old)
            old[0].write_text("{}")
            with self.assertRaises(ValueError):
                cycle.recover(root, cycle.version())

    def test_failed_and_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                cycle.attempt(cycle.plan()[0], root, 2)["status"], "failed"
            )
            self.assertEqual(
                cycle.attempt(["proximity"], root, 0.00001)["status"], "timeout"
            )
            with self.assertRaises(ValueError):
                cycle.cycle(root, root, 100, 1)

    def test_preserve_best(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for r, v in [("a", 7), ("b", 9)]:
                cycle.append(
                    root,
                    dict(
                        status="verified",
                        revision=r,
                        job=["schedule", 1],
                        input_id="case",
                        result=dict(direction="min", baseline=10, candidate=v),
                    ),
                )
            cycle.recover(root, "b")
            self.assertEqual(
                json.loads((root / "best.json").read_bytes())["schedule/1@case"][
                    "value"
                ],
                7,
            )

    def test_bounds(self):
        self.assertEqual(
            [v["score_centibits"] for v in experiments.soundness()["score_checks"]],
            [5312, 6987],
        )
        r = proximity.audit()
        self.assertEqual(r["sufficient_grid_point"]["agreement"], 186199)
        self.assertFalse(r["adjacent_inconclusive"]["sufficient"])
        self.assertEqual(r["sufficient_grid_point"]["score_centibits"], 6316)
        with self.assertRaises(ValueError):
            proximity.evaluate(150000)
