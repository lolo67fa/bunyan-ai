# BUNYAN AI: Final Project Report

<!-- The title page, contents, page numbers and figure styling are added by docs/final/src/build_report.py. -->

## 1. Project Overview and PRD

### 1.1 Identity and executive summary

| | |
|---|---|
| **Name** | BUNYAN AI (Bunyan: "structure" or "building") |
| **What it is** | A multi-agent AI platform that turns an idea, written in Arabic or English, into a working, tested CRUD web application |
| **Languages** | The platform's own interface is **Arabic-only** today (English is marked "coming soon" in its settings). Ideas, generated requirements and generated applications support **Arabic (RTL) and English (LTR)** |
| **Team** | Six members, Tuwaiq Club, King Saud University; lead: Ghala Alshreef |
| **Repository** | [github.com/lolo67fa/bunyan-ai](https://github.com/lolo67fa/bunyan-ai) |
| **Live platform** | [bunyan-production-dfa4e72b.up.railway.app](https://bunyan-production-dfa4e72b.up.railway.app) |
| **Status (verified 2026-12-09)** | `main` @ `8f9f8d5`, unchanged since 2026-12-03; its CI run [47084343615](https://github.com/lolo67fa/bunyan-ai/actions/runs/47084343615) is green. Live: release `34197ce`, Railway deployment `09be9b53` (the active deployment, `/health` returns `ok`). Pull request [#30](https://github.com/lolo67fa/bunyan-ai/pull/30) is open and not deployed; CI on its latest commit `2fed463` is green ([47410118416](https://github.com/lolo67fa/bunyan-ai/actions/runs/47410118416)) (§1.12). |

BUNYAN runs five specialised agents, coordinated by one orchestrator and connected by validated JSON
contracts. Only one of them can use a language model:

- the **Business Analyst** writes the requirements. It has two modes: a language-model mode (Claude,
  protected, off on the public site) and a free deterministic mock, which is what visitors use;
- the **Architect** designs the screens and rules (deterministic);
- the **Developer** generates the application from a tested template (deterministic);
- the **QA Tester** checks it in a real Chromium browser (deterministic);
- the **Project Manager** writes the plan and the risks from the real results (deterministic).

"Agent" here means a component with one responsibility and a validated input and output contract. It
does not mean that every agent is powered by a language model.

The user approves the requirements before anything is built. They receive a sandboxed preview, the
test report and a ZIP of all files. The platform runs as one Docker image on Railway, open to
anonymous guests.

**Labels used in this report:**

- **Live:** active on the public site.
- **Implemented, off:** in the code and tested, but switched off in production.
- **Experimental:** tested only with a simulated model.
- **Pending PR:** implemented and verified in CI, but not merged into `main` and not deployed. The
  live site does not have it.
- **Deployed:** merged into `main` and running on the live site.

### 1.2 Problem statement

Turning even a simple record-keeping idea into a working application takes five different skills:

1. requirements analysis;
2. interface design;
3. coding;
4. browser testing;
5. planning.

Students, beginners and very small teams rarely have all five. Documentation and testing are usually
the first things skipped, and requirements found late are expensive to fix.

### 1.3 Proposed solution: from an idea to an application

BUNYAN automates those five steps for one well-defined class of software: **single-entity CRUD web
applications**, meaning records that can be created, listed, searched, edited and deleted. The steps
from idea to application:

1. The user describes the idea in natural language, in Arabic or English.
2. The **Business Analyst** writes a `requirements.json`:
   - the entity, its typed fields and validation rules;
   - user stories;
   - Given/When/Then acceptance criteria.

   It asks blocking clarification questions when the idea is unclear, and flags out-of-scope
   requests.
3. The user **reviews and approves** the requirements, or asks for changes. Nothing is designed or
   built before approval: the orchestrator refuses to run without it.
4. The **Architect** turns the requirements into an `architecture.json`: screens, form controls,
   messages and display formats.
5. The **Developer** fills a tested CRUD template to produce `index.html`, `style.css` and `app.js`.
   The data is stored in the browser's `localStorage`.
6. The **QA Tester** runs 8 fixed checks in Chromium. A **preview rendering check** then confirms
   that the app works in the sandboxed preview the user actually sees.
7. If a check fails, the **repair loop** restores the generated files from the approved contracts,
   at most twice, re-testing only after a real change.
8. The **Project Manager** writes `project_plan.md` and `risks.md` from the real QA result.
9. The user opens the preview, the Tests view and the files, and downloads a ZIP.

### 1.4 Objectives

| Objective | Status |
|---|---|
| Generate a working CRUD app from an Arabic or English idea | Met (live and in CI, §4.6) |
| Keep the user in control: nothing is built before approval | Met (enforced in the orchestrator) |
| Prove quality with real browser tests, not claims | Met (8 Playwright checks plus the preview check) |
| Be honest about failures: no invented passes or repairs | Met (validated QA reports; a repair counts only if files changed) |
| Run publicly without paid AI risk | Met (mock analyst; paid paths off and fail-closed) |
| Deploy reproducibly, with a tested rollback | Met (Docker, deploy script, runbook, §4.2) |

### 1.5 Target users

| Users | Need | Validation |
|---|---|---|
| Students and beginner developers | Learn how an idea becomes requirements, design, code and tests | Intended; no formal user study |
| Entrepreneurs validating a simple idea | A clickable prototype of a record-keeping tool in minutes | Intended; not formally validated |
| Non-technical users | Describe a tool in Arabic or English without coding | Open to guests; one real visitor's Safari report was fixed |
| Teams prototyping basic web apps | A tested starting point plus requirements and evidence | Intended; not formally validated |

### 1.6 Scope and limitations

**In scope:**

- one entity per app;
- HTML, CSS and vanilla JavaScript;
- data in `localStorage`;
- create, list, search, edit and delete;
- field validation;
- Arabic (RTL) or English (LTR).

**Out of scope:**

- multi-entity or related records;
- server databases or APIs;
- logins or payments inside the generated app;
- native mobile apps;
- ERP or CRM systems;
- real-time features;
- deploying the generated app.

The analyst flags these requests, and the Architect refuses multi-entity designs.

### 1.7 Key features and their real state

| Feature | State | Evidence |
|---|---|---|
| Idea submission in Arabic or English | Live | `POST /projects`; Figure 1.2 |
| Requirements analysis, clarification, approval, change requests | Live (mock analyst) | Figures 1.3, 1.4 |
| Real Claude analysis (`claude-opus-5-5`) | **Implemented, off** | 5 paid requests in 4 recorded runs, about $1.29 in total |
| Protected analyst for invited testers (access codes, quotas) | **Implemented, off** | `tests/test_llm_access.py` |
| Architecture planning, app generation | Live | Figures 1.7, 1.8 |
| QA: 8 checks in Chromium | Live | Figure 1.9; CI |
| Preview rendering check (`verified` / `failed` / `unavailable`) | Live since 2026-12-02 | PR #27; live project `d4fc313c` (Figure 1.9) |
| Deterministic repair loop (at most 2) | Live | `tests/test_repair_loop.py` |
| AI repair strategy | **Experimental, off** | `tests/test_llm_repair.py` (simulated model) |
| Project plan and risks | Live | Figure 1.10 |
| Sandboxed preview, ZIP download | Live | Figures 1.11, 1.12, 1.13 |
| Guest sessions, project isolation, CSRF protection | Live | §4.6, E09 |
| $5 lifetime AI budget (fail-closed) | **Implemented, off** | `tests/test_llm_budget.py` |
| Clarification screen never stuck; Arabic error messages; exact server versions | **Pending PR** (#30) | §4.2, §4.3 |

### 1.8 Functional requirements

| ID | Requirement | Priority | State |
|---|---|---|---|
| FR-01 | Submit an idea in Arabic or English (3–4,000 characters, with letters). | Must | Live |
| FR-02 | The analyst produces `requirements.json`: entities, typed fields, validation, CRUD, stories, acceptance criteria. | Must | Live (mock); real model verified offline |
| FR-03 | Blocking clarification questions when information is missing; the answers are saved and re-analysed. | Must | Live |
| FR-04 | Out-of-scope requests are flagged; an idea with no CRUD content is rejected with reasons. | Must | Live |
| FR-05 | Approve the requirements, or request changes with written feedback (at least 3 characters). | Must | Live |
| FR-06 | No design or code before approval. | Must | Live (orchestrator) |
| FR-07 | The Architect produces `architecture.json`. | Must | Live |
| FR-08 | The Developer generates `index.html`, `style.css`, `app.js` with full CRUD, validation and persistence. | Must | Live |
| FR-09 | QA runs 8 fixed checks in a real browser and stores `test_report.json`. | Must | Live |
| FR-10 | On QA failure: at most 2 repairs, re-test only after a real change. | Should | Live (deterministic) |
| FR-11 | The Project Manager writes the plan and the risks from the real results. | Should | Live |
| FR-12 | A sandboxed preview and a ZIP of all artifacts. | Must | Live |
| FR-13 | The UI shows each project's status and the current agent while the pipeline runs. | Must | Live |
| FR-14 | Guests use the site without an account; each sees only their own projects. | Must | Live |
| FR-15 | Invited testers unlock the real analyst with an access code, within budgets. | Could | Implemented, off |
| FR-16 | The preview is verified in a browser as the user receives it; "ready" only when verified. | Must | Live |

### 1.9 Non-functional requirements

| ID | Requirement | How it is met |
|---|---|---|
| NFR-01 | Contract integrity | Pydantic schema for every hand-off; invalid output is rejected, never passed on |
| NFR-02 | Honest reporting | The QA report must agree with its checks; the preview check is reported separately; repairs need changed files |
| NFR-03 | Isolation of generated code | Preview under CSP `sandbox` with SHA-256 hashes; no network; QA on `127.0.0.1` with secrets removed |
| NFR-04 | Visitor isolation | Owner check on every route (404 for others) |
| NFR-05 | Abuse limits | Per-guest, per-address and site-wide quotas (`backend/security.py`) |
| NFR-06 | Cost safety | No paid request without explicit configuration; worst case reserved; fail-closed |
| NFR-07 | Bilingual output | Ideas, requirements and generated apps in Arabic (RTL) or English (LTR). The platform interface itself is Arabic-only (English "coming soon"); light and dark themes, desktop and phone |
| NFR-08 | Reproducible deployment | **Deployed:** one image, health check `/health` (60 s), `/data` volume, deploy script from an exact commit. **Pending PR #30:** exact server versions (`backend/requirements-server.txt`); `main` still allows any `fastapi<1` |
| NFR-09 | Automated verification | CI on every push and pull request, including a Docker image job |
| NFR-10 | No secrets in code | Variables only on Railway or in GitHub secrets; checked by the deploy script |

### 1.10 User stories and acceptance criteria

| ID | User story | Acceptance criterion (verified by) |
|---|---|---|
| US-1 | As a guest, I describe an Arabic idea and get a working app. | Arabic idea → `completed`, QA 8/8, preview `verified` (CI `[arabic-inventory]`; live Arabic project `d55e440f`, [log](https://github.com/lolo67fa/bunyan-ai/blob/09ec6cc4ea0adfb502d4be273b2f543ec6ab9430/docs/final/img/screens/capture-log.json)) |
| US-2 | As a guest with a vague idea, I answer questions before requirements are written. | Answers saved and re-analysed; review reached (live `d4fc313c`, Figures 1.3–1.4; PR #30 browser test) |
| US-3 | As a guest, I can ask for changes before anything is built. | Feedback under 3 characters → 422; status unchanged (`tests/test_api_alignment.py`) |
| US-4 | As a guest, I can see whether my app really works. | The Tests view shows 8 checks and the preview status (Figure 1.9) |
| US-5 | As a guest, my projects are private. | Another guest gets 404 for the project, preview and ZIP (live smoke test, CI) |
| US-6 | As a guest, I can take the app with me. | The ZIP opens from disk and keeps records after reload (Figure 1.13) |
| US-7 | As the lead, paid AI can never be triggered by visitors. | Guest mode refuses a paid analyst at startup; the deploy script refuses paid settings |

### 1.11 Expected user journey (real screenshots from the live site)

Every figure below was captured from the live site on 2026-12-08 (QA run at 21:50 UTC) in Chromium,
in one real guest session with the free mock analyst (no paid AI). The idea, written in English, was
*"I want a simple app to organise my work and keep track of what I still need to finish"*. It does
not name a record type, so the Business Analyst asked; the user answered **Tasks** and *"Title, due
date, priority, status"*. The result is a **Task Manager** (project `d4fc313c`), which completed with
QA 8/8 and preview `verified`. Every value comes from the
[capture log](https://github.com/lolo67fa/bunyan-ai/blob/f891a87aaf8d09d6c9ec7414993c41be15b8ec14/docs/final/img/screens/capture-log.json).

**Languages in these screenshots.** The platform's own interface is Arabic-only today (English is
marked "coming soon" in its settings), so its menus are Arabic. The idea, the questions, the
requirements, the plan and the generated app are English, because the idea was written in English;
an Arabic idea produces Arabic output (E01).

![Figure 1.1: Homepage (Riyadh theme)](img/screens/01-home.jpg)

![Figure 1.2: A new idea in English: an app to organise work and track what is left](img/screens/02-new-idea.jpg)

![Figure 1.3: The Business Analyst asks which records to manage, and which fields](img/screens/03-clarification.jpg)

![Figure 1.4: Task Manager requirements, ready for the user's review and approval](img/screens/04-requirements-review.jpg)

![Figure 1.5: The pipeline runs: Architect, Developer, QA, Project Manager](img/screens/05-progress.jpg)

![Figure 1.6: Delivery: the app is ready, with the QA summary and downloads](img/screens/06-delivery.jpg)

![Figure 1.7: Architecture tab (architecture.json as screens and fields)](img/screens/07-architecture-tab.jpg)

![Figure 1.8: Files tab: the generated index.html, style.css and app.js](img/screens/08-files-tab.jpg)

![Figure 1.9: Tests tab: 8 of 8 checks in Chromium, plus the preview check](img/screens/09-tests-tab.jpg)

![Figure 1.10: Plan tab: project_plan.md and risks.md written from the real results](img/screens/10-plan-tab.jpg)

![Figure 1.11: Preview tab: the generated app in its sandboxed frame](img/screens/11-preview-tab.jpg)

![Figure 1.12: The generated Task Manager in use: two tasks created through its own form](img/screens/12-generated-app-crud.jpg)

![Figure 1.13: The downloaded ZIP opened from disk; the record survives a reload (localStorage)](img/screens/13-zip-standalone.jpg)

The free mock analyst recognises the record types it suggests (tasks, products / inventory,
appointments). A free answer the mock cannot map brings the same questions back; §4.3 explains this.

### 1.12 Current implementation and known limitations

- **The public demo uses the mock analyst.** It analyses only predefined example domains. Real Claude
  analysis is implemented and was verified with 5 paid requests in 4 recorded runs, but it is off
  for visitors.
- **Generated apps are limited:**
  - one entity per app, with no relations;
  - data in `localStorage`, not shared across devices;
  - 8 fixed QA checks, not one test per acceptance criterion.
- **The AI repair strategy has never run with a paid request** (experimental, off).
- **Pending PR #30** (open; CI green on its latest commit `2fed463`, run [47410118416](https://github.com/lolo67fa/bunyan-ai/actions/runs/47410118416); waiting for approval):
  - the clarification button that stayed on "Sending…" (§4.3);
  - exact server versions, after a FastAPI release broke every request in CI (§4.2). Until PR #30 is
    merged, `main` allows any `fastapi<1`; the live image, built on 2026-12-03 before that release,
    is healthy.

  The live site does not have these changes yet.
- **Not measured:** user studies, model comparisons and end-to-end timing studies. This report does
  not claim them.

## 2. System Architecture and AI Workflow

### 2.1 Diagram A: system architecture

![Figure 2.1: System architecture (source: docs/final/src/diagrams.py)](img/architecture.svg)

**In plain words.**

- **The website and the server.** The user only talks to the React website, which calls one FastAPI
  server on the same address. Each visitor gets a signed, private guest identity, and nobody can
  open anyone else's projects.
- **Analysis and approval.** The Business Analyst writes the requirements. On the public site it
  runs in a free mock mode. Claude, the dashed gold box, is reachable only in a protected mode that
  is switched off. The user approves.
- **Building and testing.** The orchestrator runs the Architect, the Developer, the QA Tester and the
  Project Manager in order. QA opens the app in a real Chromium browser. It also renders the preview
  exactly as the user's browser receives it.
- **Delivery and hosting.** Every file is saved on a persistent volume, and the user gets a
  sandboxed preview and a ZIP. All of this runs in one Docker image on Railway. Railway only switches
  traffic to a new version after `/health` answers.

| Component | Code | Responsibility |
|---|---|---|
| Frontend | `frontend/` (React 19, Vite, JSX) | Idea, clarification, review, stages, Tests view, preview, downloads; Arabic interface that shows Arabic or English content |
| Backend / API | `backend/main.py` (FastAPI) | REST API, guest sessions, owner checks, quotas, Origin check, artifacts, preview, ZIP |
| Orchestrator | `backend/orchestrator/pipeline.py`, `qa_stage.py`, `preview_check.py` | Runs agents 2–5, the repair loop and the preview check; records every status |
| Agents | `backend/agents/{business_analyst,architect,developer,qa_tester,project_manager}` | One responsibility each; JSON contracts between them |
| LLM integration | Anthropic SDK `anthropic==1.8.0`, model `claude-opus-5-5` | Business Analyst `llm` mode and AI repair only; protected and off |
| QA environment | Playwright + Chromium (`tests/e2e`) | 8 fixed checks; preview rendering in a sandboxed frame |
| Storage | `backend/storage.py`, volume `/data` | One JSON record per project plus its files |
| Deployment | `Dockerfile`, Railway, `scripts/railway_deploy.py` | One image (frontend, backend, Node, Chromium), health check, rollback |
| CI | GitHub Actions (`ci.yml`) | All suites on every push and pull request; Docker image job |

### 2.2 Diagram B: AI workflow, from idea to application

![Figure 2.2: AI workflow with states and failure paths (source: docs/final/src/diagrams.py)](img/ai-workflow.svg)

**In plain words.**

1. **The idea and the analysis.** The idea goes to the Business Analyst.
   - If something essential is missing, it asks questions. The answers are saved and analysed again.
   - If the idea asks only for unsupported things, it is rejected, with the reasons.
2. **The review.** The user reviews the requirements and approves them, or asks for changes, which
   sends them back to the analyst.
3. **Building.** After approval, the orchestrator runs the Architect and then the Developer.
4. **Testing and repair.** QA checks the app in Chromium. If a check fails and fewer than two
   repairs were made, the Developer restores the generated files from the approved contracts.
   - QA re-tests only if a file really changed.
   - If nothing changed, the loop stops and no repair is claimed.
5. **The preview check.** It then confirms the app renders and works in the real preview.
6. **Documentation and delivery.** The Project Manager documents the real result, including any
   failure. If QA could not run, or a stage fails, the project ends as `failed` with an error code,
   and the files made so far are kept.

| State (`project.status`) | Meaning | Next |
|---|---|---|
| `analyzing` | The Business Analyst is running | `awaiting_clarification`, `awaiting_approval` or `rejected` |
| `awaiting_clarification` | Blocking questions wait for answers | `analyzing` after answers |
| `awaiting_approval` | Requirements wait for the user | `designing` (approve) or `analyzing` (changes) |
| `designing` → `developing` → `testing` | Architect, Developer, QA | `repairing` if QA failed, else `documenting` |
| `repairing` | Restore from contracts, at most 2 | `testing` (only if files changed) |
| `documenting` | Project Manager | `completed` |
| `completed` / `failed` / `rejected` | End states | `qa.status` and `qa.preview.status` show quality |

### 2.3 Where a language model is used, and where it is not

| Place | Model | On the live site |
|---|---|---|
| Business Analyst, `mock` mode | None (deterministic examples) | **Yes**: this is what visitors use |
| Business Analyst, `llm` mode (protected, access codes) | Claude `claude-opus-5-5`, one request, no retries or fallbacks, output cap of 32,000 tokens | No (off) |
| AI repair (`BUNYAN_REPAIR=llm`) | Claude, one bounded request after a deterministic restore | No (experimental) |
| Architect, Developer, QA, Project Manager, repair (`restore`) | **Never** | Deterministic |

## 3. Tech Stack and Engineering Decisions

### 3.1 Technologies

| Technology | Role | Why we selected it | Benefits | Alternatives actually evaluated | Decision |
|---|---|---|---|---|---|
| Python 3.11 | Backend, five agents, tests | One language for the API, agents and contracts | Shared Pydantic models and fixtures | None formally | — |
| FastAPI + Pydantic v2 | REST API, request and contract validation | Typed models give 422 errors on bad input | Declarative validation of approvals and answers | None formally | Exact versions in PR #30 after the 2026-12-04 breakage (CI-verified; **not merged or deployed**) |
| React 19 + Vite, JavaScript | Web UI (Arabic interface; Arabic or English content) | Components, fast builds, static output served by FastAPI | Built first against a mock API; one origin in production | No TypeScript (kept JS) | — |
| Anthropic Claude (`claude-opus-5-5`) | Business Analyst `llm` mode, experimental AI repair | Structured requirements from free Arabic/English text | Schema-valid output in 5 paid requests | **CrewAI** as the agent framework | **Rejected for the paid path:** about 150 packages, about 16 min install; the direct SDK is used (`69ac7aa`) |
| Playwright + Chromium | QA Tester, preview check, browser tests | Proves CRUD works in a real browser, including reload | Real outcomes, not mocks | None formally | — |
| HTML/CSS/JS + `localStorage` | Generated apps | Runs anywhere with no server | Previewable and downloadable as plain files | — | One entity, one browser (limitation) |
| Docker (multi-stage) | One image: frontend, backend, Node, Chromium | Reproducible; QA needs a browser | Non-root, health check, CR-safe entrypoint | — | — |
| Railway | Hosting, volume, HTTPS | Dockerfile builds, persistent volume, health-gated deploys | Simple public demo | **Config as Code vs Infrastructure as Code** | **Kept the service settings:** the service never read `railway.json`; the generated IaC file had no volume, so migrating was risky |
| GitHub + Actions | Code, PRs, CI, manual paid test | Review history; CI on every change | 732 Python tests, a Docker job, browser journeys | — | `workflow_dispatch` added for manual runs |
| JSON files on `/data` | Project storage | No database needed for a demo | Inspectable records that survive redeploys | — | Single instance (limitation) |

### 3.2 Key engineering decisions

| Decision | Reason and evidence |
|---|---|
| Five specialised agents with JSON contracts | Parallel ownership by five members; problems surface at the boundary as precise errors (§4.3) |
| Model only where there is no single right answer | Design, code and tests are computed in code: accurate, free and never hallucinated |
| Approval before building | The user controls scope; enforced in `pipeline.py` |
| Real-browser QA plus a preview rendering check | Unit tests cannot prove CRUD in a browser; the 8 checks did not see the preview (§4.1) |
| Repair only counts when files change | Honest results; bounded runs (`MAX_REPAIRS = 2`) |
| Guest sessions instead of tester accounts | A public demo cannot hand out accounts; login mode is kept as a tested rollback (`5c79adb`) |
| Lifetime $5 ledger instead of only a daily cap | A daily cap does not bound total spend (`563d695`) |
| Self-contained preview document | A sandboxed preview cannot send the guest cookie with second requests (PR #27) |
| Deploy from an exact commit with LF line endings | A Windows checkout once broke the entrypoint (PR #28) |

### 3.3 Approaches we changed (with evidence)

| Original approach | What went wrong | Change |
|---|---|---|
| CrewAI as the analyst's only backend | Heavy install for Docker and CI | Direct Anthropic SDK; CrewAI kept as an option |
| Per-tester logins | Friction for a public demo | Signed anonymous guest sessions |
| Five PRs reviewed separately | They passed alone but clashed together | One integration branch (Nov 11), then a delivery PR (#16) |
| Preview linking `style.css` and `app.js` | Blank for guests (cookie not sent) | One document with hashed inline code (PR #27) |
| Unpinned `fastapi` | A new release broke every request in CI | `backend/requirements-server.txt` in PR #30 (CI-verified; **pending** merge and deployment) |
| Uploading the working folder | CRLF entrypoint crashed the container | `scripts/railway_deploy.py` uploads a clean LF checkout (PR #28) |

**Not done:** no other LLM, provider or framework was benchmarked, and no single-model baseline was
built.

## 4. Challenges, Testing and Results

### 4.1 Challenge 1: a blank preview while QA said 8/8

- **Problem.** On the live site, completed projects showed QA 8/8, but the preview showed only
  "BUNYAN AI" and an empty 16×6-pixel button.
- **Investigation.**
  - **Reproduced locally.** A local run with no login rendered correctly, so the generated code was
    not the cause.
  - **Measured in Chromium in guest mode.** Over the DevTools protocol:
    - `index.html` arrived with the guest cookie (200);
    - `style.css` and `app.js` arrived without it: blocked `SchemefulSameSiteLax`, then 404, then
      `ERR_BLOCKED_BY_ORB`.
  - **The built-in browser pane** showed `ERR_BLOCKED_BY_CLIENT`, which was discarded as an artifact
    of that pane.
- **Root cause.**
  - The preview is served with CSP `sandbox`, which gives it an opaque origin, as intended.
  - Its own requests for the CSS and JS are therefore cross-site, and the `SameSite=Lax` guest
    cookie is not sent.
  - The owner check answered 404.
- **Why QA missed it.** The 8 checks serve the files from their own static server, with no cookie
  and no sandbox, so they never saw the preview.
- **Solution (PR #27).**
  - The preview is one self-contained document: the app's own CSS and JS are inlined and allowed by
    exactly two SHA-256 hashes. The sandbox is unchanged; there is no `unsafe-inline`.
  - A new **preview rendering check** renders that exact document in the sandboxed frame and checks
    visible, readable, usable UI and CRUD.
  - The UI says "ready" only when the preview is verified.
- **Verification.**
  - The regression tests failed in CI before the fix (run
    [46925883960](https://github.com/lolo67fa/bunyan-ai/actions/runs/46925883960): `title_visible:
    app title is ""`, `add_button_usable: size 16x6`) and passed after it.
  - Live, a project created **before** the deployment rendered without regeneration.
- **Lesson.** A test that does not use the delivery path does not test what the user sees. Verify
  the real preview, not only the app.

### 4.2 Challenge 2: making releases safe (outage, dependency drift, CI reliability)

- **Problem 1: a production outage (2026-12-02).**
  - A release uploaded from Windows crashed (`f766f385`): `exec … bunyan-entrypoint: No such file
    or directory`.
  - The site was down for about 5 minutes, and Railway had already marked the previous deployment
    `REMOVED`.
- **Root cause 1.** Git on Windows (`core.autocrlf`) turned `docker/entrypoint.sh` into CRLF line
  endings, so the kernel looked for the interpreter `/bin/sh\r`.
- **Problem 2: dependency drift (2026-12-04).**
  - CI suddenly failed everywhere.
  - `fastapi 0.165.1` with `opentelemetry-api 1.46.0`, released that day, failed every request with
    `TypeError: get_logger()` (run
    [47405620760](https://github.com/lolo67fa/bunyan-ai/actions/runs/47405620760)).
  - The Dockerfile allowed any `fastapi<1`, so any rebuild would have broken production.
- **Problem 3: CI reliability.** GitHub did not deliver some `pull_request` events, so CI could not
  be run by hand.
- **Solutions.**
  - **Line endings (PR #28):**
    - `.gitattributes` keeps container files LF, and the entrypoint is executable;
    - the Dockerfile strips CR and checks the script;
    - `scripts/check_deploy_files.py` runs in CI;
    - a CI job builds the image, runs a full guest journey inside it, and starts an image built from
      a deliberately CRLF entrypoint;
    - `scripts/railway_deploy.py` uploads only a clean checkout of an exact commit, runs
      pre-deployment and post-deployment checks, and rolls back by rebuilding the last known good
      commit.
  - **Health check:** Railway's health check (`/health`, 60 s) is now set on the service.
  - **Versions (pending):** exact server versions in `backend/requirements-server.txt`, used by CI and
    the Dockerfile. This is in PR #30: verified in CI, **not merged and not deployed**. Until then
    `main` allows any `fastapi<1`; the live image (built 2026-12-03, before the breaking release)
    is healthy.
  - **CI:** `workflow_dispatch` was added. When an event was lost, the same commit was pushed to a
    `feature/` branch to run CI on it.
- **Verification.**
  - Deployment `09be9b53` was released with the script: every pre-check and 12/12 post-checks
    passed, with variables and volume unchanged.
  - The CRLF simulation in CI passed.
  - PR #30 is green with the exact versions (run 47410118416 on `2fed463`); it is not deployed.
- **Status.** Deployed: the line-ending fixes, the CI image check, the deploy script and the health
  check (PR #28, release `34197ce`). Pending: the exact server versions (PR #30).
- **Lesson.** Deployments must be built from an exact, clean commit with pinned dependencies, and
  checked automatically before and after. A rollback must not depend on old deployments still
  existing.

### 4.3 Other challenges (summary)

| Challenge | Root cause | Fix and verification |
|---|---|---|
| Real Claude output broke the Architect | Real wording differed from hand-written samples: 7, then 8 unmapped messages, and one crash on repeated button text | Mapping rules and v0.3.1 (`d46a166`); tests replay the real outputs; 0 unmapped |
| Frontend and backend did not match | The frontend sent `idea`, the backend expected `prompt`; approval ignored its body | PR #5, PR #9; `tests/test_api_alignment.py` |
| Clarification button stuck on "Sending…" (2026-12-04) | `POST /answers` succeeded (200, answers saved), but the mock asked again and the screen released the button only on failure | **PR #30 (CI-verified; not merged or deployed):** the state is always released; an explanation is shown; Arabic errors. The browser test failed in CI before (run [47407764558](https://github.com/lolo67fa/bunyan-ai/actions/runs/47407764558)) and passed after ([47409302714](https://github.com/lolo67fa/bunyan-ai/actions/runs/47409302714)) |
| Paid AI on a public site | SDK retries, fallbacks and only a daily cap | One request per analysis; guest mode refuses a paid analyst; access codes; $5 lifetime ledger, fail-closed |
| Safari showed raw JSON | Homepage loads without a cookie used up the new-guest budget (429) | The site always loads; Arabic error page; UTF-8 JSON (`858ce45`, `7619e18`) |

### 4.4 Testing methodology

| Level | What it tests | Where | Model involved |
|---|---|---|---|
| Unit and contract tests | Each agent's schema, rules, edge cases | `backend/agents/*/tests` | None, or a **simulated** client for the analyst's LLM path |
| API and security tests | Routes, statuses, validation, guest isolation, quotas, CORS | `tests/test_api*.py`, `test_guest_mode.py`, … | None |
| Real-browser QA (CI) | The 8 checks in Chromium on apps generated through the API | `tests/test_qa_pipeline.py`, `tests/e2e` | None (mock analyst) |
| Real-browser preview tests (CI) | The preview as guests see it: frame, tab, phone, ZIP | `tests/test_preview_browser.py` | None |
| Real-browser UI journey (CI) | Clarification → review → app through the React UI | `tests/test_clarification_browser.py` (PR #30) | None |
| Docker image (CI) | Build, start, full guest journey, CRLF safety | Job `docker-image` | None |
| Live checks | Homepage, cookies, QA, preview, ZIP, isolation, CSRF on the public site | `scripts/railway_deploy.py smoke`; Chromium over CDP | None (mock analyst) |
| **Protected paid tests** | One real Claude request per run, typed confirmation | `.github/workflows/ba-live-test.yml` | **Real Claude (paid)** |
| Budget and AI repair | Ledger arithmetic, AI repair logic | `test_llm_budget.py`, `test_llm_repair.py` | **Simulated** model only |

### 4.5 Automated results (CI on `main` @ `8f9f8d5`)

| Suite | Result |
|---|---|
| Deployment safety | 16 passed |
| Business Analyst | 298 passed, 1 skipped (CrewAI not installed) |
| Architect | 60 passed |
| API, BA LLM mode, security, guest mode | 76 passed |
| Pipeline and storage | 60 passed |
| Project Manager | 74 passed |
| Artifacts, preview, CORS | 76 passed |
| QA with real Playwright (generated apps) | 56 passed |
| Preview as guests see it (real Chromium) | 16 passed |
| Developer smoke test · React tests · build | PASS · 30/30 · built |
| Docker image: full guest journey | 12/12 checks |
| **Total Python** | **732 passed** |

Source: [run 47084343615](https://github.com/lolo67fa/bunyan-ai/actions/runs/47084343615).

### 4.6 Experiments

**Type:** **CI** = automated in GitHub Actions; **Browser** = real Chromium; **Live** = the public
site; **Paid** = real Claude request; **Sim.** = simulated model; **Rec.** = recorded by the team.

| ID | What was tested | Expected | Actual observed | Status | Root cause (if failed) | Fix or lesson | Evidence |
|---|---|---|---|---|---|---|---|
| E01 | Arabic CRUD generation (CI, Browser, Live) | `completed`, QA 8/8, RTL app | Arabic inventory 8/8 in CI; live Arabic booking app `d55e440f` 8/8, preview `verified` ([log](https://github.com/lolo67fa/bunyan-ai/blob/09ec6cc4ea0adfb502d4be273b2f543ec6ab9430/docs/final/img/screens/capture-log.json)) | Pass | — | Arabic validation wording needed its own mapping | CI `[arabic-inventory]`; live `d55e440f` |
| E02 | English CRUD generation (CI, Browser) | QA 8/8, ZIP equals the stored files | Task manager and appointment booking 8/8 | Pass | — | One pipeline serves both languages | CI `[english-task-manager]`, `[appointment-booking]` |
| E03 | Clarification, then review (Live) | Answers saved; review reached | Suggested type answered → requirements ready | Pass | — | The mock understands only its suggested types | Figures 1.3, 1.4 |
| E04 | Approval workflow validation (CI) | Invalid bodies → 422, state unchanged | As expected | Pass | — | Typed request models | `tests/test_api_alignment.py` |
| E05 | QA failure and deterministic repair (CI, Docker, Rec.) | Defect caught; repair; re-test passes | Broken persistence caught in CI; 7/8 → `app.js` restored → 8/8 | Pass | — | Count a repair only if files changed | `tests/test_qa_pipeline.py` (real QA finds a real defect in a broken app); `tests/test_repair_loop.py` |
| E06 | Real Claude analysis (Paid, Rec.) | Schema-valid requirements; app passes QA | 5 requests in 4 runs, about $1.29; the library app went on to QA 8/8 | Pass | — | Paid AI confined to one step | Runs 44769184001, 44725920842, 44716341099, 42211456095 |
| E07 | Real output → Architect (first attempt) | 0 unmapped messages | 7, then 8 unmapped, and one crash | **Fail → fixed** | Real wording differed from the samples | Mapping rules plus real-output fixtures; 0 unmapped | `d46a166`, `19d12a3` |
| E08 | Preview for guests (Live) | The app renders in the preview | Blank: only "BUNYAN AI" and a 16×6 button | **Fail → fixed** | Sandbox plus `SameSite=Lax` cookie (§4.1) | Self-contained preview; preview check | PR #27; run 46925883960 |
| E09 | Guest isolation and CSRF (CI, Live) | Other guests get 404; cross-site write 403 | 404/404/404 and 403 | Pass | — | Owner check per route | Smoke test on `09be9b53` |
| E10 | ZIP download and `localStorage` (Live, Browser) | All files; app works from disk | 10 files; record kept after reload | Pass | — | — | Figure 1.13 |
| E11 | Clarification with a free answer (Live, then CI) | Button released; reason shown | Stuck on "Sending…" | **Fail → fix pending** (PR #30) | Loading state released only on failure | `finally` plus an explanation; browser test | Runs 47407764558 → 47409302714 |
| E12 | Deploy from a Windows checkout (Live) | Container starts | Crashed (`f766f385`) | **Fail → fixed** | CRLF entrypoint (§4.2) | `.gitattributes`, Dockerfile guard, deploy script | PR #28; `docs/deploy/RELEASES.md` |
| E13 | Docker image start, including a CRLF entrypoint (CI) | `/health` 200; full journey | 12/12; CRLF image starts | Pass | — | Defence in depth | Job `docker-image` |
| E14 | CI after a new FastAPI release (CI) | Tests pass | Every request 500 | **Fail → fix pending** (PR #30) | Unpinned `fastapi` / `opentelemetry-api` | `backend/requirements-server.txt` | Run 47405620760 |
| E15 | $5 lifetime budget (Sim.) | Refused at $5; survives restart; no overspend | 22 tests pass | Pass (in code) | — | Not active in production | `tests/test_llm_budget.py` |

### 4.7 Results summary

- **Demonstrated live and in CI:** idea → requirements → clarification → approval → architecture →
  app → real-browser QA → preview verification → plan and risks → preview and ZIP, in Arabic and
  English.
- **Real model:** 5 paid requests, all schema-valid. One real output completed the whole pipeline
  with QA 8/8.
- **Failures found, each with a test that failed first:**
  - fixed and deployed: E07, E08 and E12;
  - fixed and verified in CI, but pending merge and deployment (PR #30): E11 and E14.
- **Not proven:** a user study, model comparisons, timing studies, and a paid AI repair run.

## 5. Team Contributions and Project Links

### 5.1 Team (verified from commits, pull requests and `docs/team-roles.md`)

| Member | Role | Responsibilities | Real contributions | GitHub evidence |
|---|---|---|---|---|
| **Ghala Alshreef** (`lolo67fa`) | Founder and project lead; Business Analyst owner; integration, security and delivery | Scope, team roles, integration, deployment, security | The Business Analyst (mock and real Claude modes, contract, scope guard, clarification, revisions, cost-controlled live tests); the orchestrator and repair loop; integration of every component; API extensions (approval, artifacts, preview, ZIP); Docker, Railway, CI; guest mode, protected analyst, $5 ledger; the preview fix, deployment hardening, releases and documentation | PRs #1, #2, #6, #8, #15–#19, #22–#30; `git blame`: `backend/orchestrator`, `backend/agents/business_analyst`; [contribution audit](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/ghala-contribution-audit.md) |
| **Naifah** (`alnaifa-a`) | Software Architect agent | Screens, fields, rules, messages | The Architect and the `architecture.json` contract (v0.3.0): screens, input controls, validation rules, per-field messages, verbatim criteria, display formats. Open: generated-app identity and frontend fixes | PR #4; open PRs #20, #21; `git blame` of `backend/agents/architect` |
| **Yara** (`yaraaldos`) | Developer agent | Application generation | The deterministic generator (safe config injection, input checks), the reusable CRUD template (HTML/CSS/JS, `localStorage`, validation, `data-testid` hooks) and its CI smoke test | PR #10 (`dc9c859`, `403ee15`, `16c8d24`); `git blame` of `templates/crud` |
| **Sara** (`SarahAlBukhaytan`) | QA Tester agent | Browser testing | The fixed 8-check Playwright suite, the QA agent (`run_qa`, report validation, quality log), the `test_report.json` contract and QA v0.2; reported the AC-2 conflict | PR #7; `git blame` of `tests/e2e`, `backend/agents/qa_tester` |
| **Jood** (`jood-sys`) | Project Manager agent and frontend | Website, identity, planning agent | The React frontend with a mock API, API alignment, the visual identity and Riyadh theme, the Project Manager agent (`project_plan.md`, `risks.md`) | PRs #3, #9, #12, #14; `git blame` of `frontend/src`, `backend/agents/project_manager` |
| **Alanoud** (`alanoudalsaab07`) | Backend API | Server foundation | The FastAPI application, Pydantic API contracts, JSON storage, the analyst endpoint, approval and answers validation, the first CI pipeline | PR #5 (14 commits, e.g. `19eb78c`, `fc3bfef`, `00a3a4a`); `git blame` of `backend/schemas` |

<div class="affil">
<h4>Project Affiliation &amp; Leadership</h4>
<p>Developed within the Artificial Intelligence Track<br>
Tuwaiq Club – King Saud University<br>
Supported by Tuwaiq Academy</p>
<p class="lead-by">Under the Leadership of:</p>
<p class="name">Meshal Alrashed</p>
</div>

**Changes of responsibility.** The orchestrator and most backend integration were first assigned to
Alanoud. Ghala delivered them on top of Alanoud's FastAPI base. The frontend, first listed under
Naifah, was delivered by Jood.

Claude Code, an AI coding tool, was used by the lead. It is a tool, not a team member.

### 5.2 Project links

| Resource | Link |
|---|---|
| GitHub repository | [github.com/lolo67fa/bunyan-ai](https://github.com/lolo67fa/bunyan-ai) |
| Live platform | [bunyan-production-dfa4e72b.up.railway.app](https://bunyan-production-dfa4e72b.up.railway.app) |
| README (setup, run, test) | [README.md](https://github.com/lolo67fa/bunyan-ai/blob/main/README.md) |
| PRD and technical documentation | [BUNYAN-PRD.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/BUNYAN-PRD.md) · [BUNYAN-TECHNICAL-DOCUMENTATION.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/BUNYAN-TECHNICAL-DOCUMENTATION.md) |
| Diagram sources | [docs/final/src/diagrams.py](https://github.com/lolo67fa/bunyan-ai/blob/f891a87aaf8d09d6c9ec7414993c41be15b8ec14/docs/final/src/diagrams.py) |
| Testing evidence | [CI runs](https://github.com/lolo67fa/bunyan-ai/actions) · [preview fix report](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/fixes/preview-blank-guest-mode.md) |
| Deployment runbook and releases | [DEPLOY-RUNBOOK.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/DEPLOY-RUNBOOK.md) · [RELEASES.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/deploy/RELEASES.md) |
| Demo video | [Watch the demo on Google Drive](https://drive.google.com/file/d/1SSKTCSMvHQsBlkDPmS0P_UUBFXyvuWCb/view?usp=drivesdk) (provided by the team) |

### 5.3 Important pull requests

| PR | Content | Author |
|---|---|---|
| [#2](https://github.com/lolo67fa/bunyan-ai/pull/2), [#4](https://github.com/lolo67fa/bunyan-ai/pull/4), [#7](https://github.com/lolo67fa/bunyan-ai/pull/7), [#10](https://github.com/lolo67fa/bunyan-ai/pull/10), [#12](https://github.com/lolo67fa/bunyan-ai/pull/12) | The five agents: BA, Architect, QA, Developer, PM | Ghala, Naifah, Sara, Yara, Jood |
| [#3](https://github.com/lolo67fa/bunyan-ai/pull/3), [#5](https://github.com/lolo67fa/bunyan-ai/pull/5), [#9](https://github.com/lolo67fa/bunyan-ai/pull/9), [#14](https://github.com/lolo67fa/bunyan-ai/pull/14) | Frontend, API, alignment, Riyadh theme | Jood, Alanoud |
| [#16](https://github.com/lolo67fa/bunyan-ai/pull/16), [#17](https://github.com/lolo67fa/bunyan-ai/pull/17) | Integrated delivery; repair loop and protected analyst | Ghala |
| [#22](https://github.com/lolo67fa/bunyan-ai/pull/22), [#23](https://github.com/lolo67fa/bunyan-ai/pull/23) | Secure AI capabilities; $5 lifetime budget | Ghala |
| [#27](https://github.com/lolo67fa/bunyan-ai/pull/27) | Blank preview fix and preview verification | Ghala |
| [#28](https://github.com/lolo67fa/bunyan-ai/pull/28) | Deployment hardening (CRLF, CI image, deploy and rollback) | Ghala |
| [#30](https://github.com/lolo67fa/bunyan-ai/pull/30) | Clarification fix and exact server versions (**open**: CI-verified, not merged or deployed) | Ghala |

## Appendix A: Evidence index

| Evidence | Reference |
|---|---|
| Latest green CI on `main` | [47084343615](https://github.com/lolo67fa/bunyan-ai/actions/runs/47084343615) |
| Preview bug: failing before the fix / CI after | [46925883960](https://github.com/lolo67fa/bunyan-ai/actions/runs/46925883960) / [46930130767](https://github.com/lolo67fa/bunyan-ai/actions/runs/46930130767) |
| Dependency breakage | [47405620760](https://github.com/lolo67fa/bunyan-ai/actions/runs/47405620760) |
| Clarification bug: failing before / passing after | [47407764558](https://github.com/lolo67fa/bunyan-ai/actions/runs/47407764558) / [47409302714](https://github.com/lolo67fa/bunyan-ai/actions/runs/47409302714); latest PR #30 commit green: [47410118416](https://github.com/lolo67fa/bunyan-ai/actions/runs/47410118416) |
| Live releases | `09be9b53` (`34197ce`, current), `d3730193` (`8afcef3`), `f766f385` (crashed): [RELEASES.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/deploy/RELEASES.md) |
| Paid Claude runs | GitHub Actions runs 42211456095, 44716341099, 44725920842, 44769184001 ([AI-RELEASE-PLAN.md](https://github.com/lolo67fa/bunyan-ai/blob/main/docs/AI-RELEASE-PLAN.md)) |
| Screenshots in §1.11 | Live "Task Manager" project `d4fc313c`, 2026-12-08 (QA run 21:50 UTC): [capture-log.json](https://github.com/lolo67fa/bunyan-ai/blob/f891a87aaf8d09d6c9ec7414993c41be15b8ec14/docs/final/img/screens/capture-log.json) |
| Demo video | [Google Drive](https://drive.google.com/file/d/1SSKTCSMvHQsBlkDPmS0P_UUBFXyvuWCb/view?usp=drivesdk) |
