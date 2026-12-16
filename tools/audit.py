"""Verify archived objectives and certificates without rerunning optimization."""

from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter

from parl import verify, elf, finite
from parl.cycle import sha
from parl.dual import lower
from parl.experiments import digest

DATA = Path("data/open")
ARCHIVE = Path("reports/resume")
MANIFEST = json.loads(Path("missions/open.json").read_bytes())["files"]


def read(f):
    value = json.loads(f.read_bytes())
    verify.require(sha(value) == f.stem)
    return value


def audit():
    for rel, h in MANIFEST.items():
        verify.require(digest(DATA / rel) == h)
    verified = Counter()
    for f in Path("reports/2026-12-16/history").glob("*.json"):
        record = read(f)
        job = record["job"]
        b = record["result"]
        if job[0] == "open":
            p = DATA / "tasks" / job[1] / "instance" / (job[2] + ".json")
            verify.require(digest(p) == b["input_sha256"])
            d = json.loads(p.read_bytes())
            for side in ("baseline", "candidate"):
                verify.require(verify.check(job[1], d, b[side + "_witness"]) == b[side])
            if job[1] == "wei2020":
                verify.require(verify.packing_lb(d) == b["candidate"])
        elif job[0] == "elf":
            for x in b["cases"]:
                verify.require(
                    verify.replay_fraction(
                        x["start"], x["targets"], x["limit"], x["program"]
                    )
                    == x["portfolio"]
                )
        elif job[0] == "schedule":
            for x in b["cases"]:
                w = x["jobs"]
                bins = x["new_assignment"]
                verify.require(sorted(sum(bins, [])) == list(range(len(w))))
                verify.require(len(bins) == x["machines"])
                verify.require(
                    max(sum(w[j] for j in a) for a in bins) == x["optimum"] == x["new"]
                )
        else:
            verify.require(
                job == ["proximity"]
                and [v["score_centibits"] for v in b["score_checks"]] == [5312, 6987]
            )
        verified["checkpoint"] += 1
    for slug in ["barnhart2000", "hoffman1993"]:
        p = DATA / "tasks" / slug / "instance/large_instance_1.json"
        checker = p.parents[1] / "feasibility_check.py"
        d = json.loads(p.read_bytes())
        scores = []
        bounds = []
        for f in (ARCHIVE / slug / "history").glob("*.json"):
            r = read(f)
            verify.require(r["input"] == digest(p))
            verified[r["kind"]] += 1
            if r["kind"] == "improvement":
                v = verify.check(slug, d, r["witness"])
                verify.require(
                    v == r["value"] < r["best"] and digest(checker) == r["checker"]
                )
                with tempfile.TemporaryDirectory() as tmp:
                    w = Path(tmp) / "w.json"
                    result = Path(tmp) / "result.json"
                    w.write_text(json.dumps(r["witness"]))
                    subprocess.run(
                        [
                            sys.executable,
                            "-I",
                            str(checker),
                            "--instance_path",
                            str(p),
                            "--solution_path",
                            str(w),
                            "--result_path",
                            str(result),
                        ],
                        check=True,
                        capture_output=True,
                        timeout=5,
                    )
                    verdict = json.loads(result.read_bytes())
                    verify.require(
                        verdict["feasible"] is True and not verdict["violations"]
                    )
                scores.append(v)
            if r["kind"] in ("dual", "integer_dual"):
                prices = r["prices"]
                if r["kind"] == "dual":
                    prices = [[p * k for k in range(1, 6)] for p in prices]
                v = lower(d, prices, r["scale"])
                verify.require(v == r["lower"] <= 4951)
                bounds.append(v)
        print(slug, "best", min(scores), "lower", max(bounds, default=None))
    rnd = random.Random(2147483647)
    prior = best = 0
    for i in range(12):
        args = ([3], sorted({rnd.randrange(10**17, 10**18) for _ in range(64)}), 10**18)
        case = json.loads((ARCHIVE / "large" / f"case-{i}.json").read_bytes())
        verify.require(sha(args) == case["input"])
        results = []
        for path in (ARCHIVE / "large" / "cache" / sha(args)).glob("*.json"):
            r = read(path)
            verify.require(r["input"] == sha(args))
            verify.require(
                elf.replay(*args, r["program"])
                == r["value"]
                == verify.replay_fraction(*args, r["program"])
            )
            results.append(r["value"])
            verified["large_programs"] += 1
        verify.require(min(results) == case["best"])
        best += min(results)
        prior += case["prior"]
    verify.require(finite.audit() == json.loads((ARCHIVE / "finite.json").read_bytes()))
    print("large synthetic", prior, best)
    print(dict(verified))


if __name__ == "__main__":
    audit()
