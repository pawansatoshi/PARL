# Gemini AI Studio • PARL parallel mission • 28 December 2026

**Goal** — build and test an independent engine that reaches at most 99,999 instructions across all 1,000 scored Elf Calculator puzzles in a single reproducible run of at most 3,600 elapsed seconds. This is a research target. An official rank requires separate evidence.

## V8 handoff and V9 research brief

**First response requested from Gemini** — give the owner three ranked, technically distinct ideas. Include at least one idea outside the list below. For each, identify the bottleneck, give a worked synthetic example, state the computational cost and describe a cheap test that would disprove the idea. Explain which previous failure it addresses. Select one and run the smallest useful experiment if authorized. Distinguish measured evidence from a forecast.

**Minute benchmark** — save at least 1,001 instructions from the latest verified private parent within 60 wall seconds. A precompiled binary is allowed for this comparison. Include input loading, search, serialization and independent replay in the clock. Report compile time separately. The one-hour independent challenge above has a separate clock and includes the build. Do not combine savings across independent runs and label them a one-minute result.

This public brief summarizes the owner's research conversations through V8. Detailed results, private mathematical discoveries, source archives and competition data stay in the authorized private workspace. Read the private V8 README and research notes before claiming to reproduce them. If unavailable, name the exact gap, still propose ideas from this brief and use synthetic inputs for testing.

## Start now

1. Read AGENTS.md, missions/registry.json (historical), CHAMPIONSHIP_MASTER_EXECUTION.md and FINAL_AUTONOMOUS_CHAMPIONSHIP_MISSION.md in missions. Keep PARL in Python and C++. Preserve all working files, tests, guards and existing workflows. No app conversion, web preview work, new platform or AXIOM dependency.
2. Check the [official rules](https://www.kaggle.com/competitions/santa-2026/rules) and authorized execution scope before using restricted data. The public rules page did not return readable text during the 28 December handoff. Respect preflight-only mode, provider limits, competition terms and private access. Never set fake runtime variables, broaden permissions or use paid resources. No public competition artifacts, no submission and no automatic deployment.
3. Use the existing restricted vault to locate the latest available verified state and the private HyperSearch V8 recovery bundle (look in the existing private backups and champions folders, with V7 and V6 as older references). Inspect its README, checksums, bound analysis, verifier and experiment history. Check dataset identity and replay every row before accepting any baseline. Independently compare newer work by puzzle. A restricted connector may see only some files. Never infer that the latest visible file is the best. If access or rules block real runs, implement the independent generator and its tests using original synthetic cases only. State the blocker and keep that evidence separate.
4. Work in an isolated private Gemini directory. Leave the other research track's live champion, candidate inbox, scheduler and SQLite files untouched. Maintain separate experiment IDs, seeds and output paths. No public implementation commits.

## What earlier research teaches

- Early work explored addition chains, common arithmetic subexpressions, exact small-state search, dependency rewriting and local circuit repair. Small-case optima are useful regression oracles. Faster enumeration alone does not establish a better final score.
- Global symbolic formulations can admit cycles. Count executable arithmetic including generator construction, all intermediate operations and recomputation. Enforce register lifetimes and legal positive integers throughout. Reject impossible schedules.
- V1–V4 explored alternative recipes, coordinated changes, parallel search and bounded restarts. V5 explored incremental cost updates. V6 explored paired intermediate construction. Read the private archive for implementation details and controlled comparisons. Do not conflate portfolio savings with one timed run.
- A lower bound for a fixed set of allowed values applies only to that set. Changing the value generator can invalidate the bound. Compare distinct value sets. Record exact assumptions and use tiny exhaustive counterchecks.
- Prior exploratory families include clustered and widely separated targets. Profile the current data again before allocating work. Retire unsuccessful variants unless a changed hypothesis justifies a repeat. No quantum acceleration has been demonstrated.

## What is already built

The public Python lab contains synthetic scheduling and addition-chain tasks. It cannot establish the quality of the private solver. The private workflow has already read real scored CSV inputs, compiled optimized C++ workers, replayed 48-register programs in Python, recorded trials, compared rows, exported CSVs, and tested offline recovery. Local runner tests, a live preflight, scheduled research and an official submission are separate events. Verify each independently. Never infer that private V8 is deployed from a green public workflow.

|Stage|What was explored|What to carry forward|
|---|---|---|
|Early recovery|Historical portfolio comparison, dead-code elimination, value walks and dependency rewrites|Recover first. Many local variants exhausted their easy gains.|
|Exact methods|Small-case enumeration, target closure, intermediate synthesis, bounds and mixed-integer models|Keep exact small cases as tests. Reject cyclic graphs and unexecutable schedules.|
|Agent experiments|Specialist pilots, shared intermediates, mixed radix, evolved circuits, independent solvers and recombination|Count net wins against the incumbent under matched budgets. Additional agents alone did not demonstrate a breakthrough.|
|Automation|Budgeted C++ jobs, SQLite history, checkpoint recovery, Drive preflight and separate proposals|Inspect archive interiors when authorized. Verify schema and dataset identity. A prior inbox version mismatch could block an otherwise valid proposal.|
|V1–V4|Shared expressions, temperature replicas, grouped changes and timed restarts|Track both wall time and cumulative CPU.|
|V5–V6|Incremental scoring, paired construction, restricted search-space diagnostics and a reusable offline portfolio|A fixed vocabulary can impose a hard limit. Recalculate bounds after changing it.|
|V7|Bidirectional expression search and inexpensive rejection tests|Compare against a fresh control. Repeated passes can show diminishing returns.|
|V8|Exact arithmetic alternatives inspired by near-base calculations, pairing and multiple representations|Read the private controlled comparison and the separate follow-up. A single paired benchmark cannot establish sustained throughput.|

### What the literature and mathematics suggest

- Earlier work considered addition chains, vector chains, multiple constant multiplication, shared circuit extraction, equality saturation, stochastic optimization and evaluator-driven program search. Free shifts, fractional division, unbounded registers and uncharged constants do not transfer to this machine.
- [Santa 2023](https://www.kaggle.com/competitions/santa-2023/writeups/kmcoders-1st-place-solution) illustrates prioritizing puzzle families. [Santa 2024](https://github.com/Lgeu/santa2024) illustrates iterated local search and screening. [Santa 2025](https://www.kaggle.com/competitions/santa-2025/writeups/1st-place-genetic-algorithm-and-gpu-relaxation) illustrates diversity in a population. Use original implementations and respect the rules.
- [Near-base arithmetic](https://uou.ac.in/sites/default/files/slm/VAC-12.pdf), Euclidean division, Gauss-style pairing, Pascal expansions and Ramanujan-style multiple representations suggest testable integer operations. Charge all steps. A direct multiplication is already one instruction.
- Check Fibonacci and Pythagorean patterns empirically. Descartes and Archimedes suggest indexing and bounding analogies. The cited examples from Newton, Euler, Fermat, Galois, Riemann, Cantor and Gödel did not establish a faster executable program. Hardware rankings, quantum search, nanotechnology and aerospace simulations supply context only. Require measurements on this task.
- Read the [evaluation specification](https://www.kaggle.com/competitions/santa-2026/overview/evaluation). All scored programs count. There is no public/private leaderboard split. Holdouts here evaluate search policy choices. A classifier's accuracy, AUC or predicted score cannot replace valid arithmetic programs.

## V9 questions to challenge

1. Can adaptive large-neighborhood search remove and rebuild a group of related outputs while retaining useful boundary values? Compare with single-recipe mutation. Include scheduling cost and test whether sharing reduces total executable length.
2. Can a fresh generator beat the existing bank on expensive cases? Try sharing work across outputs. Measure genuinely new reachable values, then replay the complete program. Keep incumbent programs hidden for the independent generation track.
3. Does a learned selector beat a fixed allocation? First inspect whether the ledger contains comparable trials and failed attempts. Split by puzzle family and ID to prevent leakage. Compare a simple rule with a small model only if data supports it. Include inference overhead. LightGBM, CatBoost and Optuna are optional proposals, not installed capabilities.
4. Can diversity-preserving crossover or evolving the proposal algorithm outperform simple per-puzzle merging? Reject illegal offspring immediately. Compare against the strongest single engine on unseen seeds.
5. If a pilot looks promising, repeat matched runs using several seeds. Report median savings, spread, regressions, peak memory, timeouts and CPU cost. Keep threshold tests separate from retrospective portfolio merges. No automatic additional spending.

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
