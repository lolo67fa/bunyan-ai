# Production deployment runbook (Railway)

The safe, repeatable way to release BUNYAN AI to the live demo and to roll it back. It applies to
the existing service only: project `bunyan-club-demo`, service `bunyan`, environment `production`,
volume `bunyan-volume` at `/data`. **Never create a second service.** It is not needed, and it
costs money.

Tooling: [`scripts/railway_deploy.py`](../scripts/railway_deploy.py) runs every check below.
[`scripts/check_deploy_files.py`](../scripts/check_deploy_files.py) is also run by CI on every
push. Release log and rollback target: [`docs/deploy/RELEASES.md`](deploy/RELEASES.md).

## One-time setup on a computer

1. Install the official Railway CLI from https://github.com/railwayapp/cli/releases.
   - Prefer a release that is at least two weeks old.
   - Check that the file's SHA-256 matches the `digest` GitHub shows for the asset.
   - Set `RAILWAY_CLI` to its path if it is not on `PATH`.
2. **The lead signs in herself**: `railway login` opens the browser. Nobody else handles the token.
   Sign out when done: `railway logout`.
3. Python 3.10+ and git. Docker is optional locally, because CI builds and starts the image on
   every push (job `docker-image`).

## Pre-deployment checklist

`python scripts/railway_deploy.py check --commit <sha>` is read-only and checks all of these.
Tick them in the release PR:

- [ ] The commit is on `origin/main`, and CI passed **on that exact commit** (the script reads the
      GitHub check runs).
- [ ] The release is built from a **fresh, clean checkout of that commit**, made with
      `core.autocrlf=false`. Never upload a Windows working folder.
- [ ] Deployment files are safe:
  - no CR bytes in `Dockerfile`, `docker/*`, `*.sh`, `railway.json`, `compose.yaml` or `.dockerignore`;
  - the entrypoint starts with `#!/bin/sh` and has git mode 100755;
  - the Dockerfile strips CR and checks the entrypoint's syntax.
- [ ] The CI job `docker-image` passed: the image builds, the container starts, `/health` answers,
      and a full guest journey runs in it. It also proves that an image built from a CRLF
      entrypoint still starts.
- [ ] The Railway target is exactly project `bunyan-club-demo`, environment `production`, service
      `bunyan`.
- [ ] The volume is mounted at `/data`.
- [ ] Variables are present: `BUNYAN_AUTH=guest` and `BUNYAN_SESSION_SECRET` (32+ characters).
      Without the same secret, every guest loses their projects.
- [ ] Paid AI is off: `BA_MODE=mock`, no `ANTHROPIC_API_KEY`, `BUNYAN_LLM_ACCESS` unset,
      `BUNYAN_REPAIR` not `llm`, no `BUNYAN_TOTAL_LLM_BUDGET_USD`. QA is not switched off.
- [ ] Note the current deployment id (the script prints it) and the last known good commit in
      `RELEASES.md`.

## Deploy

```
python scripts/railway_deploy.py deploy --commit <sha> --confirm bunyan-club-demo/bunyan/production
```

The script:

1. repeats every pre-deployment check and refuses on any failure;
2. uploads the clean checkout (`railway up --detach` with explicit project, service and
   environment);
3. waits for the deployment status;
4. waits for `/health`;
5. runs the post-deployment checks.

Variables, the signing secret and the volume belong to the service. The script never reads their
values out loud and never changes them.

## Post-deployment checklist

`python scripts/railway_deploy.py smoke` checks all of these on the public HTTPS site, with the
free mock analyst:

- [ ] The homepage responds (200).
- [ ] A guest session cookie is issued: `HttpOnly; Secure; SameSite=Lax`.
- [ ] The paid analyst is off (`/llm-access` → `enabled: false`).
- [ ] A project is created, analysed (mock), approved and **completed**.
- [ ] Functional QA is **8/8**, and preview verification is **`verified`**.
- [ ] The preview is one self-contained, sandboxed document: no linked script or stylesheet,
      `sandbox` plus two SHA-256 hashes, no `'unsafe-inline'`.
- [ ] The ZIP download contains the app.
- [ ] Another guest gets **404** for the project, its preview and its ZIP. A cross-site write
      gets **403**.
- [ ] Railway logs show no `Traceback` and no crash loop (`railway logs --deployment <id>`).
- [ ] Optional, after a change to the preview or the generated apps: open an older project and the
      new one in a real browser, on desktop and phone.

If everything passed, add a row to `RELEASES.md` and move **Last known good** to the new commit.

## Rollback and recovery

Decide in this order:

1. **The new deployment crashed or `/health` fails because of how it was packaged** (for example
   line endings) and the code itself is known good: redeploy **the same commit** from a clean
   checkout with the script. This is what restored the site on 2026-12-02.
2. **The new code is at fault** (a check fails after a SUCCESS deployment): redeploy the **last
   known good commit**:
   ```
   python scripts/railway_deploy.py deploy --commit <last known good> --confirm bunyan-club-demo/bunyan/production
   ```
   This rebuilds from Git. It works even after Railway has marked every earlier deployment
   `REMOVED`.
3. **Railway still lists an earlier `SUCCESS` deployment:** Railway → Deployments → that
   deployment → **Redeploy** is the fastest way back (no build). Then run `smoke`.

In every case, the volume `/data` (projects, guest quotas, `llm_budget.json` if it ever exists),
the variables and `BUNYAN_SESSION_SECRET` stay as they are. Never delete the volume or change the
secret to recover. After recovering, run `smoke`, record the incident in `RELEASES.md`, and fix
forward in a PR.

The rollback path was checked with
`railway_deploy.py check --commit 8afcef3c8e17d0a651cafb96ebd6705c33067d0a`, a read-only run
against the live Railway project (all checks passed on 2026-12-03). Path 1 was exercised for real
on 2026-12-02.

## Incident 2026-12-02: crash from CRLF line endings

- **What happened.** The release was uploaded from a Windows checkout (`core.autocrlf=true`), and
  `docker/entrypoint.sh` arrived with CRLF.
  - Every container start failed with `exec … bunyan-entrypoint: No such file or directory`: the
    kernel looked for the interpreter `/bin/sh\r`.
  - Deployment `f766f385` crashed, and Railway had already marked `d0d16d96` `REMOVED`.
  - About 5 minutes of downtime.
- **Recovery.** The same commit was uploaded from a checkout with LF line endings (deployment
  `d3730193`).
- **Prevention (this change):**
  - `.gitattributes` keeps those files LF on every checkout.
  - The entrypoint is executable in git.
  - The Dockerfile strips CR from the entrypoint and fails the build unless it is valid `sh`.
  - CI fails on CR bytes (`check_deploy_files.py`) and builds and starts the image, including from a
    deliberately CRLF entrypoint.
  - The deploy script only ever uploads a fresh checkout with LF line endings.

## Railway configuration: what is deprecated and what is in effect

Checked with the Railway CLI v5.75.0 and the official documentation on 2026-12-03.

- **Deprecated:** Config as Code as a whole (`railway.json` / `railway.toml`); the replacement is
  Infrastructure as Code (`.railway/railway.ts`). No individual field we use is deprecated:
  `builder`, `dockerfilePath`, `healthcheckPath`, `healthcheckTimeout`, `restartPolicyType` and
  `restartPolicyMaxRetries` are all still documented.
- **Cutoff date:** the documentation gives 2027-01-01. The CLI's warning text says 2026-12-01.
- **This service does not read `railway.json` at all.**
  - `railway config migrate status` reports "No services in production read Config as Code".
  - The active deployment's effective settings come from the service itself: builder `DOCKERFILE`
    (auto-detected), restart `ON_FAILURE` with 10 retries, and **no health check path**.
  - So the deprecation changes nothing in production. `railway.json` is kept as the documented
    intent, and for anyone who links the service to config files later.
- **Health check on the service: `/health`, 60 s** (approved by the lead; set on 2026-12-03 with
  `railway api` mutation `serviceInstanceUpdate`, fields `healthcheckPath` and `healthcheckTimeout`
  only). Railway now waits for `/health` before switching traffic to a new deployment; first in
  effect for deployment `09be9b53`. Check it with
  `railway api 'query{serviceInstance(serviceId:"<id>",environmentId:"<id>"){healthcheckPath healthcheckTimeout}}'`.
  `railway environment edit --service-config … --stage` answered "No changes to apply" for these
  fields with CLI v5.75.0, so the API mutation was used. Undo: the same mutation with
  `healthcheckPath: null`.
- **Do not run `railway config apply` with a generated file.** `railway config migrate --show`
  generates a file that lists the service but **no volume**, and the documentation warns that
  `apply` can delete a volume the file does not include. A migration to `.railway/railway.ts`
  needs Node and the `railway` npm package, and must declare `bunyan-volume` at `/data`. Do it as a
  separate, approved change. Run `railway config plan` and check it shows no destructive change
  before any `apply`.
