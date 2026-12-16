"""Anytime local improvement of two pinned open instances. No contest interactions."""

import argparse
from pathlib import Path
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import resource
import fcntl
from heapq import heappush, heappop

from . import verify
from .cycle import sha, write
from .experiments import digest
import numpy as np
import highspy as hs

BASE = Path("reports/2026-12-16")
MANIFEST = json.loads(Path("missions/open.json").read_bytes())["files"]


class Journal:
    def __init__(self, slug, root, data):
        self.slug = slug
        self.root = root / slug
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = (self.root / "lock").open("a")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.path = data / "tasks" / slug / "instance/large_instance_1.json"
        self.checker = self.path.parents[1] / "feasibility_check.py"
        for p in [self.path, self.checker]:
            verify.require(digest(p) == MANIFEST[str(p.relative_to(data))])
        self.data = json.loads(self.path.read_bytes())
        self.code = sha({f.name: digest(f) for f in sorted(Path("parl").glob("*.py"))})
        # Hydrate a fresh checkout with public results without replaying searches.
        for f in (Path("reports/resume") / slug / "history").glob("*.json"):
            target = self.root / "history" / f.name
            if not target.exists():
                rec = json.loads(f.read_bytes())
                verify.require(sha(rec) == f.stem and rec["input"] == digest(self.path))
                write(target, rec)
        self.start = time.monotonic()
        key = f"open/{slug}/large_instance_1/698@" + digest(self.path)
        best = json.loads((BASE / "best.json").read_bytes())[key]
        r = json.loads((BASE / "history" / (best["record"] + ".json")).read_bytes())
        verify.require(sha(r) == best["record"])
        self.best = r["result"][best["side"] + "_witness"]
        self.score = verify.check(slug, self.data, self.best)
        self.done = set()
        for f in (self.root / "history").glob("*.json"):
            record = json.loads(f.read_bytes())
            verify.require(
                f.stem == sha(record) and record["input"] == digest(self.path)
            )
            if record["kind"] == "complete":
                self.done.add(record["task"])
            if record["kind"] == "improvement":
                w = record["witness"]
                value = verify.check(slug, self.data, w)
                if value < self.score:
                    self.best, self.score = w, value
        self.task = "recovery"
        self.active = self.root / "active.json"
        if self.active.exists():
            previous = json.loads(self.active.read_bytes())
            if previous["task"] not in self.done:
                self.record("interrupted", previous=previous)
            self.active.unlink()
        print("restored", slug, self.score, flush=True)

    def record(self, kind, **kwargs):
        record = dict(
            kind=kind,
            task=self.task,
            input=digest(self.path),
            code=self.code,
            utc_ns=time.time_ns(),
            wall_seconds=round(time.monotonic() - self.start, 6),
            rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            best=self.score,
            **kwargs,
        )
        write(self.root / "history" / (sha(record) + ".json"), record)

    def offer(self, w):
        score = verify.check(self.slug, self.data, w)
        if score >= self.score:
            return
        with tempfile.TemporaryDirectory() as tmp:
            sol = Path(tmp) / "witness.json"
            report = Path(tmp) / "check.json"
            write(sol, w)
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(self.checker),
                    "--instance_path",
                    str(self.path),
                    "--solution_path",
                    str(sol),
                    "--result_path",
                    str(report),
                ],
                capture_output=True,
                check=True,
                timeout=5,
            )
            verdict = json.loads(report.read_bytes())
            verify.require(verdict["feasible"] is True and not verdict["violations"])
        self.record(
            "improvement",
            value=score,
            witness=w,
            upstream=verdict,
            checker=digest(self.checker),
        )
        self.best, self.score = w, score
        print("saved", self.task, score, flush=True)

    def step(self, name, run):
        if name in self.done:
            return
        self.task = name
        self.task_start = time.monotonic()
        write(self.active, dict(task=name, started=time.time_ns()))
        try:
            stats = run()
            self.record(
                "complete",
                stats=stats,
                task_seconds=round(time.monotonic() - self.task_start, 6),
            )
        except Exception as exc:
            self.record("failure", error=type(exc).__name__)
            raise
        self.active.unlink()
        self.done.add(name)
        print(
            "completed",
            name,
            {k: v for k, v in stats.items() if not isinstance(v, list)},
            flush=True,
        )


def mip(columns, costs, lower, upper, warm, seconds, seed, offer):
    h = hs.Highs()
    for name, value in [
        ("output_flag", False),
        ("threads", 1),
        ("time_limit", seconds),
        ("random_seed", seed),
        ("mip_rel_gap", 0.0),
        ("mip_max_nodes", 100000),
    ]:
        verify.require(h.setOptionValue(name, value) == hs.HighsStatus.kOk)
    m, n = len(lower), len(columns)
    h.addRows(m, lower, upper, 0, [], [], [])
    rows, vals, ptr = [], [], [0]
    for col in columns:
        for j, v in col:
            rows.append(j)
            vals.append(v)
        ptr.append(len(rows))
    verify.require(
        h.addCols(n, costs, np.zeros(n), np.ones(n), len(rows), ptr, rows, vals)
        == hs.HighsStatus.kOk
    )
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32), np.ones(n, dtype=np.uint8))
    h.setSolution(n, np.arange(n, dtype=np.int32), np.asarray(warm, dtype=float))

    def save(event):
        offer(np.flatnonzero(np.asarray(event.data_out.mip_solution) > 0.5).tolist())

    h.cbMipImprovingSolution.subscribe(save)
    h.run()
    if h.getSolution().value_valid:
        offer(np.flatnonzero(np.asarray(h.getSolution().col_value) > 0.5).tolist())
    return dict(
        columns=n,
        status=h.modelStatusToString(h.getModelStatus()),
        nodes=h.getInfo().mip_node_count,
    )


def crew(j, round_id):
    d = j.data
    co = d["constraint_matrix_A"]["columns"]
    costs = d["cost_vector"]
    chosen = j.best["selected_rotations"]
    rng = random.Random(698 + round_id)
    # Freeze a few efficient rotations. Optimize every remaining compatible column.
    rank = sorted(chosen, key=lambda k: costs[k] / len(co[k]) * rng.uniform(0.45, 1.55))
    fixed = set()
    used = set()
    for k in rank:
        if len(used) >= [44, 36, 50, 32, 41, 27, 47, 33, 38, 30, 42, 35][round_id % 12]:
            break
        fixed.add(k)
        used.update(co[k])
    free = {i for i in range(d["dimensions"]["num_rows"]) if i not in used}
    ids = [i for i, col in enumerate(co) if free.issuperset(col)]

    def offer(selected):
        trial = fixed | {ids[k] for k in selected}
        v = sum(costs[k] for k in trial)
        if v < j.score:
            j.offer(
                dict(
                    objective_value=v,
                    selected_rotations=sorted(trial),
                    variable_values={str(k): int(k in trial) for k in range(len(co))},
                )
            )

    rhs = [float(i in free) for i in range(d["dimensions"]["num_rows"])]
    return mip(
        [[(r, 1) for r in co[k]] for k in ids],
        [costs[k] for k in ids],
        rhs,
        rhs,
        [k in chosen for k in ids],
        2.0,
        698 + round_id,
        offer,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("slug", choices=["barnhart2000", "hoffman1993"])
    p.add_argument("--data", type=Path, default=Path("data/open"))
    p.add_argument("--root", type=Path, default=Path("runs/refine"))
    p.add_argument("--count", type=int, default=6)
    a = p.parse_args()
    if not 1 <= a.count <= 16:
        p.error("count 1..16")
    resource.setrlimit(resource.RLIMIT_AS, (2500 * 2**20,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (150, 155))
    j = Journal(a.slug, a.root, a.data)
    if a.slug == "hoffman1993":
        for k in range(a.count):
            j.step(f"cover-{k}", lambda: crew(j, k))
    else:
        from .paths import network

        network(j, a.count)


if __name__ == "__main__":
    main()
