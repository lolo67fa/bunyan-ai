# BUNYAN AI — Technical Documentation

Architecture, AI workflow, engineering decisions, challenges, test evidence and team contributions.

| | |
|---|---|
| **Baseline** | `main` @ [`03ea778`](https://github.com/lolo67fa/bunyan-ai/commit/03ea778), November 21, 2026 |
| **Latest CI on that commit** | [run 44944833894](https://github.com/lolo67fa/bunyan-ai/actions/runs/44944833894): success |
| **Live demo** | https://bunyan-production-dfa4e72b.up.railway.app |
| **Product requirements** | [BUNYAN-PRD.md](BUNYAN-PRD.md) ([PDF](BUNYAN-PRD.pdf)) |
| **Submission package** | [docs/submission/](submission/) (all PDFs, slides, speaker notes, diagrams, compliance checklist) |
| **Evidence sources** | Code on `main`, Git history, PRs #1–#24, GitHub Actions logs, [docs/SUBMISSION.md](SUBMISSION.md), [docs/AI-RELEASE-PLAN.md](AI-RELEASE-PLAN.md), [docs/ghala-contribution-audit.md](ghala-contribution-audit.md), [DEPLOY.md](../DEPLOY.md), and test runs repeated for this document on November 29, 2026 |

**Evidence labels used below.**

- **CI:** executed in GitHub Actions on `main`.
- **Re-run:** executed again for this document on November 29, 2026 (Windows, Python 3.10, without
  Node.js, so browser cases skip).
- **Recorded:** reported in the repository's delivery documents by the team; not repeated here.
- **Simulated model:** a stand-in client replays a saved real model answer or returns a canned answer.
  No network call, no cost.

---

## 1. System architecture

![BUNYAN AI system architecture](diagrams/bunyan-architecture.svg)

Editable source: [`docs/diagrams/bunyan-architecture.mmd`](diagrams/bunyan-architecture.mmd) (Mermaid).

### 1.1 Components

| Component | Code | Responsibility |
|---|---|---|
| React frontend | `frontend/` (React 19, Vite 7, JavaScript/JSX) | Idea input, clarification and approval screens, live stage tracking, Tests view, preview, download; Riyadh theme (light/dark, RTL/LTR) |
| FastAPI backend | `backend/main.py` | REST API, guest sessions, owner checks, quotas, starts the pipeline after approval, serves artifacts, preview and ZIP |
| Security layer | `backend/security.py`, `backend/llm_access.py`, `backend/llm_budget.py` | Signed guest cookies, per-owner isolation, limits, Origin check; protected real analyst and lifetime AI budget (off in production) |
| Orchestrator | `backend/orchestrator/pipeline.py`, `qa_stage.py` | Runs Architect → Developer → QA → repair loop → Project Manager, records every status change, stores artifacts |
| Business Analyst | `backend/agents/business_analyst/` | Idea → `requirements.json`; `mock` or `llm` mode |
| Software Architect | `backend/agents/architect/` | Requirements → `architecture.json` (deterministic) |
| Developer | `backend/agents/developer/`, `templates/crud/` | Architecture → `index.html`, `style.css`, `app.js`; repair strategies |
| QA Tester | `backend/agents/qa_tester/`, `tests/e2e/` | 8 fixed Playwright checks in Chromium → `test_report.json` |
| Project Manager | `backend/agents/project_manager/` | All outputs → `project_plan.md`, `risks.md` (rules mode) |
| Storage | `backend/storage.py`, `/data` volume | One JSON record per project plus its files |
| Deployment | `Dockerfile`, `compose.yaml`, `railway.json`, `docker/entrypoint.sh` | One image with the frontend build, backend, Node.js 22 and Playwright Chromium |

### 1.2 How the components communicate

1. The browser talks only to FastAPI (same origin), over REST/JSON, with a signed guest cookie.
2. FastAPI calls the Business Analyst within the request in `mock` mode and in a background task in
   `llm` mode, because a real analysis can take minutes (`start_analysis`, `backend/main.py`). The
   project record is saved after every state change.
3. Approval (`POST /projects/{id}/approve` with `{"approved": true}`) starts the orchestrator in the
   background. The frontend polls `GET /projects/{id}` to show the current status and agent.
4. Agents never call each other. The orchestrator passes **files with validated schemas** from one
   agent to the next.
5. QA runs the generated app on `127.0.0.1` in Chromium with secrets removed from its environment.
6. Preview and ZIP are served by FastAPI from the project folder; the preview carries
   `Content-Security-Policy: sandbox` (no network, opaque origin).

## 2. The AI workflow

![BUNYAN AI workflow](diagrams/bunyan-ai-workflow.svg)

Editable source: [`docs/diagrams/bunyan-ai-workflow.mmd`](diagrams/bunyan-ai-workflow.mmd). Status
names are the exact `project["status"]` values in `backend/main.py` and `backend/orchestrator/pipeline.py`.

### 2.1 Step by step (verified against the code)

| # | Step | Where in the code | Status |
|---|---|---|---|
| 1 | The user enters an idea | React idea page → `POST /projects` with `{"prompt": "..."}` | — |
| 2 | FastAPI validates it (3–4,000 characters, must contain letters) and creates the project for the guest | `backend/main.py`, `backend/schemas/contracts.py` | `analyzing` |
| 3 | The Business Analyst writes `requirements.json` | `business_analyst.analyze()` | → `awaiting_clarification`, `awaiting_approval` or `rejected` |
| 4 | Clarification: the user answers blocking questions; the analyst runs again | `POST /projects/{id}/answers` | back to `analyzing` |
| 5 | Review: the user approves, or requests changes with feedback (≥ 3 characters) | `POST /projects/{id}/approve` | `analyzing` (revision) or the pipeline starts |
| 6 | The Architect writes `architecture.json` | `pipeline._design` → `build_architecture()` | `designing` |
| 7 | The Developer generates the app | `pipeline._develop` → `generate()` | `developing` |
| 8 | QA runs 8 checks in real Chromium | `pipeline._test` → `run_qa()` | `testing` |
| 9 | If QA failed: repair (at most 2), and QA re-tests only after a repair that changed files | `pipeline._repair_loop` | `repairing` ↔ `testing` |
| 10 | The Project Manager writes the plan and risks from the real results | `pipeline._document` | `documenting` |
| 11 | The user gets status, the Tests view, preview and ZIP | `/artifacts/{name}`, `/preview/`, `/download` | `completed` (or `failed` with a code) |

### 2.2 Agent inputs, outputs and hand-off contracts

| Agent | Input | Output | Contract (schema version) | Validated by |
|---|---|---|---|---|
| Business Analyst | idea, answers, feedback | `requirements.json` | `RequirementsDocument` 0.1.0-proposal | Pydantic + scope guard; an invalid model answer is rejected, never passed on |
| Architect | approved `requirements.json` | `architecture.json` | `ArchitectureDocument` 0.3.0-proposal (v0.3.2 adds optional `messages.invalid`) | Pydantic; refuses multi-entity or reference fields with reasons |
| Developer | requirements + architecture (+ defects) | `app/index.html`, `app/style.css`, `app/app.js` | Fixed file list | `pipeline._check_outputs` (real files, no symlinks) |
| QA Tester | the app + requirements + architecture | `test_report.json`, `qa_evidence/` | `QAReport`, exactly 8 checks | Pydantic; the summary must match the checks (no invented passes) |
| Project Manager | all of the above + repair history | `project_plan.md`, `risks.md` | PM schema 0.1.0-proposal | PM tests; must report the real QA outcome |

### 2.3 QA decision and the repair loop

- **Pass:** no check failed. The run goes to the Project Manager.
- **Fail:** QA found real defects; their messages stay in `test_report.json` and in `risks.md`.
- **Blocked:** QA could not test the app (e.g. the browser could not start). The run ends as `failed`
  with the code `qa_blocked`; the generated files remain available.

Repair loop (`pipeline._repair_loop`, `MAX_REPAIRS = 2`):

1. The first failing report is saved once as `test_report.initial.json` and is never overwritten.
2. The repair strategy runs. The live strategy, `restore_from_contracts`, rebuilds the app from the
   approved contracts and replaces every generated file that differs (SHA-256 before and after).
3. **If no file changed, the loop stops with `no_change`:** nothing is re-tested and no repair is
   claimed.
4. If files changed, QA re-tests (attempt 1, then 2).
5. The loop stops on: `passed`, `no_change`, `invalid_repair_output`, `repair_unavailable`, `qa_blocked`
   or `budget_used` (two repairs spent).
6. `repair_history.json` lists every step. The Project Manager and the Tests view show it.

### 2.4 Where a language model is used

| Place | Model call? | On the live demo |
|---|---|---|
| Business Analyst, `llm` mode | Yes: Claude `claude-opus-5-5`, Anthropic SDK `anthropic==1.8.0`, one request per analysis, retries 0, fallbacks off, output cap 32,000 tokens | **No** (`BA_MODE=mock`) |
| Protected real analyst (access codes) | Same as above, for unlocked sessions only | **No** (switched off) |
| AI repair strategy (`BUNYAN_REPAIR=llm`) | One bounded request per repair, after `restore` | **No** (experimental) |
| Architect, Developer, QA, Project Manager | **Never** | Deterministic |

What stays deterministic in production: the analyst (`mock`), the Architect's mapping, the template,
the 8 QA checks, the repair strategy (`restore`) and the PM (`mode="rules"`).

## 3. Why specialised agents

**Decision.** Five agents with one responsibility each, joined by an orchestrator and validated JSON
contracts, instead of one large component that turns an idea directly into code.

**Benefits that the history actually shows:**

- **Parallel ownership.** Five members built five agents on separate branches (PRs #2, #4, #7, #10,
  #12) and they were integrated on one branch on November 11 (`fdeb8d6`…`744223d`).
- **Contracts catch problems at the boundary.** Incompatibilities surfaced as precise, fixable errors
  (for example the Architect refusing real-LLM wording it could not map, §6.1) instead of as broken
  apps.
- **Determinism where there is one right answer.** The Architect's design note says so directly:
  everything with exactly one right answer is "derived here in code, so it is identical on every run
  and cannot be hallucinated" (`backend/agents/architect/from_requirements.py`). Only the analyst,
  which interprets free text, needs a model.
- **Honest, testable outputs.** Every hand-off is a file that a test can load. QA's report is
  rejected if its summary disagrees with its checks.
- **Cost control.** Only one step pays for a model, and that step is locked behind explicit
  configuration.

**Limitations of this design:**

- The fixed order means the Developer cannot ask the Architect a question; a gap is reported, not
  negotiated.
- Contract changes need coordination across owners (for example the optional `messages.invalid`
  field, Architect contract v0.3.2).
- The deterministic downstream agents only support what the template supports (one entity, no
  relations).
- No measurement compares this design with a single-model approach (see §9).

## 4. Diagram explanation (60–90 seconds to present)

> "On the left is the user, who only talks to our React website. The website calls one FastAPI
> backend, which checks who the visitor is and keeps each visitor's projects private.
>
> When the user types an idea, the backend asks the Business Analyst to turn it into a structured
> `requirements.json`. On the public demo this analyst runs in a safe mock mode; we also verified a real
> Claude mode in paid test runs. The user reviews those requirements. Nothing is built until they
> approve.
>
> Approval hands the work to the orchestrator, which runs four more agents in a fixed order: the
> Architect turns requirements into an architecture, the Developer fills a tested CRUD template to
> produce the app, and QA opens that app in a real Chromium browser and runs eight checks. If a check
> fails, the Developer can repair the app at most twice, and QA tests again after every real change.
> Finally the Project Manager writes the plan and the risks from the real results.
>
> Every file is stored, and the user gets a sandboxed preview and a ZIP. All of this runs in one Docker
> image on Railway."

## 5. Technology stack and engineering decisions

### 5.1 Stack

| Technology | Usage | Why we chose it | Benefits | Trade-offs |
|---|---|---|---|---|
| Python 3.11 | Backend, all five agents, tests | One language for the API, the agents and their contracts; strong testing ecosystem | Agents share Pydantic models and test fixtures | Local runs used 3.10; the Docker image uses 3.11 |
| FastAPI | `backend/main.py` | Typed request models, automatic 422 on bad input, simple background tasks | Input validation for `/approve` and `/answers` is declarative | Background tasks run in-process; no job queue |
| Pydantic v2 | Every agent's schema, API request models | Contracts that reject invalid data instead of passing it on | Hand-offs are machine-checked | Contracts are still `-proposal` versions |
| React 19 | `frontend/` (JavaScript/JSX) | Component UI for the idea, review, stage-tracking, Tests and preview screens | Bilingual RTL/LTR UI, polling, Tests view; built first against a mock API | No TypeScript, so no type checking |
| Vite 7 | Frontend build and dev server | Fast development server and a static production build that FastAPI can serve | One-origin deployment: the build is copied into the Docker image | Separate Node.js toolchain in the build stage |
| Claude API (`claude-opus-5-5`, SDK `anthropic==1.8.0`) | Business Analyst `llm` mode; experimental AI repair | Structured requirements from free Arabic/English text | Five recorded paid runs produced schema-valid requirements | Paid and non-deterministic; **off on the public demo** |
| CrewAI (optional backend) | BA `llm` backend `crewai` | The project began as a CrewAI design | Agent wiring is available | ~150-package install, about 16 minutes (`requirements-llm.txt`); replaced by the direct SDK in Docker and paid runs |
| Playwright | QA agent, `tests/e2e/` (Node.js 22) | Drives a generated app the way a user would, including reload | QA results are real browser outcomes, not mocks | Needs Node.js in the image; 8 fixed checks only |
| Chromium | Browser used by Playwright, in CI and in the Docker image | One known browser everywhere | Same results locally, in CI, in Docker and in production | Large image; other browsers are not tested |
| HTML, CSS, vanilla JavaScript, `localStorage` | Generated apps (`templates/crud/`) | Runs anywhere with no server | Previewable and downloadable as plain files | Data stays in one browser; one entity |
| Docker (multi-stage) and Compose | `Dockerfile`, `compose.yaml` | One reproducible image with frontend, backend, Node and Chromium | Non-root user (uid 10001), health check, `/data` volume, dropped capabilities | Large image because of Chromium |
| Railway | Live demo, `railway.json` | Dockerfile builds, volume, HTTPS domain, rollback by redeploy | Public demo with persistent projects | Trial resources; deployment history is outside the repository |
| GitHub Actions | `ci.yml` (every push/PR), `ba-live-test.yml` (manual, paid) | CI on every change; secrets for paid tests | Python suites, real Playwright, React tests and build in CI | Some suites are not in CI (§7.4) |
| Persistent storage (JSON files on a volume) | `backend/storage.py`, `/data` (Docker volume `bunyan-data`, Railway volume) | No database needed for a demo | Simple, inspectable records that survive restarts and redeploys | Single instance; no concurrent multi-server writes |

### 5.2 Key technical decisions

| Decision | Reason (with evidence) |
|---|---|
| Multi-agent architecture | One owner per agent and contract-checked hand-offs (§3). |
| FastAPI for the backend | Pydantic request models gave 422 errors for invalid approvals (`StrictBool`, `extra="forbid"`, feedback ≥ 3 characters) without custom parsing (`backend/schemas/contracts.py`, PR #5). |
| React for the interface | Jood's frontend (PRs #3, #9, #14) with a mock API first, so the UI was built before the backend existed (`frontend/src/api/mockServer.js`). |
| Structured contracts between agents | Integration problems became explicit errors: approval-body bugs, the AC-2 conflict (PR #8), and unmapped validation messages (§6.1). |
| Deterministic repair separate from AI repair | Real repairs with no cost or new secrets first (PR #17); the AI strategy came later, off by default, with validated edits and its own approval stage (PR #22, `docs/AI-RELEASE-PLAN.md` stage D). |
| Protected real LLM access and lifetime budget enforcement | Paid analysis must never be reachable by anonymous visitors. Guest mode refuses to start with a paid analyst; the protected analyst needs access codes; a $5 lifetime ledger reserves each request's worst case ($0.72) before sending (PRs #17, #23). |
| Deterministic application generation | The Developer fills a tested CRUD template from the approved contracts (`templates/crud/`). The same input always gives the same app, so QA results are reproducible and no model can introduce new bugs at this step. |
| Real browser-based QA | The checks must prove CRUD works in a browser, including persistence after reload; unit tests cannot show that. The QA report is rejected if its summary disagrees with its checks. |
| Controlled repair attempts | `MAX_REPAIRS = 2`; a repair counts only if a file changed (SHA-256), and QA re-tests only then (`pipeline._repair_loop`). This keeps runs bounded and the report honest. |
| Docker and Railway (cloud deployment) | One image containing everything QA needs (Node, Chromium), a volume for projects, and redeploy-based rollback (`f895495`, `DEPLOY.md`). |

### 5.3 Alternatives, changed approaches and trade-offs

Only approaches with evidence in the repository are listed.

| # | Original approach | Observed issue | Why it did not fit | Final solution | Lesson |
|---|---|---|---|---|---|
| 1 | CrewAI as the only LLM backend for the analyst | Large install (~150 packages, ~16 min, `requirements-llm.txt`) | Too heavy for the Docker image and CI | Direct Anthropic SDK backend (`69ac7aa`), used in Docker and every paid run; CrewAI kept as an option | Keep the paid path as small as possible |
| 2 | Login mode for the club demo: PBKDF2 accounts per tester (`f895495`) | A public demo cannot hand out accounts to every visitor | Friction for visitors | Signed anonymous guest sessions (`5c79adb`); login mode kept as a tested rollback (`test_the_login_mode_still_works_as_a_rollback`) | Keep a rollback path when changing access |
| 3 | Interim rules-based Project Manager by the lead (`d5da5a9`) so the pipeline ran end to end | Jood's PM (PR #12) arrived later; an independent test found 4 accuracy issues | Two PMs would duplicate work | Jood's PM merged unchanged (`90e7d87`), fixes in a separate commit (`92681fb`); interim PM removed | Integrate the owner's work as is, fix in visible follow-ups |
| 4 | Daily AI budget only (`llm_access.py`) | A daily cap does not limit the whole experiment | Total spend could grow day after day | Cumulative ledger `BUNYAN_TOTAL_LLM_BUDGET_USD`, never reset, fail closed (`563d695`) | Bound the lifetime cost, not only the rate |
| 5 | Repair "by the Developer" without a concrete strategy (Yara's `repair.py` coordinated QA but took the strategy from the caller) | No real repair happened in the pipeline | A repair loop must change code to be meaningful | `restore_from_contracts` (PR #17); a repair counts only if a file changed | Never claim a repair without a change and a re-test |
| 6 | Five separate PRs reviewed one by one | Cross-PR conflicts (e.g. `ci.yml` in PRs #5 and #10) | Each PR passed alone but they did not work together | One integration branch (`feature/ghala-full-integration`, November 11), then one delivery PR (#16) | Integrate early on one branch |

**No other alternatives were evaluated.** In particular, no other LLM, provider or agent framework was
benchmarked, and no single-model baseline was built.

## 6. Challenges

Each challenge follows the same order: **Problem → Root cause → Solution → Actual result → Lesson
learned**. Every claim points to code, a commit, a test or a recorded run.

### 6.1 Challenge 1: multi-agent integration

**Problem.** Each of the five agents was built by a different member and tested on its own samples.
When their outputs met, and especially when real Claude output entered the chain, several hand-offs
failed.

**Root causes (each with evidence).**

| Integration point | What went wrong | Evidence |
|---|---|---|
| Frontend → backend request | The frontend sent `idea`, the backend expected `prompt`, so `POST /projects` returned 422 | PR #5 (`fc3bfef`), PR #9 |
| Approval hand-off | `/approve` ignored its body, so "please change this" was recorded as an approval | PR #5 (`00a3a4a`) |
| BA → QA contract | Acceptance criterion AC-2 expected errors on fields that have defaults, which QA could never observe (reported by Sara) | PR #8 (`cc8c80d`) |
| Real LLM → Architect | Real Claude wording for validation messages could not be mapped: 7 unmapped in the first real run, 8 in the second | `docs/SUBMISSION.md` §7 |
| Real LLM → Architect | Architect v0.3.0 raised an unhandled `ValidationError` when several criteria quoted the same button text | `d46a166` (v0.3.1) |
| Parallel branches | Each PR passed alone but they clashed together (for example `ci.yml` in PRs #5 and #10) | integration branch, November 11 |

**Solution.**

1. One integration branch (`feature/ghala-full-integration`, November 11), then one delivery PR (#16).
2. Typed request models with `StrictBool`, `extra="forbid"` and feedback ≥ 3 characters
   (`backend/schemas/contracts.py`).
3. Mapping rules for real Arabic wording (`19d12a3`, `dd85398`) and a backwards-compatible contract
   addition (`messages.invalid`, Architect contract v0.3.2), so older documents stay valid.
4. Regression tests that replay the **real model outputs unchanged**
   (`backend/agents/architect/tests/fixtures/real_llm_*_ar.requirements.json`) and the API alignment
   tests (`tests/test_api_alignment.py`).

**Actual result.** Both real outputs now map every quoted validation message (0 warnings). The real
library requirements (paid run 44769184001) went through Architect → Developer → QA with **8/8** and on
to the Project Manager, preview and ZIP (recorded, `docs/SUBMISSION.md` §6). Architect tests: 60 passed
(CI run 44944833894 and re-run). Invalid approval bodies return 422 with the state unchanged (CI).

**Lesson learned.** Test every contract against real upstream output, not only hand-written samples,
and integrate early on one branch.

### 6.2 Challenge 2: reliable and secure AI operations

**Problem.** The platform runs untrusted generated code, claims test results, and can call a paid model,
all on a public demo used by anonymous visitors. Each of these can go wrong quietly.

**Root causes (each with evidence).**

| Area | Risk or failure observed | Evidence |
|---|---|---|
| Browser-based QA | QA was blocked inside Docker because the suite read `PORT`, the web server's port | fixed in `f895495` (`BUNYAN_QA_PORT`) |
| Repair loop | The first repair coordinator took its strategy from the caller and none was supplied, so no real repair happened in the pipeline | Yara's `repair.py`; `restore_from_contracts` added in PR #17 |
| Claude API cost | SDK defaults retry requests (`max_retries` = 2) and server-side fallbacks can bill a second model | `llm_access.check_configuration` |
| Budget | A daily cap does not bound the total spend of the experiment | `llm_access.py` before PR #23 |
| Session isolation | Tester logins do not fit a public demo; page loads without cookies used up the new-guest budget and Safari showed raw JSON (429) | `f895495`, `5c79adb`, `858ce45` |

**Solution, in layers.**

1. **Real browser QA:** 8 fixed Playwright checks in Chromium on `127.0.0.1` with secrets removed
   from the environment; the report is rejected if its summary disagrees with its checks.
2. **Controlled repair:** at most 2 repairs; a repair counts only if a file changed (SHA-256), and QA
   re-tests only then. The first failing report is kept as `test_report.initial.json`.
3. **One paid request per analysis:** retries 0, SDK retries 0, fallbacks off, output cap 32,000
   tokens; the server refuses to start with weaker settings.
4. **Paid tests only by hand:** a manual GitHub Actions workflow with a typed confirmation phrase.
5. **Protected access:** guest mode refuses to start with a paid analyst; invited testers need access
   codes with per-code, site-wide and concurrency limits.
6. **Lifetime budget:** a $5 ledger in integer micro-dollars that reserves the worst case ($0.72)
   before each request, survives restarts and fails closed.
7. **Session isolation:** signed HttpOnly guest cookies, an owner check on every route (404 for others),
   per-guest, per-address and site-wide quotas; the homepage always loads.

**Actual result.** QA in Docker: journeys 3/3 with QA 8/8 (recorded). Repair: recorded 7/8 → `app.js`
restored → 8/8 in the Docker image; `tests/test_repair_loop.py` 11 passed (re-run). Budget: 22 tests
passed; protected access: 18 passed; guest mode: 18 passed; homepage: 6 passed (re-run November 29).
The confirmation guard refused a mistyped paid run with no API call (run 42211109903). Recorded spend
for the whole project: about $1.29 for 5 paid requests (`docs/AI-RELEASE-PLAN.md`).

**Lesson learned.** Safety and honesty must be enforced by the server and the contracts (startup checks,
fail-closed budgets, validated reports), not left to configuration discipline or good intentions.

## 7. Testing

### 7.1 Methodology

| Level | What is tested | Where | Model |
|---|---|---|---|
| Unit and contract tests | Each agent's schema, rules and edge cases | `backend/agents/*/tests` | Simulated for the BA's LLM path; the other agents use no model |
| Agent hand-off tests | BA → Architect with real model outputs saved as fixtures | `architect/tests/fixtures/real_llm_*` | Real outputs, replayed |
| API and integration tests | Routes, status transitions, approval/answers validation, pipeline | `tests/test_api*.py`, `test_pipeline.py`, `test_api_pipeline.py` | None / simulated |
| Browser automation | 8 QA checks in real Chromium through the API | `tests/test_qa_pipeline.py`, `tests/e2e` | None |
| Repair tests | Restore, re-test, stop conditions; AI repair with a stand-in model | `tests/test_repair_loop.py`, `test_llm_repair.py` | Simulated |
| Security tests | Guest cookies, isolation, quotas, Origin check, homepage under limits | `test_guest_mode.py`, `test_club_security.py`, `test_guest_homepage.py`, `test_cors.py` | None |
| Budget tests | Ledger arithmetic, restart, concurrency, fail closed | `tests/test_llm_budget.py` | Simulated |
| Docker tests | Browser journeys in the built image | `tests/e2e/live/journey.mjs` | Recorded |
| Production smoke tests | Homepage, health, isolation, cookies, journeys on the live site | Recorded in `docs/SUBMISSION.md` §9; read-only re-check on Nov 29 | None |
| Real LLM tests | One paid request per run, typed confirmation | `.github/workflows/ba-live-test.yml` | **Real, paid** |

### 7.2 Results on `main` @ `03ea778`

| Suite | CI run 44944833894 | Re-run Nov 29 (no Node.js) |
|---|---|---|
| Business Analyst | 298 passed, 1 skipped (CrewAI not installed) | 298 passed, 1 skipped |
| Architect | 60 passed | 60 passed |
| API, BA LLM mode, security, guest mode | 76 passed | (part of 351 below) |
| Pipeline, storage, API pipeline | 60 passed | (part of 351 below) |
| Project Manager + PM pipeline | 74 passed | 56 PM agent tests passed |
| Artifacts and CORS | 76 passed | (part of 351 below) |
| Developer smoke test (generator, Node syntax, rejection cases, repair cap) | PASS | needs Node.js |
| QA agent + QA pipeline with **real Playwright** | 56 passed | 40 passed, 5 skipped (browser) |
| React unit tests / production build | 27/27 passed / built | needs Node.js |
| All backend `tests/` (excluding the Node smoke test) | — | **351 passed, 11 skipped, 2 failed** |

The 2 local failures are Windows-only and pass on Linux CI: one needs the privilege to create
symlinks (`test_symlink_inside_project_folder_is_not_followed`), the other relies on an atomic file
replace that Windows refuses while the file is open (`test_reads_during_writes_always_get_valid_json`).

### 7.3 Experiments

**Model:** *Real Claude* = a paid request to `claude-opus-5-5`; *Real output, replayed* = a saved real
Claude answer fed back without a network call; *Mock* = the deterministic mock analyst; *Simulated* =
a stand-in model client; *Deterministic* = no model involved.
**Environment:** *CI* = GitHub Actions on `main` (run 44944833894 @ `03ea778` unless stated);
*Local* = re-run on November 29, 2026 (Windows, no Node.js); *Docker* = the built image (recorded,
November 21); *Production* = the Railway site.

| # | Experiment and objective | Expected result | Actual result | Status | Model · environment | Evidence and lesson |
|---|---|---|---|---|---|---|
| A | **Arabic CRUD generation.** An Arabic idea becomes a working RTL CRUD app. | `completed`, QA 8/8, RTL app, ZIP with every file | Arabic inventory: `completed`, QA 8/8, ZIP complete. Real Claude: inventory with one change request completed, QA passed (run 44725920842); personal library → Architect → Developer → QA **8/8** (run 44769184001) | **Passed** | Mock · CI; Real Claude · GitHub Actions (paid), then the pipeline on that output (recorded) | `test_real_qa_through_the_api[arabic-inventory]`; `docs/SUBMISSION.md` §6. Lesson: Arabic validation wording needed its own mapping (§6.1) |
| B | **English CRUD generation.** An English idea becomes a working LTR CRUD app. | `completed`, QA 8/8, ZIP equal to the stored files | Task manager and appointment booking: `completed`, 8 passed / 0 failed / 8 total, ZIP equal to stored files | **Passed** | Mock · CI | `[english-task-manager]`, `[appointment-booking]` in CI run 44944833894. Lesson: the same pipeline serves both languages |
| C | **QA failure detection and deterministic repair.** A real defect is caught, repaired and re-tested. | QA fails on the defect → repair changes files → re-test passes; nothing claimed without a change | Persistence removed on purpose → the real suite catches exactly that defect (CI). Real-LLM library app: **7/8 → `app.js` restored → 8/8** (Docker). Loop logic: 11 tests pass, including "a repair that changes nothing is not claimed and not re-tested" | **Passed** (browser repair recorded; logic re-run) | Deterministic · CI, Docker (recorded), Local | `test_real_qa_finds_a_real_defect_in_a_broken_app`; `tests/test_repair_loop.py`; `docs/SUBMISSION.md` §9. Lesson: count a repair only if files changed |
| D | **Guest project isolation.** One guest cannot reach another's projects, previews or ZIPs. | 404 for every other owner; forged cookies rejected | 18 guest-mode tests pass (`test_guests_cannot_reach_each_others_projects`, `test_a_forged_cookie_cannot_take_over_a_project`); 16 login-mode security tests pass. Live: unknown project → 404; cookie `HttpOnly; Secure; SameSite=Lax` | **Passed** | Deterministic · CI, Local, Production (read-only check, Nov 29) | `tests/test_guest_mode.py`, `tests/test_club_security.py`. Lesson: isolation is enforced per route by the owner check |
| E | **Cumulative $5 AI budget.** Spending persists, is shared by all paid features, and stops at the limit. | Refused once $5 would be exceeded, also after a restart; concurrent requests cannot overspend | 22 tests pass: `test_spending_exactly_five_dollars_then_refused`, `test_spending_survives_restart_and_redeploy`, `test_analysis_and_ai_repair_draw_on_the_same_budget`, `test_concurrent_reservations_cannot_overspend`, `test_fail_closed` | **Passed in code** (not active in production) | Simulated · Local | `tests/test_llm_budget.py`. Not in `ci.yml` (§7.4). Lesson: bound lifetime cost, not only the daily rate |
| F | **Protected real Business Analyst.** Only access-code holders reach the paid analyst, within limits. | Guests get the mock and no paid request; a code unlocks one session; caps enforced | 18 tests pass: `test_without_a_code_guests_get_the_mock_and_no_paid_request`, `test_per_code_daily_cap`, `test_daily_budget_is_never_exceeded`, `test_the_real_requirements_go_through_the_pipeline` | **Passed in code** (no paid call; off on the live site) | Simulated + Real output, replayed · Local | `tests/test_llm_access.py`; `test_guest_mode_refuses_the_real_analyst` (CI). Lesson: the server refuses unsafe configurations at startup |
| G | **Railway deployment and data persistence.** Old projects, cookies and previews survive a deployment. | Existing data and sessions intact after an upgrade | Recorded for deployment `d0d16d96` (`main` @ `12a0dbf`): old projects and cookies checked live. Code level: `test_spending_survives_restart_and_redeploy`, `test_daily_counters_are_stored` | **Passed (recorded)**; Railway history not inspectable from the repository | Deterministic · Production (recorded), Local | `docs/SUBMISSION.md` §5; `docs/ghala-contribution-audit.md` §3.N. Lesson: keep state on the `/data` volume, never in the image |
| H | **Unsuccessful: first real Claude output through the Architect.** Real requirements map cleanly to an architecture. | 0 unmapped validation messages; a valid `architecture.json` | **Failed at first:** 7 unmapped messages in the first real run, 8 in the second; v0.3.0 crashed with `ValidationError` on repeated button text. **After the fix:** 0 unmapped on both outputs; QA 8/8 on the library app | **Failed → fixed** | Real output, replayed · Local, CI | `19d12a3`, `dd85398`, `d46a166`; `real_llm_*_ar.requirements.json` fixtures; 60 Architect tests. Lesson: hand-written samples hide real model wording |

**Short version (used on the slides):**

| Experiment | Expected | Actual | Status |
|---|---|---|---|
| A · Arabic CRUD | QA 8/8, RTL app | 8/8 (mock, CI); real Claude library 8/8 | Passed |
| B · English CRUD | QA 8/8, full ZIP | Tasks and bookings 8/8 (mock, CI) | Passed |
| C · QA failure + repair | Defect caught, fixed, re-tested | Caught in CI; 7/8 → 8/8 in Docker | Passed |
| D · Guest isolation | 404 for other guests | 18 + 16 tests; 404 live | Passed |
| E · $5 budget | Refused at $5, survives restart | 22 tests (simulated model) | Passed in code |
| F · Protected analyst | Only codes unlock Claude | 18 tests, no paid call | Passed in code |
| G · Railway persistence | Data kept after deploy | Recorded on deployment `d0d16d96` | Recorded |
| H · Real output → Architect | 0 unmapped messages | 7 and 8 unmapped, then 0 after the fix | Failed → fixed |

### 7.4 Unsuccessful experiments and failures

| Failure | Diagnosis | Correction | Verified result |
|---|---|---|---|
| CI was green but tested nothing (October 30) | The first `ci.yml` only installed packages (`eb195be`) | Test steps added suite by suite: API tests (`1454093`, `00a3a4a`, Alanoud), the Developer smoke test (`403ee15`, Yara), pipeline, real-Playwright QA and React (`2e61684`, `c097bf8`, `a3767a8`, Ghala) | CI run 44944833894 executes every suite listed in §7.2 |
| PR #5's CI failed (run 41343827136) | The branch predated the BA merge: `backend/agents/business_analyst/requirements.txt` did not exist on it | Branch updated from `main` | Later PR #5 runs passed with 23 API tests |
| Frontend → backend `POST /projects` returned 422; "request changes" was recorded as an approval | Field-name mismatch (`idea`/`prompt`) and an approval endpoint that ignored its body | PR #5: typed `ApprovalRequest` with `StrictBool`, `extra="forbid"`, feedback ≥ 3; PR #9 adopted `prompt` | `tests/test_api_alignment.py`: invalid bodies → 422, state unchanged |
| Real-LLM requirements broke the Architect (unmapped messages; v0.3.0 crash) | Real wording differs from the hand-written samples | Mapping rules (`19d12a3`, `dd85398`); v0.3.1 fix (`d46a166`) | 0 unmapped messages on both real outputs; 60 Architect tests |
| Safari showed raw JSON with garbled Arabic on the live site | Railway logs: `GET /` returned 429 because page loads without cookies used up the new-guest budget; the error was JSON without a charset | The site always loads; only the API needs a new guest; Arabic themed error page; UTF-8 JSON (`858ce45`, `7619e18`) | `tests/test_guest_homepage.py` 6 passed (re-run) |
| QA blocked inside Docker | The suite read `PORT`, the web server's port | Dedicated `BUNYAN_QA_PORT` (`f895495`) | Docker journeys 3/3 (recorded) |
| Paid workflow started with a mistyped confirmation | Typed confirmation did not match | Designed behaviour: the guard refused, no API call (run 42211109903) | The next run passed (run 42211456095) |

**Coverage gap found while writing this document:** `ci.yml` does not run
`tests/test_repair_loop.py`, `test_llm_repair.py`, `test_llm_budget.py`, `test_llm_access.py`,
`test_guest_homepage.py` or `test_integer_message_browser.py`. They pass when run manually (re-run on
November 29, with their browser cases skipped for lack of Node.js), but CI does not guard them.

### 7.5 Results summary

- **Demonstrated:** idea → requirements → approval → architecture → app → real browser QA → plan and
  risks → preview and ZIP, in English and Arabic, on every CI run and on the live demo (mock analyst).
- **Real model:** five paid requests in recorded runs, all schema-valid; one real output completed the
  whole pipeline with QA 8/8.
- **Test evidence:** 700 Python tests passed in the CI run on `main` (sum of the suites in §7.2,
  including 56 QA tests with real Chromium), the Developer smoke test, React 27/27 and a production
  build.
- **Deployment:** live on Railway in guest mode with all paid features off.
- **Limits:** one entity per app; the mock analyst on the public site; 8 fixed checks rather than one
  test per acceptance criterion; the AI repair never paid-tested; no user study.
- **Future work:** see [PRD §5.6](BUNYAN-PRD.md#56-future-enhancements).

## 8. Team contributions

Names and roles follow `docs/team-roles.md`, the PR authors and the commit authors. Only Ghala's full
name appears in the repository's records, so the other members are listed by the names the records
use. Claude Code, an AI coding tool, was used by the lead and appears as a co-author on 42 commits; it
is a tool, not a team member.

| Team member | Role | Actual contributions | Evidence |
|---|---|---|---|
| **Ghala Alshreef** (`lolo67fa`) | Founder and project lead; Business Analyst owner; system integration and delivery | Project definition, scope, team roles and GitHub rules. The Business Analyst agent (mock and real Claude modes, requirements contract, scope guard, clarification and revision, cost-controlled live tests). The orchestrator and repair loop. Integration of every member's component. Backend API extensions (approval flow, artifacts, preview, ZIP) and the frontend–backend connection. Docker, Railway, CI. Security and guest mode, protected analyst, lifetime AI budget. Production fixes, release and documentation | PRs #1, #2, #6, #8, #15–#19, #22–#24; 49 non-merge commits on `main` (42 AI-assisted under her direction); `git blame`: all of `backend/orchestrator` and `backend/agents/business_analyst`; [contribution audit](ghala-contribution-audit.md) |
| **Naifah** (`alnaifa-a`) | Software Architect agent | The Architect agent and the `architecture.json` contract (v0.3.0): screens, fields, input controls, validation rules, per-field messages, verbatim acceptance-criteria texts, display formats. Open: Bunyan identity for generated apps; frontend fixes from her identity review | PR #4; open PRs #20, #21; `git blame` of `backend/agents/architect` (largest share). Commit `d46a166` (v0.3.1) was made through Claude Code and its initiator is not recorded; it is kept with PR #4 |
| **Yara** (`yaraaldos`) | Developer agent | The Developer agent (deterministic generator, safe config injection, input checks), the reusable CRUD template (HTML/CSS/JS, `localStorage`, validation, `data-testid` hooks) and its CI smoke test | PR #10 (`dc9c859`, `403ee15`, `16c8d24`); `git blame` of `templates/crud` (129 of 152 lines) |
| **Sara** (`SarahAlBukhaytan`) | QA Tester agent | The fixed 8-check Playwright suite, the QA agent (`run_qa`, report validation, quality log), the `test_report.json` contract and QA v0.2 (verbatim messages, display formats); reported the AC-2 conflict | PR #7 (`6917b40`, `f67ae46`, `8794ca6`, `5a06233`); `git blame` of `tests/e2e` and `backend/agents/qa_tester` |
| **Jood** (`jood-sys`) | Project Manager agent and frontend | The React frontend with a mock API, alignment with the backend API, the visual identity and the Riyadh theme (landing page and platform), and the Project Manager agent (`project_plan.md`, `risks.md`) | PRs #3, #9, #12, #14 (and #11, #13, closed as integrated); `git blame`: most of `frontend/src` and `backend/agents/project_manager` |
| **Alanoud** (`alanoudalsaab07`) | Backend API | The FastAPI application, Pydantic API contracts, JSON project storage, the Business Analyst endpoint, approval and answers validation, and the first CI pipeline | PR #5 (14 commits, e.g. `19eb78c`, `fc3bfef`, `00a3a4a`); `git blame` of `backend/schemas` |

**Changes of responsibility.** The orchestrator and most backend integration were first assigned to
Alanoud (`docs/team-roles.md`) and were delivered by Ghala on top of Alanoud's FastAPI base. The
frontend, first listed under Naifah, was delivered by Jood.

**How line counts were measured.** `git blame` of `main`, code files only (JSON samples, fixtures and
images excluded). Line counts measure who last wrote the final code, not effort, design or review.

## 9. Links and evidence gaps

- GitHub: https://github.com/lolo67fa/bunyan-ai
- Live demo: https://bunyan-production-dfa4e72b.up.railway.app
- Baseline: `main` @ `03ea778`; deployed code recorded as `main` @ `12a0dbf` (deployment `d0d16d96`).
  The later commits change documentation and `.dockerignore` only.

**Not proven by the available evidence:** a user study; any comparison between models, providers or a
single-model baseline; an end-to-end timing study; a paid run of the AI repair; Railway's deployment
history, which is outside the repository.
