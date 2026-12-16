from parl.large_elf import *
from parl.experiments import digest
import sys

rng = random.Random(2147483647)
out = Path("runs/large")
out.mkdir(exist_ok=True)
for i in range(12):
    f = out / f"case-{i}.json"
    args = ([3], sorted({rng.randrange(10**17, 10**18) for _ in range(64)}), 10**18)
    if f.exists():
        continue
    t = time.monotonic()
    before = elf.optimize(*args)
    verify.replay_fraction(*args, before)
    score, ok = row(out / "cache", args, t + 10)
    assert ok
    write(
        f,
        dict(
            seed=2147483647,
            case=i,
            source=digest(Path("parl/large_elf.py")),
            prior=len(before),
            best=score,
            input=sha(args),
            wall=round(time.monotonic() - t, 6),
            rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        ),
    )
    print(i, len(before), score, flush=True)
