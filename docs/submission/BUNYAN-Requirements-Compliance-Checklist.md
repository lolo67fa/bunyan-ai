# BUNYAN AI · Requirements Compliance Checklist

Maps every item of the five official evaluation requirements to the exact place where it is satisfied.
Checked against the repository (`main` @ `03ea778`, CI run 44944833894: success) and GitHub on
November 29, 2026.

**Status:** ✅ covered with evidence · ⚠️ covered, with a stated limitation · ❌ not covered.

Abbreviations: **PRD** = [BUNYAN-PRD.md](../BUNYAN-PRD.md) ([PDF](BUNYAN-PRD.pdf)) · **TD** =
[BUNYAN-TECHNICAL-DOCUMENTATION.md](../BUNYAN-TECHNICAL-DOCUMENTATION.md) ([PDF](BUNYAN-Technical-Documentation.pdf)) ·
**Slides** = [BUNYAN-Final-Presentation.pdf](BUNYAN-Final-Presentation.pdf) · **Notes** =
[BUNYAN-Speaker-Notes.md](BUNYAN-Speaker-Notes.md) ([PDF](BUNYAN-Speaker-Notes.pdf)).

## A. Project overview and PRD

| Requirement | Where | Status |
|---|---|---|
| Project idea | PRD header and §2; Slides 1, 3 | ✅ |
| Problem statement | PRD §1; Slide 2 | ✅ |
| Proposed solution | PRD §2; Slide 3 | ✅ |
| Target users | PRD §3; Slide 4 | ⚠️ intended users; no user study (PRD §9) |
| Main product features, with live / off / experimental state | PRD §4; Slide 7 | ✅ |
| Functional and non-functional requirements (FR-01–15, NFR-01–10) | PRD §5.1–5.2 | ✅ |
| Use cases and acceptance criteria tied to real tests | PRD §5.3–5.4 (every AC names its test or run) | ✅ |
| Limitations and future enhancements | PRD §5.5–5.6; Slide 16 | ✅ |
| Success measures | PRD §6 | ⚠️ requirement satisfaction and timing not measured (stated) |

## B. System architecture and AI workflow

| Requirement | Where | Status |
|---|---|---|
| Simple architecture diagram | [BUNYAN-Architecture.svg](BUNYAN-Architecture.svg) (+ PNG, Mermaid source); TD §1; Slide 5 | ✅ |
| LLM (Claude `claude-opus-5-5`), and where it is and is not used | TD §2.4; Slide 7; both diagrams (dashed gold) | ✅ |
| Tools (Playwright, Chromium, Docker, GitHub Actions) | TD §1.1, §5.1; architecture diagram | ✅ |
| APIs (REST routes, Anthropic API) | TD §1.2, §2.1 | ✅ |
| Frontend and backend | TD §1.1; diagram; Slide 5 | ✅ |
| Five AI agents and their contracts | PRD §2; TD §2.2; Slide 3 | ✅ |
| Orchestrator | TD §1.1, §2.1, §2.3; diagram | ✅ |
| User request lifecycle, step by step | TD §2.1 (11 steps with code locations and statuses); [BUNYAN-AI-Workflow.svg](BUNYAN-AI-Workflow.svg); Slide 6 | ✅ |
| Clarification loop, approval, QA pass/fail, ≤ 2 repairs, re-test only after real changes, failure handling | Workflow diagram; TD §2.3 | ✅ |
| Not implying that all five agents call an LLM | TD §2.4; Slide 7; diagram footnotes | ✅ |

## C. Tech stack and decisions

| Requirement | Where | Status |
|---|---|---|
| Technologies used | TD §5.1 (Python, FastAPI, Pydantic, React, Vite, Claude API, Playwright, Chromium, HTML/CSS/JS, Docker, Railway, GitHub Actions, persistent storage); Slide 8 | ✅ |
| Why each was selected, benefits, trade-offs | TD §5.1 columns | ✅ |
| Key decisions (multi-agent, contracts, deterministic generation, browser QA, controlled repair, protected LLM, lifetime budget, cloud deployment) | TD §3, §5.2 | ✅ |
| Alternatives considered and approaches abandoned, with reasons | TD §5.3 (6 rows, each with a commit or PR); Slide 9 | ✅ |
| No invented comparisons | TD §5.3 closing note: no other model, provider or framework was benchmarked | ✅ |

## D. Challenges, testing and results

| Requirement | Where | Status |
|---|---|---|
| Two main engineering challenges | TD §6.1 multi-agent integration; §6.2 reliable and secure AI operations; Slides 10–11 | ✅ |
| Problem → root cause → solution → actual result → lesson | TD §6.1–6.2 | ✅ |
| Real test results | TD §7.2 (CI run 44944833894 and a local re-run); Slide 12 | ✅ |
| 3–5+ experiments with expected and actual results, status, evidence | TD §7.3 detailed table (A–H, with model and environment); short table; Slides 13–14 | ✅ |
| At least one unsuccessful experiment and how it was resolved | TD §7.3 experiment H; TD §7.4 (7 failures); Slide 15 | ✅ |
| Real model vs mock vs deterministic, and local vs CI vs Docker vs production | TD §7.3 "Model · environment" column and legend | ✅ |
| Evidence for every numerical claim | TD §7.2–7.3 (run IDs, test names, commits, documents) | ⚠️ Docker and production results are recorded by the team; Railway history is not inspectable from the repository |

## E. Team contributions and project links

| Requirement | Where | Status |
|---|---|---|
| All six members with verified contributions | TD §8 (PRs, commits, `git blame`); Slide 17; [contribution audit](../ghala-contribution-audit.md) | ✅ |
| Shared work and changes of responsibility | TD §8 "Changes of responsibility" | ✅ |
| Claude Code described as a tool, not a member | TD §8; speaker notes for slide 17 and "Who did what?" | ✅ |
| GitHub link | https://github.com/lolo67fa/bunyan-ai (PRD header, Slide 18) | ✅ |
| Live platform link | https://bunyan-production-dfa4e72b.up.railway.app (PRD header, Slide 18) | ✅ |
| README with installation and execution instructions | [README.md](../../README.md) "Getting Started" (Docker, development, environment variables, tests) | ✅ |

## Submission package (this folder)

| # | Deliverable | File | Status |
|---|---|---|---|
| 1 | PRD (PDF) | [BUNYAN-PRD.pdf](BUNYAN-PRD.pdf) | ✅ |
| 2 | PRD (editable Markdown) | [../BUNYAN-PRD.md](../BUNYAN-PRD.md) | ✅ |
| 3 | Technical documentation (PDF) | [BUNYAN-Technical-Documentation.pdf](BUNYAN-Technical-Documentation.pdf) | ✅ |
| 4 | Technical documentation (editable Markdown) | [../BUNYAN-TECHNICAL-DOCUMENTATION.md](../BUNYAN-TECHNICAL-DOCUMENTATION.md) | ✅ |
| 5 | Submission summary (PDF) | [BUNYAN-Submission-Summary.pdf](BUNYAN-Submission-Summary.pdf) | ✅ |
| 6 | Presentation, full-slide 16:9, no notes on the slides (18 slides) | [BUNYAN-Final-Presentation.pdf](BUNYAN-Final-Presentation.pdf) | ✅ |
| 7 | Presentation (PowerPoint) | [BUNYAN-Final-Presentation.pptx](BUNYAN-Final-Presentation.pptx) | ⚠️ each slide is a full-size image with its notes in the notes pane; text is not editable in PowerPoint |
| 8 | Speaker notes, separate | [BUNYAN-Speaker-Notes.pdf](BUNYAN-Speaker-Notes.pdf) ([Markdown](BUNYAN-Speaker-Notes.md)) | ✅ |
| 9 | Architecture diagram | [BUNYAN-Architecture.svg](BUNYAN-Architecture.svg), [PNG](BUNYAN-Architecture.png), [Mermaid](BUNYAN-Architecture.mmd) | ✅ |
| 10 | AI workflow diagram | [BUNYAN-AI-Workflow.svg](BUNYAN-AI-Workflow.svg), [PNG](BUNYAN-AI-Workflow.png), [Mermaid](BUNYAN-AI-Workflow.mmd) | ✅ |
| 11 | README | [README.md](../../README.md) | ✅ |
| 12 | This checklist | BUNYAN-Requirements-Compliance-Checklist.md | ✅ |

## Known gaps (stated, not hidden)

1. No user study, model comparison or end-to-end timing study.
2. The public demo uses the mock analyst; real Claude evidence is five paid requests in four recorded runs.
3. The AI repair strategy was never run with a paid call.
4. `ci.yml` does not run the repair-loop, budget, protected-access, LLM-repair, homepage and
   integer-message test files; they pass when run by hand (TD §7.4).
5. Deployment and production facts come from the team's recorded notes; Railway's history is outside
   the repository.
