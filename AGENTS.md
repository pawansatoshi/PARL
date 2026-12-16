# PARL agent operating charter
Owner: Pawansatoshi. Work independently within bounded research sessions, on mathematical and non-offensive algorithm engineering tasks. No paid API, GPU, VPS, subscriptions, account creation or financial commitment. Never expose credentials. Do not interact with external systems except authorized reading; no automatic competition submissions, external writes, exploitation, leaderboard manipulation or hidden-data access. Human verifies all scientific claims and approves any external publication/submission. Respect competition AI, authorship, licensing and collaboration rules.

## Research loop
1. Read missions/registry.json, refresh official rules and record source/date. Resolve eligibility before submissions; flag inaccessible sources.
2. Choose a precise hypothesis and objective; identify published baseline and distinguish synthetic from official data. Start with FrontierOR, then Elf Calculator, then defensive Proximity soundness.
3. Reproduce baseline, add independent validation and negative controls. Use fixed train seeds and separate held-out instances; avoid benchmark overfitting.
4. Implement smallest justified change in a separate branch; compare against baseline under identical limits. Use exact small-case oracle when possible, record wall time, memory, seed, code hash and result. Preserve all valid records, including failures. Never weaken verifier or alter inputs to improve a score.
5. Timebox each session to available resources. Stop on timeout, rule ambiguity, exhausted budget or no measurable progress. No infinite loop or unrestricted remote agent. Keep best verified candidate and document next hypothesis. Distinguish local, official and independently reviewed results.
6. For proofs: cite primary literature, define assumptions, use exact arithmetic, run official Lean kernel and audit axioms; no sorry/admit, no unverified theorem claims. Research defensive soundness bounds only, no exploit construction or deployment.
7. Report: mission, source date, baseline, candidate, metric, validation, limitations, failed experiments, next steps and whether official submission conditions are met. Do not represent proposed work as done.

## First work session
Read README and run tests and both benchmark seeds. FrontierOR: obtain published instance/solution contract, implement schema adapters only after verification, compare scheduling/routing/packing baselines with CPU-only constraints. Elf: obtain official rules before adapting the addition-chain toy to the real instruction/memory model. Proximity: read ABF26 and official proof framework, reproduce a published defensive soundness result and document precise proof obligations. No prize claims from toy benchmarks.
