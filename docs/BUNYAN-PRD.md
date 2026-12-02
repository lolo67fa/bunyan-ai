# BUNYAN AI (<bdi lang="ar">بُنيان</bdi>): Project Overview and Product Requirements Document

| | |
|---|---|
| **Product** | BUNYAN AI, <bdi lang="ar">بُنيان</bdi> ("structure, building") |
| **Category** | Agentic AI · Multi-agent systems · AI-assisted software development |
| **Team** | Six members: Ghala Alshreef (project lead), Naifah, Yara, Sara, Jood, Alanoud |
| **Organization** | Tuwaiq Club, King Saud University |
| **Repository** | https://github.com/lolo67fa/bunyan-ai |
| **Live demo** | https://bunyan-production-dfa4e72b.up.railway.app |
| **Baseline** | `main` @ [`03ea778`](https://github.com/lolo67fa/bunyan-ai/commit/03ea778) (November 21, 2026) |
| **Companion documents** | [Technical documentation](BUNYAN-TECHNICAL-DOCUMENTATION.md) · [Submission summary](BUNYAN-SUBMISSION-SUMMARY.md) · [Speaker notes](BUNYAN-PRESENTATION-NOTES.md) · [Submission package](submission/) · [Compliance checklist](submission/BUNYAN-Requirements-Compliance-Checklist.md) |
| **Document status** | Verified against the code on `main` and GitHub on November 29, 2026 |

**How to read this document.** Every capability is labelled with its real state:

- **Live:** active on the public demo.
- **Implemented, off:** on `main` and tested, but switched off in production by configuration.
- **Experimental:** on `main`, tested only with simulated model responses, never with a paid call.
- **Not built:** planned or out of scope.

Where evidence is missing, the document says so in [§9 Evidence gaps](#9-evidence-gaps).

---

## 1. Problem statement

Turning an idea for a simple software tool into a working application takes several distinct skills,
even when the tool only stores and edits records:

1. **Requirements analysis.** Ideas arrive as informal sentences ("I want a site to manage my
   inventory"). Someone has to decide what the records are, which fields they have, which rules apply
   and how success will be checked. Ambiguities found late are expensive.
2. **Design.** The requirements must become screens, form controls, validation rules, messages and
   navigation.
3. **Implementation.** Someone must write the HTML, CSS and JavaScript, including validation and
   storage.
4. **Testing.** The result has to be checked in a real browser: can a record be created, listed,
   edited, deleted, and does it survive a page reload?
5. **Planning and reporting.** A plan, a status and a list of risks are needed to know what was built
   and what is still wrong.

Students, beginners and very small teams rarely have all five skills at once, and documentation and
testing are usually the first things skipped.

**What BUNYAN automates.** For one well-defined class of software, single-entity CRUD (create, read,
update, delete) web applications, BUNYAN runs all five steps automatically and keeps every artifact.

**What still needs a person.**

- The user must **approve the requirements** before anything is built (enforced in
  `backend/orchestrator/pipeline.py`: the pipeline refuses to run unless `requirements_approved` is
  `True`).
- The user decides whether the generated app is acceptable. QA failures are reported, not hidden.
- Any reuse of the generated code beyond a prototype needs human review. BUNYAN is an academic
  prototype, not a production code generator.

## 2. Proposed solution

BUNYAN coordinates **five specialised agents** that work like a small software team, connected by an
orchestrator and structured JSON contracts:

| # | Agent | Input → output | How it works today |
|---|---|---|---|
| 1 | Business Analyst | idea (+ answers, + change requests) → `requirements.json` | `mock` mode (deterministic, predefined example domains) on the live demo; `llm` mode with Anthropic Claude `claude-opus-5-5`, verified in paid GitHub Actions runs |
| 2 | Software Architect | approved requirements → `architecture.json` | Deterministic rules |
| 3 | Developer | requirements + architecture (+ QA defects) → `index.html`, `style.css`, `app.js` | Deterministic CRUD template |
| 4 | QA Tester | the generated app → `test_report.json` | Real Chromium via Playwright, 8 fixed checks |
| 5 | Project Manager | all outputs + the real QA result → `project_plan.md`, `risks.md` | Rules mode, no model calls |

The user reviews and approves the requirements; the remaining four agents then run automatically.
If QA finds defects, the Developer may repair the app up to two times and QA re-tests after every real
change. The user receives a sandboxed preview, a ZIP of all files and the full trail of artifacts.

**Actual scope of generated applications** (from `docs/SUBMISSION.md` §1 and the Architect's input
checks): one entity per app; HTML, CSS and vanilla JavaScript; data stored in the browser's
`localStorage`; create, list, search, edit and delete; field validation; Arabic (RTL) or English (LTR).

**Explicitly not supported:** multi-entity or related-record apps, server-side databases or APIs,
logins inside the generated app, payments, native mobile apps, enterprise systems (ERP/CRM),
real-time collaboration, deployment of the generated app. The Business Analyst's scope guard flags
such requests and either excludes them or rejects the idea.

## 3. Target users

| User group | Need | Validation status |
|---|---|---|
| Students and beginner developers | See how an idea becomes requirements, design, code and tests; study a working CRUD app | **Intended.** No formal user study was run. |
| Entrepreneurs validating a simple idea | A clickable prototype of a record-keeping tool in minutes | **Intended.** Not formally validated. |
| Non-technical users | Describe a tool in Arabic or English without writing code | **Intended.** The public demo is open to guests; one real visitor's bug report (Safari) was received and fixed (`858ce45`). |
| Technical teams prototyping basic web apps | A tested starting point plus requirements and test evidence | **Intended.** Not formally validated. |

**Users actually exercised in testing:** the six team members, automated browser journeys (local, in
Docker and against the live site) and the live demo's guest visitors. No usability study, survey or
user metrics were collected (see [§9](#9-evidence-gaps)).

## 4. Core features

| Feature | State | Evidence |
|---|---|---|
| Natural-language idea submission | Live | `POST /projects` (`backend/main.py`), React idea page |
| Arabic and English (RTL/LTR UI, Arabic and Gulf-dialect ideas) | Live | BA language detection, samples `inventory_dialect_ar`, CI scenario `arabic-inventory` |
| Requirements analysis with clarification, approval and change requests | Live (mock analyst) | `awaiting_clarification`, `awaiting_approval`, `/answers`, `/approve` |
| Real LLM requirements analysis (Claude `claude-opus-5-5`) | **Implemented, off** on the live demo | 4 paid GitHub Actions runs (5 requests), see [technical documentation §2.4 and §7.3](BUNYAN-TECHNICAL-DOCUMENTATION.md#73-experiments) |
| Protected real analyst for invited testers (access codes, quotas, budget) | **Implemented, off** | `backend/llm_access.py`, `tests/test_llm_access.py` (18 passed) |
| Architecture planning (`architecture.json`) | Live | `backend/agents/architect`, 60 tests in CI |
| Automated app generation | Live | `backend/agents/developer`, `templates/crud`, CI smoke test |
| Browser-based QA (8 checks in Chromium) | Live | `backend/agents/qa_tester`, `tests/e2e`; CI runs real Playwright |
| Deterministic repair loop (≤ 2 repairs, re-test after each real change) | Live | `pipeline._repair_loop`, `tests/test_repair_loop.py` |
| AI repair strategy (`BUNYAN_REPAIR=llm`) | **Experimental, off** | `tests/test_llm_repair.py` with a stand-in model; no paid call |
| Project Manager outputs (`project_plan.md`, `risks.md`) | Live | `backend/agents/project_manager`, 74 tests in CI (with pipeline tests) |
| Sandboxed interactive preview | Live | `GET /projects/{id}/preview/` with CSP `sandbox` |
| Downloadable project files (ZIP) | Live | `GET /projects/{id}/download` |
| Guest sessions and project isolation | Live | signed HttpOnly cookie, owner checks, `tests/test_guest_mode.py` (18) |
| Cumulative AI budget ($5 lifetime, fail closed) | **Implemented, off** | `backend/llm_budget.py`, `tests/test_llm_budget.py` (22) |

**Mock versus real model, stated plainly.** The public demo's Business Analyst runs in `mock` mode:
it recognises predefined example domains (tasks, inventory, appointments/bookings and similar) and
asks for clarification or refuses other ideas. Real Claude analysis exists, is tested, and ran in
five paid requests in four recorded GitHub Actions runs, but it is not offered to anonymous visitors. The other four agents never
call a model on the live site.

## 5. Requirements

### 5.1 Functional requirements

| ID | Requirement | Priority | State |
|---|---|---|---|
| FR-01 | The user can submit an application idea in Arabic or English (3–4,000 characters, containing words). | Must | Live |
| FR-02 | The Business Analyst produces a `requirements.json` with entities, typed fields, validation rules, CRUD operations, functional requirements, user stories and Given/When/Then acceptance criteria. | Must | Live (mock); real model verified offline of the live site |
| FR-03 | When essential information is missing, the analyst returns blocking clarification questions, and the user can answer them. | Must | Live |
| FR-04 | Out-of-scope requests (login, payments, native apps, servers, real-time, messaging, uploads, ERP/CRM) are flagged; an idea with no CRUD content is rejected with reasons. | Must | Live |
| FR-05 | The user can approve the requirements or request changes with written feedback (at least 3 characters). | Must | Live |
| FR-06 | No design or code is produced before the user approves. | Must | Live, enforced in the orchestrator |
| FR-07 | The Architect produces `architecture.json`: screens, fields, input controls, validation rules, messages, display formats. | Must | Live |
| FR-08 | The Developer generates `index.html`, `style.css` and `app.js` with all four CRUD operations, validation and `localStorage` persistence. | Must | Live |
| FR-09 | QA runs 8 fixed checks in a real browser and stores `test_report.json` with every real failure message. | Must | Live |
| FR-10 | On QA failure, the Developer repairs at most twice; QA re-tests only after a repair that changed files; nothing is claimed otherwise. | Should | Live (deterministic) |
| FR-11 | The Project Manager writes `project_plan.md` and `risks.md` from the real results, including QA failures and repairs. | Should | Live |
| FR-12 | The user can preview the generated app in a sandbox and download all artifacts as a ZIP. | Must | Live |
| FR-13 | The UI shows each project's status and the current agent while the pipeline runs. | Must | Live |
| FR-14 | A visitor can use the site without an account; each visitor sees only their own projects. | Must | Live |
| FR-15 | Invited testers can unlock the real analyst with an access code, within per-code, daily and lifetime budgets. | Could | Implemented, off |

### 5.2 Non-functional requirements

| ID | Requirement | How it is met | State |
|---|---|---|---|
| NFR-01 | **Contract integrity:** every hand-off is validated against a schema. | Pydantic models per agent (`RequirementsDocument`, `ArchitectureDocument`, `QAReport`); invalid output is rejected, never passed on | Live |
| NFR-02 | **Honest reporting:** no invented passes or repairs. | QA report validation (summary must match checks); repair counted only when files changed | Live |
| NFR-03 | **Isolation of generated code:** generated apps are untrusted. | Preview under CSP `sandbox` without network; QA on 127.0.0.1 with secrets removed | Live |
| NFR-04 | **Visitor isolation:** one guest cannot read another's projects. | Owner check on every route returns 404 | Live, tested |
| NFR-05 | **Abuse limits:** limits per guest, per address and site-wide; counters survive restarts. | `backend/security.py` | Live |
| NFR-06 | **Cost safety:** no paid request without explicit configuration; worst case reserved before each request; fail closed. | Startup checks, `llm_access.py`, `llm_budget.py`; guest mode refuses to start with a paid analyst | Live (paid paths off) |
| NFR-07 | **Bilingual UX:** Arabic RTL and English LTR, light and dark themes, desktop and mobile. | React app with Riyadh theme tokens | Live |
| NFR-08 | **Reproducible deployment:** one image, health check, persistent volume, rollback point per deployment. | `Dockerfile`, `compose.yaml`, `railway.json`, `DEPLOY.md` | Live |
| NFR-09 | **Automated verification:** tests run on every push and pull request. | `.github/workflows/ci.yml`: Python suites, real Playwright, React tests and build | Live |
| NFR-10 | **No secrets in code:** keys only in platform variables or GitHub secrets. | `.gitignore`, `deploy.env.example`, secret scan before release | Live |

### 5.3 Users and use cases

| ID | Actor | Use case | Main flow | Related FR |
|---|---|---|---|---|
| UC-01 | Guest | Build an app from a clear idea | Enter idea → review requirements → approve → watch stages → preview → download | FR-01, 02, 05–09, 11–13 |
| UC-02 | Guest | Clarify a vague idea | Enter vague idea → answer blocking questions → review → approve | FR-03, 05 |
| UC-03 | Guest | Revise requirements | Review → request changes with feedback → new analysis → approve | FR-05 |
| UC-04 | Guest | Out-of-scope idea | Enter idea that only asks for unsupported features → rejected with reasons | FR-04 |
| UC-05 | Guest | Inspect quality | Open the Tests view: 8 checks, failures with real messages, repair history | FR-09–11 |
| UC-06 | Invited tester | Use the real analyst | Enter access code → real Claude analysis within limits | FR-15 |
| UC-07 | Lead (admin) | Monitor AI spending | `GET /admin/llm-budget` with an admin login | NFR-06 |

### 5.4 Acceptance criteria

| ID | Criterion | Verified by |
|---|---|---|
| AC-01 | A clear English task-manager idea, once approved, reaches `completed` with QA 8/8 and a ZIP with all files. | CI run [44944833894](https://github.com/lolo67fa/bunyan-ai/actions/runs/44944833894): `test_real_qa_through_the_api[english-task-manager]` PASSED |
| AC-02 | The same holds for an Arabic inventory idea (RTL). | Same run: `[arabic-inventory]` PASSED |
| AC-03 | An app broken on purpose (persistence removed) is caught by the real QA suite. | Same run: `test_real_qa_finds_a_real_defect_in_a_broken_app` PASSED |
| AC-04 | A real Claude analysis is schema-valid and passes the rest of the pipeline. | Paid run 44769184001 (library idea) → offline pipeline QA 8/8 (`docs/SUBMISSION.md` §6) |
| AC-05 | A visitor without the project's cookie gets 404 on its API, preview and ZIP. | `tests/test_guest_mode.py`, `tests/test_club_security.py` (CI) |
| AC-06 | A paid request is refused when it would exceed the lifetime budget, including after a restart. | `tests/test_llm_budget.py` (22 passed, this audit) |
| AC-07 | A repair is counted only when files changed, and QA re-tests after it. | `tests/test_repair_loop.py` (11 passed; 2 real-Chromium cases need Node.js) |
| AC-08 | Invalid approval bodies (`{}`, misspelled keys, non-boolean values, feedback < 3 characters) are refused with 422 and the project state is unchanged. | `tests/test_api_alignment.py` (CI) |

### 5.5 Current limitations

| ID | Limitation | Consequence |
|---|---|---|
| LIM-01 | The public demo uses the mock analyst. | Only predefined example domains are analysed; other ideas get questions or a refusal. |
| LIM-02 | One entity per app, no relations. | Ideas such as "products with categories" are refused by the Architect. |
| LIM-03 | Generated apps store data in `localStorage`. | Data stays in one browser; not shared across devices or users. |
| LIM-04 | QA runs 8 fixed checks, not one test per acceptance criterion. | Some acceptance criteria are not compared word for word; the report lists them. |
| LIM-05 | The live repair strategy is deterministic. | It fixes generated files that differ from the approved contracts, not logic errors in the template. |
| LIM-06 | Real LLM output varies between runs. | The Architect reports messages it cannot map instead of dropping them. |
| LIM-07 | Railway trial resources. | Limited capacity; not intended for production traffic. |
| LIM-08 | Academic prototype. | Neither the platform nor the generated apps are meant for production use. |

### 5.6 Future enhancements

| ID | Enhancement | Precondition |
|---|---|---|
| FE-01 | Enable the protected real analyst for one invited tester (stage B of `docs/AI-RELEASE-PLAN.md`) | Lead's approval of model, limits and the $5 budget |
| FE-02 | Enable the AI repair strategy for the same testers (stage D) | Separate security, budget and paid-test approval |
| FE-03 | Multi-entity apps with relations | Architect, template and QA changes, and a team decision |
| FE-04 | One QA test per acceptance criterion | QA contract change |
| FE-05 | Server-side persistence and authentication in generated apps | Out of the CRUD-only MVP scope |
| FE-06 | Accessibility, visual-regression and performance testing | New QA checks |

## 6. Success measures

The README defined evaluation criteria before results were known. Measured values:

| Criterion | Measured result | Source |
|---|---|---|
| CRUD correctness and code execution | 8/8 checks in real Chromium for English tasks, Arabic inventory and appointment booking | CI run 44944833894 |
| Test pass rate before/after repair | One recorded case: 7/8 → restore → 8/8 (Docker, real-LLM library app) | `docs/SUBMISSION.md` §9 |
| Requirement satisfaction | Not measured per acceptance criterion (LIM-04) | — |
| Generation duration | Only partial figures: one real analysis took 96.0 s (run 42211456095); no end-to-end timing study | live-test summary |
| Scenario coverage | Tasks, inventory, appointments/bookings (mock); inventory and personal library (real model) | CI and paid runs |

## 7. Release state

- **`main`:** `03ea778` (November 21, 2026), CI green ([run 44944833894](https://github.com/lolo67fa/bunyan-ai/actions/runs/44944833894)).
- **Live site:** responds; health check `{"status":"ok"}`; Arabic RTL homepage; signed guest cookie
  (`HttpOnly; Secure; SameSite=Lax`); an unknown project returns 404 (checked read-only on
  November 29, 2026).
- **Deployed commit:** recorded as `main` @ `12a0dbf` (Railway deployment `d0d16d96`) in
  `docs/SUBMISSION.md` §5. Later commits on `main` (`70f19f7`, `03ea778`) change documentation and the
  Docker build context only. The deployed commit could not be re-checked from outside, because the site
  has no version endpoint.
- **Paid features on the live site:** all off (`BA_MODE=mock`, protected access unset, repair `restore`,
  no budget ledger).

## 8. Open pull requests

| PR | Author | Content | State |
|---|---|---|---|
| [#20](https://github.com/lolo67fa/bunyan-ai/pull/20) | Naifah (`alnaifa-a`) | Generated apps in the Bunyan visual identity | Open, not merged |
| [#21](https://github.com/lolo67fa/bunyan-ai/pull/21) | Naifah (`alnaifa-a`) | Frontend fixes from the identity review | Open, not merged |
| [#25](https://github.com/lolo67fa/bunyan-ai/pull/25) | Ghala (`lolo67fa`) | PRD, technical documentation, diagrams, submission summary and PDFs | Open, not merged (CI green) |
| `docs/bunyan-final-submission-completion` | Ghala (`lolo67fa`) | This submission package: slides, speaker notes, PDFs, diagrams, compliance checklist (includes #25's commits) | Open, not merged |

Statuses checked on GitHub on November 29, 2026. Pull requests #1–#19 and #22–#24 are merged, except
PRs #11 and #13, which were closed because their work was integrated through #14.

## 9. Evidence gaps

Stated so that reviewers know what is **not** proven:

1. **No user study.** Target-user value is argued, not measured.
2. **No model comparison.** Only `claude-opus-5-5` was used; no other model or provider was evaluated.
3. **No end-to-end timing study.** Only individual durations are recorded.
4. **Real-LLM analyses are few:** five paid requests in four runs (about $1.29 estimated in total). They prove the path
   works; they are not a statistical evaluation.
5. **The AI repair strategy was never run with a paid call.**
6. **Railway's deployment history and the live budget/visitor numbers** cannot be inspected from the
   repository; deployment facts come from the team's recorded notes.
