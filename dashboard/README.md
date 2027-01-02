# PARL dashboard
Vercel project parl-mission, production domain parlhq.vercel.app. Public report uses a dated historical wave snapshot and dynamically reads validated public GitHub Actions leaderboard totals. It does not claim a notebook is a competition submission. Private score and outputs require the existing PARL access key (SHA-256 hex in PARL_KEY_HASH).
 
Required production env:
- KAGGLE_API_TOKEN (preferred), or KAGGLE_USERNAME and KAGGLE_KEY, belonging to the exact submitted account.
- PARL_KEY_HASH (existing SHA-256 of owner access key).
- GOOGLE_DRIVE_CLIENT_ID, GOOGLE_DRIVE_CLIENT_SECRET, GOOGLE_DRIVE_REFRESH_TOKEN, PARL_DRIVE_FOLDER_ID (dedicated owner-only folder; OAuth scope must allow upload/read).
 
No secrets, real file content, or private submission IDs in source. No submission endpoint. List latest or explicit version; pin version before downloading. Multi-file selection downloads a ZIP; 4 MiB total limit, split large selections. Drive save deduplication is best-effort for serial requests and checks upload checksum. No concurrent sync guarantee. Public dashboard retains historical research snapshot rather than exposing the private research ledger.
 
Run: node --test test/backend.test.cjs. Deployment source root is this directory. Existing Vercel project was an inline deployment, not Git-linked; deploy this directory explicitly (do not create a new project).

## Kaggle Mission Control (owner-only)
Open `/#outputs`, enter the existing PARL access key and unlock Mission Control.
- Choose a CSV in the pinned notebook output list, or select a local CSV/ZIP (3 MiB local upload cap; ZIP must contain only root CSV files). Review and explicitly confirm the official Santa 2026 submission.
- Choose a Python file or paste Python code (512 KiB). Review and confirm the push to the existing notebook. The backend checks the current version and idle status, preserves returned input sources, preserves script/notebook type, and forces privacy, CPU-only, internet off, and a one-hour session cap. For notebook type, Python is wrapped in a one-cell notebook.
- Acknowledged submissions are tracked by Kaggle's exact returned reference; run status is pinned by returned version. Auto-refresh is bounded to 20 reads per operation, then use the Refresh controls. No automatic write retries. On uncertain outcomes refresh history/status before requesting any new operation.
- The two-minute signed confirmation is bound to the exact operation and payload. Warm-instance replay protection and Kaggle submission-marker/version checks reduce duplicate attempts; independent concurrent serverless invocations are not a durable distributed lock.
- All tests use injected mock transports: `node --test test/*.test.cjs`. Never use actual competition submissions or kernel pushes as smoke tests.


## Live Overview and three-step owner desk
The public Overview exposes only the requested official best-score trajectory and aggregate rank/top-four data, not raw submission records or credentials. Rank is based on Kaggle's authenticated competition rank when present, falling back to exact account/team matching on bounded public leaderboard pages; incomplete scans are never reported as unranked. The last successful public summary is retained in the browser and warm server cache, with separate original sync timestamps. Owner submission history and writes remain protected. Date-only research snapshots are labeled date-only; actual instants are rendered in Asia/Kolkata with seconds.
`node --test test/*.test.cjs` runs backend mocks; with Playwright and Chromium installed, `PARL_BROWSER_TEST=1 node --test test/responsive.test.cjs` checks 360/390/430/1280/1440/1920px at the browser level with no network writes.
