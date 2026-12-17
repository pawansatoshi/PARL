# Pawansatoshi Autonomous Research Lab (PARL)
Discover. Prove. Optimize. Verify.

Owner: Pawansatoshi. AI-assisted mathematical discovery, scientific research and algorithm optimization. Zero-dependency Python starter; not a continuously running AI service or official competition entry.

## Start
Python 3.10+:
```sh
python -m unittest discover -s tests -v
python -m parl.lab --seed 698
python -m parl.lab --seed 2027
```
The scheduling and addition-chain benchmarks are synthetic proxies only, not official competition scores or novel discoveries. Results include candidate witnesses, baseline and exact small-case optimum values, seed and source hash.

## Research
Read AGENTS.md and missions/registry.json. FrontierOR first, Elf Calculator second, Ethereum Proximity defensive soundness third. Verify official rules, eligibility, deadlines, AI policy and scoring before competition-specific work or submissions. Use free resources and bounded CPU experiments. CI runs manually or on PRs, not continuously. Hosted CI may consume plan quotas.

## Sources
- https://frontieror-challenge.com/
- https://www.kaggle.com/competitions/santa-2026 (rules not verified)
- https://proximityprize.org/
- https://better.codes/

This repository is public at initialization. Keep unpublished research and secrets out of it; switch to private before committing confidential findings. Do not change other repositories. Human review required before competition submission.

## Santa 2026 status

Use **Actions → Santa 2026 read-only status → Run workflow** on main.
Only manual dispatch in pawansatoshi/PARL on main can reach the status step.
Configure the repository Actions secret KAGGLE_API_TOKEN with an official
[Kaggle API token](https://www.kaggle.com/settings/api). Never put a token
in a command, workflow input, report or issue. Treat anyone with repository
write access as trusted with repository secrets. Protect main and review
workflow, helper, action pins and lockfile changes before dispatching.

The public job prints sanitized status counts from the newest 200 submissions,
the team's UTC daily allowance and valid total, leading scores, and a confirmed
public team position when available. The allowance comes directly from
Kaggle's submission-limits endpoint. The API can return all zeros before
team enrollment. These numbers alone do not establish eligibility.
A public position uses the rank in Kaggle’s public leaderboard CSV.
The code reads the CSV in a temporary directory and discards it. If the
export is unavailable, it uses the one-based order of the live API view. The checker matches a public submission ID against the authenticated
account. The fallback scans at most 40 pages for rank, or just the top page
if there is no completed submission. ID checks cover at most eight teams
tied at the best recent public score. An unconfirmed match leaves rank unknown.
If a check fails, only the stage is reported. Check the secret, competition
enrollment, API availability and CLI format privately.

The token is available only to the final step, after Git checkout and a
hash-locked CLI installation. No dataset, submitted file or solution access,
artifact uploads, response dumps, automatic triggers, or submission path.
The status job has read-only GitHub permissions. Kaggle's token may confer
broader rights than this program uses. Keep local program scores and comparisons
private. Run offline tests with `python -m unittest discover -s tests -v`.

[Official CLI](https://github.com/Kaggle/kaggle-cli) ·
[Rules](https://www.kaggle.com/competitions/santa-2026/rules) ·
[Leaderboard](https://www.kaggle.com/competitions/santa-2026/leaderboard)
