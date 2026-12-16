"""Bounded offline research queue for Linux. No network, self-scheduling or submission."""

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
import tempfile
import time
import uuid

from . import experiments as ex


def canonical(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def sha(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def version():
    return sha(
        {
            str(p): ex.digest(p)
            for pattern in ("parl/*.py", "missions/open.json", "proof/*.lean")
            for p in Path(".").glob(pattern)
        }
    )


def experiment_id():
    config = json.loads(Path("missions/checkpoint.json").read_bytes())
    current = {f: ex.digest(Path(f)) for f in config["core"]}
    return config["revision"] if current == config["core"] else sha(current)


def import_history(root):
    """Restore published data without trusting filenames or skipping validation."""
    for source in Path("reports/2026-12-16/history").glob("*.json"):
        dest = root / "history" / source.name
        if not dest.exists():
            r = json.loads(source.read_bytes())
            if sha(r) != source.stem or r["status"] != "verified":
                raise ValueError("invalid historical record")
            write(dest, r)


def plan():
    jobs = []
    for rel in json.loads(Path("missions/open.json").read_bytes())["files"]:
        path = Path(rel)
        if path.parent.name == "instance":
            jobs.append(["open", path.parts[1], path.stem, 698])
    for seed in (698, 2027, 104729, 130363, 524287, 999983):
        jobs.extend([["schedule", seed], ["elf", seed]])
    return jobs + [["proximity"]]


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(canonical(data) + b"\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def run_worker(job, data):
    resource.setrlimit(resource.RLIMIT_AS, (1536 * 2**20,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (16, 17))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 2**20,) * 2)
    if job not in plan():
        raise ValueError("unlisted job")
    if job[0] == "open":
        answer = ex.open_benchmark(data, *job[1:])
    elif job[0] == "schedule":
        answer = ex.synthetic(job[1])
    elif job[0] == "elf":
        answer = ex.calculators(job[1])
    else:
        answer = ex.soundness()
    usage = [
        resource.getrusage(who)
        for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)
    ]
    print(
        json.dumps(
            dict(
                result=answer,
                peak_rss_kib=max(r.ru_maxrss for r in usage),
                cpu_seconds=round(sum(r.ru_utime + r.ru_stime for r in usage), 6),
            )
        )
    )


def append(root, record):
    key = sha(record)
    name = root / "history" / (key + ".json")
    if not name.exists():
        write(name, record)
    return key


def recover(root, rev):
    best, done = {}, set()
    for path in sorted((root / "history").glob("*.json")):
        r = json.loads(path.read_bytes())
        if sha(r) != path.stem:
            raise ValueError("history digest mismatch " + path.name)
        if r["status"] != "verified":
            continue
        job = r["job"]
        if r.get("protocol", r["revision"]) == rev:
            done.add(tuple(job))
        v = r["result"]
        if "candidate" not in v:
            continue
        # Keep comparability across solver versions but never across different inputs.
        key = "/".join(map(str, job)) + "@" + r["input_id"]
        sign = 1 if v["direction"] == "min" else -1
        for side in ("baseline", "candidate"):
            if key not in best or sign * v[side] < sign * best[key]["value"]:
                best[key] = dict(value=v[side], side=side, record=path.stem)
    write(root / "best.json", best)
    return done


def input_id(job, answer):
    if job[0] == "open":
        return answer["input_sha256"]
    if job[0] == "schedule":
        return sha([(r["jobs"], r["machines"]) for r in answer["cases"]])
    if job[0] == "elf":
        return sha([(r["start"], r["targets"], r["limit"]) for r in answer["cases"]])
    return sha(answer["score_checks"])


def attempt(job, data, seconds):
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        PYTHONHASHSEED="0",
    )
    p = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "parl.cycle",
            "--worker",
            json.dumps(job),
            "--data",
            str(data),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        env=env,
    )
    try:
        stdout, stderr = p.communicate(timeout=seconds)
    except BaseException as exc:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.communicate()
        if isinstance(exc, subprocess.TimeoutExpired):
            return dict(status="timeout")
        raise
    if p.returncode:
        return dict(
            status="failed",
            exit_code=p.returncode,
            error=stderr.decode(errors="replace").strip().split("\n")[-1][:180],
        )
    payload = json.loads(stdout)
    return dict(status="verified", input_id=input_id(job, payload["result"]), **payload)


def cycle(root, data, limit, seconds, only=None):
    if not (1 <= limit <= 40 and 0 < seconds <= 300):
        raise ValueError("maximum 40 tasks and 300 seconds")
    root.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    with (root / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rev = version()
        protocol = experiment_id()
        if root == Path("runs"):
            import_history(root)
        pending = root / "active.json"
        if pending.exists():
            old = json.loads(pending.read_bytes())
            # A crash between recording and releasing a task must not lose its result.
            if not any(
                json.loads(f.read_bytes())["attempt"] == old["attempt"]
                for f in (root / "history").glob("*.json")
            ):
                append(root, dict(**old, status="interrupted"))
            pending.unlink()
        done = recover(root, protocol)
        jobs = [
            j for j in plan() if tuple(j) not in done and (not only or only == j[0])
        ]
        failures = 0
        for job in jobs[:limit]:
            left = seconds - (time.monotonic() - start)
            if left <= 0.1:
                break
            if version() != rev:
                raise ValueError("source changed during cycle")
            record = dict(
                job=job,
                revision=rev,
                protocol=protocol,
                attempt=uuid.uuid4().hex,
                created_utc=datetime.now(timezone.utc).isoformat(),
                python=platform.python_version(),
                wall_cap_seconds=min(20, left),
            )
            write(pending, record)
            t = time.monotonic()
            record.update(attempt(job, data, record["wall_cap_seconds"]))
            record["wall_seconds"] = round(time.monotonic() - t, 6)
            if version() != rev:
                record["status"] = "source_changed"
            append(root, record)
            recover(root, protocol)
            pending.unlink()
            if record["status"] != "verified":
                failures += 1
            v = record.get("result", {})
            print(
                job,
                record["status"],
                v.get("baseline"),
                v.get("candidate"),
                record.get("error", ""),
                record["wall_seconds"],
                flush=True,
            )
            if failures >= 2:
                break
        done = recover(root, protocol)
        print(len(done), "of", len(plan()), "verified for", protocol[:12])
        return failures


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("runs"))
    p.add_argument("--data", type=Path, default=Path("data/open"))
    p.add_argument("--limit", type=int, default=24)
    p.add_argument("--seconds", type=float, default=90)
    p.add_argument("--only", choices=["open", "schedule", "elf", "proximity"])
    p.add_argument("--worker", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.worker:
        run_worker(json.loads(a.worker), a.data)
    else:
        sys.exit(bool(cycle(a.root, a.data, a.limit, a.seconds, a.only)))


if __name__ == "__main__":
    main()
