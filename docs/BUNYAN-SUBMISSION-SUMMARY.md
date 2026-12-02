# BUNYAN AI (<bdi lang="ar">بُنيان</bdi>) · Submission Summary

**Tuwaiq Club, King Saud University** · Six-member team · Multi-agent AI platform for CRUD web applications

| | |
|---|---|
| GitHub | https://github.com/lolo67fa/bunyan-ai |
| Live demo | https://bunyan-production-dfa4e72b.up.railway.app (guest access, no login) |
| Baseline | `main` @ `03ea778` (November 21, 2026), CI run 44944833894: success |
| Full documents | [PRD](BUNYAN-PRD.md) · [Technical documentation](BUNYAN-TECHNICAL-DOCUMENTATION.md) · [Speaker notes](BUNYAN-PRESENTATION-NOTES.md) · [Submission package](submission/) |

---

## 1. Project overview and PRD

**Problem.** Turning even a simple record-keeping idea into a working web app takes five skills
(requirements, design, coding, browser testing and planning) that students and small teams rarely have
together. Documentation and testing are usually skipped.

**Solution.** BUNYAN AI runs an idea, in Arabic or English, through five specialised agents that work
like a small software team: **Business Analyst → (user approval) → Architect → Developer → QA Tester →
Project Manager**. The user receives a working CRUD app (HTML, CSS, JavaScript, `localStorage`), a
sandboxed preview, a ZIP, and the requirements, architecture, real browser test report, plan and risks.

**Scope.** One entity per app with create, list, search, edit and delete. Out of scope: multi-entity
apps, server databases, logins inside the generated app, payments, native mobile apps, enterprise
systems.

**Target users.** Students and beginner developers, entrepreneurs validating a simple idea,
non-technical users, and teams prototyping basic web apps. These are intended users; no formal user
study was run.

**State of the main features.**

| Live on the demo | Implemented and tested, switched off | Experimental, off |
|---|---|---|
| Idea submission (AR/EN), mock Business Analyst with clarification, approval and change requests; Architect; Developer; QA in real Chromium; deterministic repair (≤ 2); Project Manager; sandboxed preview; ZIP; guest sessions and isolation | Real Claude analyst (`claude-opus-5-5`, 5 recorded paid runs); protected access codes; $5 cumulative AI budget | AI repair strategy (tested only with a stand-in model) |

The PRD defines functional requirements FR-01 to FR-15, non-functional requirements NFR-01 to NFR-10,
use cases UC-01 to UC-07, acceptance criteria AC-01 to AC-08, limitations and future work
([BUNYAN-PRD.md §5](BUNYAN-PRD.md#5-requirements)).

## 2. System architecture and AI workflow

![Architecture](diagrams/bunyan-architecture.svg)

![Workflow](diagrams/bunyan-ai-workflow.svg)

Sources: [`bunyan-architecture.mmd`](diagrams/bunyan-architecture.mmd),
[`bunyan-ai-workflow.mmd`](diagrams/bunyan-ai-workflow.mmd) (Mermaid, editable).

1. The React frontend sends the idea to FastAPI (`POST /projects`).
2. The Business Analyst writes `requirements.json`. If the idea is unclear, it asks questions; if it is
   out of scope, it rejects it.
3. The user approves or requests changes. **Nothing is built before approval**; the orchestrator
   enforces this.
4. The orchestrator (`backend/orchestrator/pipeline.py`) runs in the background:
   - Architect → `architecture.json`;
   - Developer → `index.html`, `style.css`, `app.js`;
   - QA → 8 checks in real Chromium → `test_report.json`.
5. On QA failure, the Developer repairs at most twice. QA re-tests only after a repair that changed
   files; otherwise no repair is claimed.
6. The Project Manager writes `project_plan.md` and `risks.md` from the real results. The run then
   ends `completed`, or `failed` with an error code.

**Where AI is used:** only the Business Analyst in `llm` mode (Claude `claude-opus-5-5`, one request,
no retries or fallbacks, 32,000-token output cap), off on the public demo. The Architect, Developer, QA
and Project Manager are deterministic: anything with one right answer is computed in code.

**Why specialised agents:**
- One owner per agent; the five agents were built in parallel.
- Validated JSON contracts that turn integration problems into precise errors.
- Determinism where it is possible.
- Paid AI confined to one step.

Limitation: a fixed order, and only what the template supports.

## 3. Tech stack and engineering decisions

| Technology | Where used | Why | Trade-off |
|---|---|---|---|
| Python 3.11, FastAPI, Pydantic v2 | Backend, agents, contracts | Typed APIs and schemas that reject invalid data | Contracts are still `-proposal` versions |
| React 19 + Vite 7 (JavaScript) | Frontend | Bilingual RTL/LTR UI, built against a mock API first | No TypeScript |
| Claude `claude-opus-5-5` via `anthropic==1.8.0` | Business Analyst `llm` mode | Structured requirements from free text | Paid and non-deterministic, so off on the demo |
| Playwright + Chromium (Node 22) | QA agent | Proves CRUD works in a browser, including reload | 8 fixed checks |
| HTML/CSS/JS + `localStorage` | Generated apps | No server needed; previewable and downloadable | One browser, one entity |
| Docker, Compose, Railway | Deployment | One image with everything QA needs; volume; rollback by redeploy | Large image; trial resources |
| GitHub Actions | CI and manual paid tests | Every push tested; paid runs need a typed confirmation | Some suites not in CI |

**Decisions changed by experience** (each with evidence in the
[technical documentation §5.3](BUNYAN-TECHNICAL-DOCUMENTATION.md#53-alternatives-changed-approaches-and-trade-offs)):
- CrewAI-only → direct Anthropic SDK backend (CrewAI needs ~150 packages).
- Tester logins → signed guest sessions, with login kept as a tested rollback.
- An interim PM → Jood's PM, merged unchanged.
- A daily AI cap → a $5 lifetime ledger.
- An abstract repair hook → a real `restore` strategy that only counts real changes.
- Separate PRs → one integration branch.

**No other model or framework was benchmarked.**

## 4. Challenges, testing and results

**Challenge 1: multi-agent integration** (contracts across five agents and real LLM output).
- What went wrong:
  - `idea`/`prompt` mismatch (422);
  - `/approve` accepting change requests as approvals;
  - AC-2 expecting errors for defaulted fields;
  - the Architect unable to map 7, then 8, real validation messages;
  - Architect v0.3.0 crashing on real output.
- Fixed with one integration branch, backwards-compatible contract additions and regression tests built
  on real model outputs.
- Result: 0 unmapped messages; a real-model app reached QA 8/8.

**Challenge 2: reliable and secure AI operations** (browser QA, controlled repair, paid-AI safety, isolation).
- One request per analysis; the server refuses unsafe settings at startup.
- Guests can never reach the paid analyst.
- Access codes with daily caps.
- A $5 lifetime ledger reserves the $0.72 worst case before each request and fails closed.
- Total recorded spend: about $1.29 for 5 requests.

**Testing.** Unit and contract tests per agent; hand-off tests with real model outputs; API and
pipeline tests; real-browser QA through the API; security, guest-isolation and budget tests; Docker and
live journeys. Simulated model responses are used everywhere except the five paid requests (four runs).

**CI on `main` (run 44944833894):**

| Suite | Result |
|---|---|
| Business Analyst | 298 passed, 1 skipped |
| Architect | 60 passed |
| API, security, guest mode | 76 passed |
| Pipeline and storage | 60 passed |
| Project Manager | 74 passed |
| Artifacts and CORS | 76 passed |
| QA with real Playwright | 56 passed |
| Developer smoke test | PASS |
| React tests / build | 27/27 / built |

**Experiments** (full table with model, environment and lessons: technical documentation §7.3):

| Experiment | Expected | Actual | Status | Evidence |
|---|---|---|---|---|
| A. Arabic CRUD | QA 8/8, RTL app, full ZIP | Arabic inventory 8/8 (mock, CI); real-Claude library app 8/8 (recorded) | Passed | CI `[arabic-inventory]`; paid run 44769184001 |
| B. English CRUD | QA 8/8, ZIP equal to stored files | Task manager and booking 8/8 (mock, CI) | Passed | CI `[english-task-manager]`, `[appointment-booking]` |
| C. QA failure + repair | Defect caught, repaired, re-tested | Caught in CI; 7/8 → `app.js` restored → 8/8 (Docker, recorded) | Passed | CI; `test_repair_loop.py`; `docs/SUBMISSION.md` §9 |
| D. Guest isolation | 404 for other guests and forged cookies | 18 + 16 tests; unknown project → 404 live | Passed | `test_guest_mode.py`, `test_club_security.py` |
| E. $5 budget | Refused at $5; survives restart | 22 tests (simulated model) | Passed in code | `test_llm_budget.py` |
| F. Protected analyst | Only codes unlock Claude | 18 tests, no paid call | Passed in code | `test_llm_access.py` |
| G. Railway persistence | Data kept after a deployment | Old projects and cookies intact after `d0d16d96` | Recorded | `docs/SUBMISSION.md` §5 |
| H. Real output → Architect | 0 unmapped messages | 7 and 8 unmapped and a v0.3.0 crash; 0 after the fix | Failed → fixed | `d46a166`, real-output fixtures |

**Failures we learned from:**
- CI that was green but ran no tests.
- The `idea`/`prompt` and approval bugs.
- The Architect crash on real output.
- A Safari 429 that showed raw JSON.
- A QA port collision in Docker.
- A paid run refused by its own confirmation guard (by design, no call made).

**Limitations:**
- The demo uses the mock analyst.
- One entity per app.
- 8 fixed checks rather than one test per acceptance criterion.
- The AI repair was never paid-tested.
- No user study, model comparison or timing study.
- Several budget, repair and access test files are not in CI.

## 5. Team contributions and links

| Team member | Role | Actual contributions | Evidence |
|---|---|---|---|
| Ghala Alshreef | Founder, project lead, Business Analyst, integration and delivery | Project definition and team plan; Business Analyst (mock + Claude, contract, cost-controlled live tests); orchestrator and repair loop; integration of all components; API extensions, preview and ZIP; frontend–backend connection; Docker, Railway, CI; security, guest mode, protected analyst, AI budget; release and documentation | PRs #1, #2, #6, #8, #15–#19, #22–#24; [contribution audit](ghala-contribution-audit.md) |
| Naifah | Software Architect | Architect agent and `architecture.json` contract (screens, fields, validation, per-field messages, verbatim texts, display formats) | PR #4; open PRs #20, #21 |
| Yara | Developer | Developer agent, CRUD template, CI smoke test | PR #10 |
| Sara | QA Tester | 8-check Playwright suite, QA agent, `test_report.json` contract (v0.2) | PR #7 |
| Jood | Project Manager and frontend | React frontend, API alignment, visual identity and Riyadh theme, Project Manager agent | PRs #3, #9, #12, #14 |
| Alanoud | Backend API | FastAPI application, API contracts, JSON storage, BA endpoint, input validation, first CI | PR #5 |

The orchestrator and most backend integration (first assigned to Alanoud) and the frontend (first
listed under Naifah) were delivered by Ghala and Jood respectively. Claude Code is a tool used by the
lead (42 co-authored commits), not a team member.

---

## Compliance checklist

The complete, requirement-by-requirement matrix is in [submission/BUNYAN-Requirements-Compliance-Checklist.md](submission/BUNYAN-Requirements-Compliance-Checklist.md).

| Evaluator requirement | Where it is covered |
|---|---|
| Problem statement | PRD §1; this summary §1 |
| Value proposition and solution | PRD §2; this summary §1 |
| Target users (intended vs validated) | PRD §3 |
| Core features, mock vs real AI | PRD §4 |
| Functional / non-functional requirements, use cases, acceptance criteria, limitations, future work | PRD §5 |
| Architecture diagram (Mermaid + SVG) | Technical doc §1; `docs/diagrams/bunyan-architecture.{mmd,svg}` |
| AI workflow step by step, inputs/outputs, contracts, QA decision, repair limits, where the LLM is used | Technical doc §2; `docs/diagrams/bunyan-ai-workflow.{mmd,svg}` |
| Why specialised agents (benefits and limits) | Technical doc §3 |
| 60–90 second diagram explanation | Technical doc §4; presentation notes §2 |
| Tech stack table with trade-offs | Technical doc §5.1 |
| Key technical decisions | Technical doc §5.2 |
| Alternatives and failed approaches | Technical doc §5.3 |
| Two main challenges | Technical doc §6 |
| Testing methodology (simulated vs real model) | Technical doc §7.1 |
| Real experiments (A–H, including one failed) with expected/actual results | Technical doc §7.3 |
| Unsuccessful experiments | Technical doc §7.4 |
| Results summary | Technical doc §7.5 |
| Team contribution table with evidence | Technical doc §8; this summary §5 |
| Project links and tested commit | PRD header and §7; this summary header |
| README links to the documents | `README.md` "Additional Documentation" |
| Slides (16:9) and separate speaker notes | `docs/submission/BUNYAN-Final-Presentation.pdf`, `BUNYAN-Speaker-Notes.pdf` |
| Evidence gaps stated | PRD §9; Technical doc §9 |
