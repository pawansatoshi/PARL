# PARL dashboard
Vercel project parl-mission, production domain parlhq.vercel.app. Public report uses a dated historical wave snapshot and dynamically reads validated public GitHub Actions leaderboard totals. It does not claim a notebook is a competition submission. Private score and outputs require the existing PARL access key (SHA-256 hex in PARL_KEY_HASH).
 
Required production env:
- KAGGLE_API_TOKEN (preferred), or KAGGLE_USERNAME and KAGGLE_KEY, belonging to the exact submitted account.
- PARL_KEY_HASH (existing SHA-256 of owner access key).
- GOOGLE_DRIVE_CLIENT_ID, GOOGLE_DRIVE_CLIENT_SECRET, GOOGLE_DRIVE_REFRESH_TOKEN, PARL_DRIVE_FOLDER_ID (dedicated owner-only folder; OAuth scope must allow upload/read).
 
No secrets, real file content, or private submission IDs in source. No submission endpoint. List latest or explicit version; pin version before downloading. Multi-file selection downloads a ZIP; 4 MiB total limit, split large selections. Drive save deduplication is best-effort for serial requests and checks upload checksum. No concurrent sync guarantee. Public dashboard retains historical research snapshot rather than exposing the private research ledger.
 
Run: node --test test/backend.test.cjs. Deployment source root is this directory. Existing Vercel project was an inline deployment, not Git-linked; deploy this directory explicitly (do not create a new project).