# Pawansatoshi Autonomous Research Lab

PARL runs bounded, repeatable optimization and defensive mathematical research. Its public record contains synthetic data and public research benchmarks. No official participation or external proof acceptance is implied.

**[Research report and best witnesses](reports/resume/README.md)** · [Original checkpoint](reports/2026-12-16/) · [Rules review](missions/RULES.md) · [Lean proof notes](proof/README.md) · [Operating charter](AGENTS.md)

## Reproduce and verify

Use Linux x86-64 with Python 3.12. The original benchmarks still need only Python. Run from the repository root.

```sh
python -m unittest discover -s tests -v
python -m parl.lab --seed 698
python -m parl.lab --seed 2027
```

The extended solver and independent replay use free open-source packages. The data fetch is a separate read-only step using curl. It checks pinned digests and never requests competition credentials.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m parl.fetch_open
python -m tools.audit
python -m unittest discover -s tests -v
```

For standalone proofs put the official Lean 4.36.0 release on PATH, then run `python tools/check_lean.py`. This runs the kernel and audits printed axiom closures. The [full external challenge](proof/README.md) needs its own pinned dependency build.

## Resume locally

```sh
python -m parl.cycle --seconds 90 --limit 26
python -m parl.refine hoffman1993 --count 12
python -m parl.cover
python -m parl.pivot
python -m parl.refine barnhart2000 --count 8
python -m parl.cutoff
python -m parl.dual
```

A fresh checkout recovers the archived core jobs in runs/ and the two refined incumbents in runs/refine/. Running these commands again skips completed task IDs and recovers valid improvements made before an interruption. The first command should show 26 of 26 on the recorded experiment protocol. For a deliberately independent, fresh comparison of the original core suite, pass a new --root other than runs. For further optimization, register new bounded hypotheses under distinct task IDs. Keep input hashes, metrics, validation and seeds explicit.

The main queue limits each invocation to 40 jobs and 300 seconds, with a 20-second wall cap per subprocess, 16 CPU seconds soft limit, 1.5 GiB virtual memory and two failed attempts before stopping a cycle. These are local research limits. Refinement commands have separate CPU or search caps and use single-threaded solvers. The engine takes an exclusive ledger lock. Each verified result is written using fsync and atomic replacement. The next invocation reconciles active markers, content digests and archived witnesses. It never submits, schedules an unlimited process, or provisions infrastructure. The existing GitHub workflow remains manual or pull-request driven.

For authorized Elf CSVs only, keep local files in private/. The runner checks rows and saves improving programs without preparing or uploading submissions.

```sh
python -m parl.large_elf private/practice_puzzles.csv --limit 20 --seconds 90
```

Rerun with the same file to resume at unfinished methods. Only a new method that passes two interpreters can replace the best program. Keep private/ and runs/ out of version control. Review any proposed export for eligibility, licensing and confidentiality. The synthetic stress generator is `python -m tools.large_synthetic`. The published stress cases are reproducible from the seed, with archived programs verified by tools.audit.

## Publication boundary

The owner intends this repository to remain public. Publish only reviewed, non-sensitive work under the [charter](AGENTS.md). Do not publish competition data, credentials or protected findings. Official submissions and financial commitments require human approval. Human review remains essential for scientific publication and competition-specific obligations.
