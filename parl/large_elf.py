"""Positive signed-radix compiler and private row-by-row replay for authorized CSVs."""

import argparse
import csv
import fcntl
import json
import math
from pathlib import Path
import random
import resource
import time
from . import elf, verify
from .cycle import sha, write
from .experiments import digest


def signed(start, targets, limit, base):
    """Use a balanced remainder. Never compute an oversized temporary."""
    elf.validate(start, targets, limit)
    if not 2 <= base <= 80 or base > limit:
        return None
    memory = list(start) + [None] * (48 - len(start))
    program = []
    pinned = set()
    covered = set(start)
    tick = [0] * 48

    def emit(op, i, j, v):
        if v in memory:
            k = memory.index(v)
        else:
            available = [r for r in range(48) if r not in pinned]
            if not available:
                raise OverflowError("no scratch register")
            k = min(available, key=lambda r: (memory[r] is not None, tick[r], r))
            memory[k] = v
            covered.add(v)
            program.append([op, i, j, k])
        tick[i] = tick[j] = tick[k] = len(program)
        return k

    def const(x):
        if x in memory:
            reg = memory.index(x)
        elif x == 1:
            reg = emit("/", 0, 0, 1)
        else:
            i = const(x // 2)
            j = const(x - x // 2)
            reg = emit("+", i, j, x)
        pinned.add(reg)
        return reg

    def split(v):
        q, r = divmod(v, base)
        if 2 * r > base and (q + 1) * base <= limit:
            return q + 1, r - base
        return q, r

    # Materialize constants first, so loading one cannot clobber the accumulator.
    try:
        multiplier = const(base)
        for target in sorted(set(targets) - covered):
            x = target
            while x > base // 2:
                x, digit = split(x)
                if digit:
                    const(abs(digit))
            if x:
                const(x)
        if len(pinned) >= 48:
            return None
        for target in sorted(set(targets)):
            if target in covered:
                continue
            x = target
            digits = []
            while x not in memory:
                x, r = split(x)
                if not x:
                    return None
                digits.append(r)
            acc = memory.index(x)
            for r in reversed(digits):
                x *= base
                acc = emit("*", acc, multiplier, x)
                if r:
                    x += r
                    acc = emit("+" if r > 0 else "-", acc, const(abs(r)), x)
    except OverflowError:
        return None
    return program


def proposals(args):
    start, t, cap = args
    if set(t) <= set(start):
        yield "already", lambda: []
        return
    if cap <= 16:
        yield "exact", lambda: elf.exact(*args)
        return
    for base in (40, 32, 16, 24, 12, 8, 4, 3, 2, 5, 10):
        yield f"radix-{base}", lambda b=base: elf.radix(*args, b)
    common = math.gcd(*t)
    if common > 1:
        for b in (16, 24, 32, 12, 4, 8, 2):
            yield f"factor-{b}", lambda x=b: elf.radix(*args, x, common)
    for base in (80, 76, 72, 68, 64, 60, 56, 48, 40, 36, 32, 24, 16, 12, 8):
        yield f"signed-{base}", lambda b=base: signed(*args, b)


def revision():
    return sha(
        [
            digest(Path(__file__)),
            digest(Path(elf.__file__)),
            digest(Path(verify.__file__)),
        ]
    )


def row(root, args, deadline):
    elf.validate(*args)
    key = sha(args)
    folder = root / key
    folder.mkdir(parents=True, exist_ok=True)
    code = revision()
    done = folder / (code + ".done")
    best = 4097
    for f in folder.glob("*.json"):
        r = json.loads(f.read_bytes())
        verify.require(sha(r) == f.stem and r["input"] == key)
        n = verify.replay_fraction(*args, r["program"])
        verify.require(elf.replay(*args, r["program"]) == n == r["value"])
        best = min(best, n)
    if done.exists():
        verify.require(json.loads(done.read_bytes())["value"] == best)
        return best, True
    if len(set(args[1]) - set(args[0])) > 4096:
        raise ValueError("target lower bound exceeds program limit")
    state = folder / (code + ".progress")
    seen = set(json.loads(state.read_bytes())) if state.exists() else set()
    for method, make in proposals(args):
        if method in seen:
            continue
        if time.monotonic() > deadline:
            return best, False
        program = make()
        if program is not None and len(program) < best:
            n = elf.replay(*args, program)
            verify.require(verify.replay_fraction(*args, program) == n)
            rec = dict(input=key, method=method, program=program, value=n, source=code)
            write(folder / (sha(rec) + ".json"), rec)
            best = n
        seen.add(method)
        write(state, sorted(seen))
    if best > 4096:
        raise ValueError("no valid program within limit")
    write(done, dict(value=best))
    return best, True


def run_csv(path, root, limit, seconds):
    if not 1 <= limit <= 1000 or not 0 < seconds <= 240:
        raise ValueError("invalid limits")
    deadline = time.monotonic() + seconds
    root.mkdir(parents=True, exist_ok=True)
    count = total = 0
    with (root / "lock").open("a") as lock, path.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        seen = set()
        processed = 0
        for entry in csv.DictReader(f):
            if processed >= limit or time.monotonic() > deadline:
                break
            verify.require(entry["id"] not in seen and int(entry["registers"]) == 48)
            seen.add(entry["id"])
            args = (
                json.loads(entry["starting_values"]),
                json.loads(entry["targets"]),
                int(entry["value_limit"]),
            )
            if len(args[1]) > 4200:
                raise ValueError("row outside research budget")
            finished = (root / sha(args) / (revision() + ".done")).exists()
            value, complete = row(root, args, deadline)
            if not complete:
                break
            count += 1
            total += value
            processed += int(not finished)
    return dict(rows=count, instructions=total)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("--limit", type=int, default=1000)
    p.add_argument("--seconds", type=float, default=90)
    a = p.parse_args()
    resource.setrlimit(resource.RLIMIT_AS, (1024**3,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (250, 255))
    print(run_csv(a.csv, Path("private/elf"), a.limit, a.seconds))
