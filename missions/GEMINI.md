# Gemini AI Studio • PARL parallel mission • 28 December 2026

**Goal** — build and test an independent engine that reaches at most 99,999 instructions across all 1,000 scored Elf Calculator puzzles in a single reproducible run of at most 3,600 elapsed seconds. This is a research target. An official rank requires separate evidence.

## Start now

1. Read AGENTS.md, missions/registry.json (historical), CHAMPIONSHIP_MASTER_EXECUTION.md and FINAL_AUTONOMOUS_CHAMPIONSHIP_MISSION.md in missions. Keep PARL in Python and C++. Preserve all working files, tests, guards and existing workflows. No app conversion, web preview work, new platform or AXIOM dependency.
2. Check the [official rules](https://www.kaggle.com/competitions/santa-2026/rules) and authorized execution scope before using restricted data. The public rules page did not return readable text during the 28 December handoff. Respect preflight-only mode, provider limits, competition terms and private access. Never set fake runtime variables, broaden permissions or use paid resources. No public competition artifacts, no submission and no automatic deployment.
3. Use the existing restricted vault to locate the latest available verified state and the private HyperSearch V6 recovery bundle. Inspect its README, checksums, bound analysis, verifier and experiment history. Check dataset identity and replay every row before accepting any baseline. Independently compare newer work by puzzle. A restricted connector may see only some files. Never infer that the latest visible file is the best. If access or rules block real runs, implement the independent generator and its tests using original synthetic cases only. State the blocker and keep that evidence separate.
4. Work in an isolated private Gemini directory. Leave the other research track's live champion, candidate inbox, scheduler and SQLite files untouched. Maintain separate experiment IDs, seeds and output paths. No public implementation commits.

## What earlier research teaches

- Early work explored addition chains, common arithmetic subexpressions, exact small-state search, dependency rewriting and local circuit repair. Small-case optima are useful regression oracles. Faster enumeration alone does not establish a better final score.
- Global symbolic formulations can admit cycles. Count executable arithmetic including generator construction, all intermediate operations and recomputation. Enforce register lifetimes and legal positive integers throughout. Reject impossible schedules.
- V1–V4 explored alternative recipes, coordinated changes, parallel search and bounded restarts. V5 explored incremental cost updates. V6 explored paired intermediate construction. Read the private archive for implementation details and controlled comparisons. Do not conflate portfolio savings with one timed run.
- A lower bound for a fixed set of allowed values applies only to that set. Changing the value generator can invalidate the bound. Compare distinct value sets. Record exact assumptions and use tiny exhaustive counterchecks.
- Prior exploratory families include clustered and widely separated targets. Profile the current data again before allocating work. Retire unsuccessful variants unless a changed hypothesis justifies a repeat. No quantum acceleration has been demonstrated.

## Your independent assignment

Build a **from-scratch constructive generator**. The other track handles incumbent rewrites and integration. During generation use starting values, target values and legal machine constraints only. Keep incumbent programs hidden until evaluation.

- First implement a tiny exact oracle and a constructive baseline. Then try two distinct proposals. For clustered data generate several anchor sets from target differences and build shared offsets. For distant targets explore quotient and residue decompositions with a jointly selected reusable basis. Charge every operation. Compare each against the actual incumbent after scheduling. If both fail, choose a materially different representation based on the failure record.
- Generate forward from available values. Track legal ranges, exact division, dependencies, live registers and completion cost. Maintain a diverse set of partial programs. Reject cycles and invalid candidates before scoring. Test illegal division, overwritten registers, missing targets, overflow and duplicate IDs.
- Use a fixed stratified development cohort and untouched holdout. Compare under identical resources. Track wall time, CPU time, memory, compiler, code hash, seeds, coverage, invalid rate and savings by family. Scale only independently verified improvements that generalize. Compare total savings needed with observed progress without extrapolating a guaranteed finish.
- Use Gemini for hypothesis selection, code and review. Use compiled CPU workers within existing authorized budgets. Stay productive through each allowed session. After an unsuccessful pilot, log it and pivot when resources permit. Do not stop at a plan or ask for routine decisions. Respect host stops, budget exhaustion, permission boundaries and safety checks. Save the next experiment and exact resume command privately before stopping. Resume from that record on the next authorized invocation. No autonomous runtime is implied by this file.

## Acceptance and handoff

Freeze and hash all inputs before measurement. For the independent benchmark begin timing before build and input loading, include search, scheduling, output and full independent verification. No hidden precomputed answers, accumulated runs or paused timers. Report any warm-start portfolio separately with its parent and changed rows. A session too short for an hour test can still report a measured shorter run.

Require 1,000 unique expected IDs, exact legal replay, total below 100,000 and at most 3,600 seconds in the same run. Reproduce from a clean private workspace. Report any failed condition explicitly. Save only validated, strictly shorter proposals for later merging, keyed by dataset and parent hashes. The merger must re-read the current state, retain the best valid row, reject regressions and repeat independent replay before promotion.

Preserve code, build steps, seeds, test results, negative findings, candidate deltas and restore instructions in a separate authorized private backup. Verify owner-only access, SHA-256 and read-back when available. If writes are unavailable keep a private local checkpoint and mark it unsynced. Never expose secrets or private data in logs. Give the owner a short private report with measured score, time, coverage, failures, backup status and next action.

## Public reading

- [ESA PaGMO](https://www.esa.int/gsp/ACT/open_source/pagmo/) — compare populations and optimization methods.
- [NASA parallel basin hopping](https://ntrs.nasa.gov/citations/20180002379) — independent restarts and wall-clock evaluation.
- [DeepMind AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) — automatic evaluation of algorithm variants.
- [DAG-aware rewriting](https://web.cecs.pdx.edu/~mperkows/CLASS_573/febr-2007/p532-mishchenko.pdf) — shared computation costs.
- [Google constraint optimization](https://developers.google.com/optimization/cp/) — feasibility and scheduling.
- [IBM Grover search](https://quantum.cloud.ibm.com/learning/en/courses/utility-scale-quantum-computing/grovers-algorithm) — theoretical search context. Use measured classical results here.
