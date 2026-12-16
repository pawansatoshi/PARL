"""Fixed experimental protocols. References are never read by solvers."""

import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from . import elf, frontier, lab, packing, verify


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schedule_search(jobs, m, start):
    """Capacity feasibility, starting at the lower bound. Return an actual witness."""
    order = sorted(range(len(jobs)), key=lambda j: -jobs[j])
    upper = lab.check_schedule(jobs, m, start)
    for cap in range(max(max(jobs), -(-sum(jobs) // m)), upper):
        free, bins, dead = [cap] * m, [[] for _ in range(m)], set()

        def place(i):
            if i == len(order):
                return True
            key = i, tuple(sorted(free))
            if key in dead:
                return False
            j = order[i]
            seen = set()
            for k in sorted(range(m), key=free.__getitem__):
                if free[k] in seen or free[k] < jobs[j]:
                    continue
                seen.add(free[k])
                free[k] -= jobs[j]
                bins[k].append(j)
                if place(i + 1):
                    return True
                bins[k].pop()
                free[k] += jobs[j]
            dead.add(key)
            return False

        if place(0):
            return bins
    return start


def synthetic(seed):
    data = lab.run(seed)
    rows = data["scheduling"]["rows"]
    for r in rows:
        w, m = r["jobs"], r["machines"]
        assignment = schedule_search(w, m, r["assignment"])
        r["new_assignment"] = assignment
        r["new"] = lab.check_schedule(w, m, assignment)
        opt = verify.schedule_oracle(w, m)
        verify.require(
            opt == r["new"] == r["optimum"] <= r["candidate"] <= r["baseline"]
        )
    for r in data["addition_chains"]["rows"]:
        verify.require(verify.chain_oracle(r["target"]) == r["candidate"])
    return dict(
        direction="min",
        baseline=sum(r["candidate"] for r in rows),
        candidate=sum(r["new"] for r in rows),
        initial=sum(r["baseline"] for r in rows),
        previous_optimal=sum(r["candidate"] == r["new"] for r in rows),
        chain_binary=data["addition_chains"]["baseline_sum"],
        chain_exact=data["addition_chains"]["candidate_sum"],
        cases=rows,
        chains=data["addition_chains"]["rows"],
    )


def calculators(seed):
    rng = random.Random(seed)
    rows = []
    for i in range(18):
        family = i % 3
        cap = [12, 10**12, 10**18][family]
        start = [rng.randrange(2, 10)]
        if family == 0:
            targets = sorted(rng.sample(range(1, 13), 5))
        elif family == 1:
            common = rng.randint(10**6, 10**8)
            targets = sorted(common * x for x in rng.sample(range(2, 500), 12))
        else:
            targets = sorted({rng.randint(1, cap) for _ in range(12)})
        args = (start, targets, cap)
        row = dict(
            start=start,
            targets=targets,
            limit=cap,
            family=["tiny", "shared", "independent"][family],
            lower=len(set(targets) - set(start)),
        )
        for name, fn in [("binary", elf.binary), ("portfolio", elf.optimize)]:
            t = time.monotonic()
            code = fn(*args)
            row[name + "_seconds"] = round(time.monotonic() - t, 6)
            row[name] = elf.replay(*args, code)
            verify.require(verify.replay_fraction(*args, code) == row[name])
            if name == "portfolio":
                row["program"] = code
        verify.require(row["lower"] <= row["portfolio"] <= row["binary"])
        rows.append(row)
    return dict(
        direction="min",
        baseline=sum(x["binary"] for x in rows),
        candidate=sum(x["portfolio"] for x in rows),
        cases=rows,
    )


def soundness():
    # Arithmetic only. No full ArkLib certificate is inferred here.
    q = 2130706433**6
    verify.require((2**18 + 1) * 2**128 <= q)
    out = []
    for p, d in [(1, 4), (751, 2384)]:
        verify.require(0 < p * 262144 < 131073 * d)
        b = (d**12800 // (d - p) ** 12800).bit_length() - 1
        verify.require(
            (d - p) ** 12800 * 2**b <= d**12800 < (d - p) ** 12800 * 2 ** (b + 1)
        )
        out.append(dict(p=p, q=d, score_centibits=b))
    from .proximity import audit

    return dict(
        kind="arithmetic only", score_checks=out, field_cardinality=q, johnson=audit()
    )


def open_benchmark(root, slug, size, seed):
    folder = root / "tasks" / slug
    instance = folder / "instance" / (size + ".json")
    checker = folder / "feasibility_check.py"
    manifest = json.loads(Path("missions/open.json").read_bytes())["files"]
    for f in (instance, checker):
        verify.require(digest(f) == manifest[str(f.relative_to(root))])
    data = json.loads(instance.read_bytes())
    result = dict(
        direction="max" if slug == "fischetti1998" else "min",
        input_sha256=digest(instance),
        checker_sha256=digest(checker),
    )
    for name in ["baseline", "candidate"]:
        t = time.monotonic()
        s = frontier.solve(slug, data, name == "candidate", 5, seed)
        result[name + "_seconds"] = round(time.monotonic() - t, 6)
        result[name] = verify.check(slug, data, s)
        result[name + "_witness"] = s
        with tempfile.TemporaryDirectory() as tmp:
            witness = Path(tmp) / "solution.json"
            report = Path(tmp) / "result.json"
            witness.write_text(json.dumps(s, allow_nan=False))
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(checker),
                    "--instance_path",
                    str(instance),
                    "--solution_path",
                    str(witness),
                    "--result_path",
                    str(report),
                ],
                timeout=4,
                capture_output=True,
                check=True,
            )
            checks = json.loads(report.read_bytes())
            verify.require(checks["feasible"] is True and not checks["violations"])
            result[name + "_checker"] = checks
        verify.require(digest(instance) == result["input_sha256"])
    if slug == "wei2020":
        # Inspect the public incumbent only after both runs and both checkers.
        reference = (
            folder
            / "gurobi_solution"
            / (size.replace("instance", "solution") + ".json")
        )
        verify.require(digest(reference) == manifest[str(reference.relative_to(root))])
        result["public_incumbent"] = verify.check(
            slug, data, json.loads(reference.read_bytes())
        )
        result["lower"] = verify.packing_lb(data)
        verify.require(result["lower"] == packing.bounds(data["weights"], data["c"]))
    return result
