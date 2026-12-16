# Competition review · 16 December 2026 UTC

This review covers published conditions. Individual eligibility, registration and rights have not been established. Applications, payments, team changes and submissions were not attempted. Refresh sources before participation.

## FrontierOR

[Terms](https://frontieror-challenge.com/terms) · [FAQ](https://frontieror-challenge.com/faq) · [Format](https://frontieror-challenge.com/docs/main/submission-format) · [Scoring](https://frontieror-challenge.com/docs/main/scoring) · [Problems](https://frontieror-challenge.com/docs/problems)

* Age 16 or over, one account per person and one team at a time. Registration, team formation and track lock close 27 December 2026 at 23:59 EST. Qualification runs 4–31 January 2027, four rounds of 15 problems. Final rules are due 1 February, finals 8–14 February. Main track pays prizes, with $21,000 total and $10,000 first.
* The team's agentic workflow must produce the algorithms. People may improve the workflow but cannot edit the algorithms by hand. Preserve generation records and confirm workflow eligibility before considering any code. Team ownership remains subject to an evaluation license. Private instances are confidential. Portal scraping, cross-team collusion and reconstructing hidden inputs are prohibited.
* Main track uses Python 3.12 or 3.14 and open-source dependencies only, 2 vCPU, 4 GB RAM, no network. The per-instance limit is 10, 60 or 300 seconds. Testing uses 60 seconds. A 4 MB archive contains a self-contained solve.py per slug. It receives --problem, --instance, --output and --time-limit. Exit successfully with a schema-conforming JSON solution of at most 16 MB and a recomputable numeric objective_value.
* Four testing submissions per team per day, then one per day, resetting at midnight EST. A feasible ratio against a reference is capped at 2, with sign and zero rules in the scoring guide. Failures and missing problems score zero. Private-instance means are averaged by problem. Lower relative running time breaks ranking ties. Testing scores do not count.
* Reviewed testing schemas for [crew](https://frontieror-challenge.com/problems/hoffman1993), [orienteering](https://frontieror-challenge.com/problems/fischetti1998) and [unsplittable network flow](https://frontieror-challenge.com/problems/barnhart2000). Wei packing uses the separately published open benchmark. Public testing downloads require sign-in. The local lab has no challenge submission mechanism.

## Kaggle Santa 2026

[Rules](https://www.kaggle.com/competitions/santa-2026/rules) · [Overview, timeline and evaluation](https://www.kaggle.com/competitions/santa-2026/overview) · [Data](https://www.kaggle.com/competitions/santa-2026/data)

Kaggle's public web pages initially returned only application shells. The official SDK's read-only ListCompetitionPages method returned rules, description, evaluation, data description, timeline and prizes. The data listing required authentication. Do not accept terms or expose data on someone else's behalf.

* One account, one team of at most five people. Registered participants generally must meet the higher of age 18 and local majority, subject to the stated consent exception. Geographic, export control, entity and employer restrictions apply. Entry and team merger close 21 January 2027, final submissions 28 January, both at 23:59 UTC. Up to 100 submissions a day and two selected finals. Earlier submission breaks ties.
* $50,000 total. The Rules and Prizes pages disagree on whether the Rudolph interval begins 17 or 18 November. Resolve with the host before relying on that award. External models and tools are subject to accessibility, licensing and reasonableness requirements. No private code sharing between teams. Protect the competition files even though the data-use terms are broad. Public generic code here uses only published semantics and synthetic inputs. Check forum visibility and open-source obligations before competition use. Winners must provide reproducible code and a write-up within 14 days. The specific winning license options are CC BY 4.0 or Apache 2.0.
* All 1,000 scored puzzles must be legal. Total instructions are minimized, with no split or partial credit. UTF-8 CSV uses id and program, each scored ID exactly once. Programs have ≤4,096 instructions and ≤131,072 UTF-8 bytes per program cell. All 48 registers are initially undefined except listed starts. Read both sources before writing. Repeated operands and overwrites are legal. Use positive integers through the puzzle limit ≤10¹⁸ with addition, subtraction, multiplication and exact division. A target counts at first appearance even if overwritten. Every instruction counts. There are 200 separate practice puzzles.

## Ethereum Proximity

[Grand prizes](https://proximityprize.org/) · [Program terms](https://proximityprize.org/terms/) · [Companion](https://better.codes/) · [Companion program](https://better.codes/program-terms) · [Platform terms](https://better.codes/terms)

Grand challenges are preliminary. The $1 million program closes 31 December 2027 at 23:59 UTC under published terms. Legal capacity and age 18 or over are required. Judges are excluded. A grand-prize submission requires reputable peer-reviewed acceptance, an open academic preprint with a timestamp, a PDF explaining the result and prior work, accurate author, conflict and material AI disclosures, and responsible human verification and editing. The public timestamp can affect priority. Formal proof is encouraged.

The separate companion uses Lean and an independent verifier. All four tracks have protected definitions. This project considers defensive lower certificates only. The platform permits AI agents, requires a GitHub account and imposes age, sanctions, provenance, immutable-record and licensing conditions. Platform access starts at 13, or 16 in the EEA or UK. Award eligibility still requires age 18. Promoted work is Apache 2.0, and additional data collection is subject to platform opt-out. Do not send nonpublic material to the platform. No competition target or checker was modified. Local arithmetic and smoke tests cannot earn a ranked score.
