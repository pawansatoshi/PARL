"""Local positive-integer straight-line programs. No data download or submission."""

from collections import deque
from math import gcd
import json

REGISTERS = 48
LIMIT = 10**18


def validate(start, targets, limit):
    if (
        not 1 <= len(start) <= REGISTERS
        or type(limit) is not int
        or not 1 <= limit <= LIMIT
    ):
        raise ValueError("invalid puzzle")
    if any(type(x) is not int or not 1 <= x <= limit for x in [*start, *targets]):
        raise ValueError("out of bounds")


def replay(start, targets, limit, program):
    """Strict checker. Even instructions after coverage must be valid and count."""
    validate(start, targets, limit)
    if type(program) is not list or len(program) > 4096:
        raise ValueError("instruction limit")
    if len(json.dumps(program, separators=(",", ":")).encode()) > 131072:
        raise ValueError("byte limit")
    mem = list(start) + [None] * (REGISTERS - len(start))
    missing = set(targets) - set(start)
    for row in program:
        if type(row) is not list or len(row) != 4:
            raise ValueError("shape")
        op, i, j, k = row
        if any(type(r) is not int or not 0 <= r < REGISTERS for r in (i, j, k)):
            raise ValueError("register")
        a, b = mem[i], mem[j]
        if a is None or b is None:
            raise ValueError("undefined")
        if op == "+":
            v = a + b
        elif op == "-":
            v = a - b
        elif op == "*":
            v = a * b
        elif op == "/" and a % b == 0:
            v = a // b
        else:
            raise ValueError("operation")
        if not 1 <= v <= limit:
            raise ValueError("value")
        mem[k] = v
        missing.discard(v)
    if missing:
        raise ValueError("missing target")
    return len(program)


def binary(start, targets, limit):
    validate(start, targets, limit)
    if set(targets) <= set(start):
        return []
    code = [["/", 0, 0, 0]]
    for value in sorted(set(targets) - set(start) - {1}):
        src = 0
        for bit in bin(value)[3:]:
            code.append(["+", src, src, 1])
            if bit == "1":
                code.append(["+", 1, 0, 1])
            src = 1
    return code


def exact(start, targets, limit):
    """Shortest by BFS when all possible distinct values fit in memory."""
    validate(start, targets, limit)
    if limit > 16:
        raise ValueError("exact search capped at 16")
    root = frozenset(start)
    q, prev = deque([root]), {root: None}
    goal = set(targets)
    while q:
        state = q.popleft()
        if goal <= state:
            break
        for a in sorted(state):
            for b in sorted(state):
                for op, x in [
                    ("+", a + b),
                    ("-", a - b),
                    ("*", a * b),
                    ("/", a // b if a % b == 0 else 0),
                ]:
                    if 1 <= x <= limit and x not in state:
                        nxt = state | {x}
                        if nxt not in prev:
                            prev[nxt] = state, op, a, b, x
                            q.append(nxt)
    steps = []
    while state != root:
        state, op, a, b, x = prev[state]
        steps.append((op, a, b, x))
    registers = {x: i for i, x in enumerate(start)}
    free = [i for i in reversed(range(REGISTERS)) if i not in registers.values()]
    out = []
    for op, a, b, x in reversed(steps):
        dest = free.pop()
        out.append([op, registers[a], registers[b], dest])
        registers[x] = dest
    return out


def radix(start, targets, limit, base, factor=1):
    """Cache values, not expressions. Preserve digits and evict oldest non-digit."""
    mem = list(start) + [None] * (REGISTERS - len(start))
    age = [0] * REGISTERS
    code, covered = [], set(start)
    pinned = set()

    def emit(op, i, j, value):
        if value in mem:
            k = mem.index(value)
        else:
            k = min(
                (r for r in range(REGISTERS) if r not in pinned),
                key=lambda r: (mem[r] is not None, age[r], r),
            )
            code.append([op, i, j, k])
            mem[k] = value
            covered.add(value)
        age[i] = age[j] = age[k] = len(code)
        return k

    def digit(x):
        if x in mem:
            r = mem.index(x)
        elif x == 1:
            r = emit("/", 0, 0, 1)
        else:
            a = digit(x // 2)
            b = digit(x - x // 2)
            r = emit("+", a, b, x)
        pinned.add(r)
        return r

    digit(1)
    if base <= limit:
        digit(base)
    # Materialize only digits required by the targets, before generating prefixes.
    todo = sorted(set(targets) - covered)
    if factor > 1:
        todo = [factor] + [x // factor for x in todo]
    for t in todo:
        while t:
            t, x = divmod(t, base)
            if x:
                digit(x)
    for pos, value in enumerate(todo):
        if factor == 1 and value in covered:
            continue
        if factor > 1 and pos and factor * value in covered:
            continue
        digits = []
        v = value
        while v not in mem:
            v, x = divmod(v, base)
            digits.append(x)
        acc = mem.index(v)
        for x in reversed(digits):
            v *= base
            acc = emit("*", acc, digit(base), v)
            if x:
                v += x
                acc = emit("+", acc, digit(x), v)
        if factor > 1:
            if pos == 0:
                multiplier = acc
                pinned.add(acc)
            else:
                emit("*", multiplier, acc, value * factor)
    return code


def optimize(start, targets, limit):
    validate(start, targets, limit)
    if set(targets) <= set(start):
        return []
    if limit <= 16:
        ans = exact(start, targets, limit)
    else:
        candidates = [binary(start, targets, limit)]
        candidates.extend(
            radix(start, targets, limit, b)
            for b in (2, 3, 4, 5, 8, 10, 12, 16, 24, 32, 40)
        )
        factor = gcd(*targets)
        if factor > 1:
            candidates.extend(
                radix(start, targets, limit, b, factor)
                for b in (2, 4, 8, 12, 16, 24, 32)
            )
        ans = min(candidates, key=len)
    replay(start, targets, limit, ans)
    return ans
