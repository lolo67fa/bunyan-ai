# Production releases (Railway: project `bunyan-club-demo`, service `bunyan`, environment `production`)

Last known good: `34197ce766f9001572f34db00a1fde5edce42dae`

That line is the rollback target. `scripts/railway_deploy.py` reads it, and
[DEPLOY-RUNBOOK.md](../DEPLOY-RUNBOOK.md) explains how to redeploy it. Update it **only** after a
deployment passed every post-deployment check.

A rollback rebuilds this commit from Git. It does not depend on an old deployment still being
listed in Railway: after a new deployment, Railway marks the earlier ones `REMOVED`, as happened
on 2026-12-02.

| Date (UTC+3) | Commit | Railway deployment | Result | Evidence |
|---|---|---|---|---|
| 2026-12-03 12:52 | `34197ce` (PR #28, deployment hardening) | `09be9b53-d6c0-4aab-9915-2853c73a161e` | **Live, verified**: first release through `scripts/railway_deploy.py` and the first with the health check `/health` (60 s) on the service | `railway_deploy.py deploy`: every pre-check and 12/12 post-checks passed (QA 8/8, preview verified, ZIP, isolation, CSRF). Variables (17) and `/data` (49 MB) unchanged; 0 errors in the logs; the project created before the 2026-12-02 releases still renders |
| 2026-12-02 21:39 | `8afcef3` (PR #27, preview fix) | `d3730193-db6b-46e2-a67a-5b22dbee2b09` | **Live, verified**: see below | Live checks in Chromium: an old project, a new project, desktop and phone, ZIP, isolation, CSRF; `railway_deploy.py smoke` 12/12 on 2026-12-03 |
| 2026-12-02 21:36 | `8afcef3`, uploaded from a Windows checkout | `f766f385-3076-46c9-8b3b-1e30ed16b644` | **Crashed**: `docker/entrypoint.sh` had CRLF line endings | Railway logs: `exec … bunyan-entrypoint: No such file or directory`. About 5 minutes of downtime. Fixed by uploading the same commit with LF line endings |
| 2026-11-21 20:20 | `12a0dbf` (PRs #22, #23) | `d0d16d96-70d0-4491-b406-3f38903969f2` | Live until 2026-12-02, then marked `REMOVED` by Railway | `docs/SUBMISSION.md` §5 |

What was verified for `d3730193`:

- QA 8/8 and preview verification `verified` on a new Arabic booking project.
- A project created before the deployment now renders, with no regeneration.
- The ZIP works standalone.
- Other guests get 404.
- A cross-site write gets 403.
- Paid AI is off, and all 17 variables are unchanged.
- The `/data` volume is unchanged (48 MB).
