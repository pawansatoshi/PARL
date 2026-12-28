# PARL V16 deployment

The Worker emits one UTC date into a queue. A queue consumer inserts it once into D1. GET /ready returns only the current UTC date and a boolean. It cannot dispatch GitHub jobs. The root page displays signal status only. GitHub checks the signal on its own schedule. No private payload or token belongs in Cloudflare. The private code runs on a standard GitHub runner. State is a separate, append-only series inside the original restricted vault. It does not update the ChatGPT mutable file.

## Test before enabling

From the repository root run these checks with Node 24 and Python 3.11+.

    node --test cloudflare/test.mjs
    python3 -m unittest discover -s tests -q

## Deployment order

1. Keep PARL_V16_ENABLED unset. Use a Workers Free account only. In cloudflare/ use an authenticated Wrangler 4 installation to run the commands below. Do not accept paid upgrades. Reuse existing resources only if they belong to this deployment.

       wrangler queues create parl-v16-jobs
       wrangler d1 create parl-v16-slots

   Put the returned database ID in the local wrangler.jsonc. Run wrangler deploy. No Cloudflare secrets are needed in GitHub. The queue handler initializes D1 at first scheduled delivery. Before that a 503 is expected. After delivery check /ready at the assigned HTTPS hostname. Set PARL_V16_HOST to that hostname only, without scheme or path.

2. Review and merge the research branch into main. Use the existing parl-research environment restricted to main. Keep the existing PARL_DRIVE_CONFIG environment secret private. Set no tokens in repository files. The workflow only accepts the pinned engine archive. Never run untrusted code with live secrets.

3. For a single-writer handoff, pause the previous ChatGPT task just before import and wait for any active batch to finish. Download the approved engine ZIP and current live JSON privately on the device with the existing ~/.parl/PARL_DRIVE_CONFIG.json. From this checkout run the following once using the actual local paths. The restricted Google app creates its own private copies because files created by another app may be invisible to drive.file. Repeating an identical import is safe. A differing live state is rejected.

       python3 -I tools/v16_seed.py /path/to/engine.zip /path/to/live.json

4. Use Run workflow on PARL V16 private engine on main for a read-only preflight. It cannot launch an optimization manually. If import or verification fails, keep V16 disabled and resume the previous task. Only after a successful preflight, verified zero overage, private vault space and a positive /ready, set repository variables PARL_ZERO_OVERAGE_VERIFIED and PARL_V16_ENABLED to 1. Avoid running the legacy scheduler concurrently on the same budget. The new job shares its concurrency lock but has a separate ledger. Each V16 batch runs at most 600 solver jobs with 0.36 nominal CPU seconds each. Compilation and validation are additional. Do not charge paid resources.

5. Check the first scheduled job and verify a new restricted state snapshot. A signal alone does not prove computation. The Worker schedules 00:15 UTC and GitHub polls 00:47 UTC on Dec 29–31 and Jan 1–28. The absolute cutoff is Jan 28, 2027 at 23:59 UTC. A failed batch after a lease waits for the next UTC day. The latest V16 state JSON plus pinned ZIP recovers the CSV locally via python3 mission.py check with state.json in the unpacked directory.

## Stop and rollback

Set PARL_V16_ENABLED to 0. Wait for active work to finish, preserve the newest verified state, and remove the Cloudflare cron if no longer used. Do not switch back to an older snapshot without comparing per-puzzle results. No submission or leaderboard claim is made.
