# BUNYAN AI — Final Submission: Requirements Compliance Checklist

Deliverable: [BUNYAN-AI-Final-Project-Report.pdf](BUNYAN-AI-Final-Project-Report.pdf) (26 pages, A4; the two diagrams, the experiments table and the team table are on landscape pages so that every label and cell stays readable). Project status in the report was verified on 2026-12-09.
Editable source: [BUNYAN-AI-Final-Project-Report.md](BUNYAN-AI-Final-Project-Report.md), built with
[`src/build_report.py`](src/build_report.py); the diagrams come from [`src/diagrams.py`](src/diagrams.py).

Status key: **Done** = present in the PDF and checked page by page; **Not included** = deliberately left out.

## 1. Project Overview and PRD

| Requirement | Status | Where in the PDF |
|---|---|---|
| Project name, identity and executive summary | Done | §1.1 |
| Problem statement | Done | §1.2 |
| Proposed solution (idea → application steps) | Done | §1.3 |
| Objectives with their real status | Done | §1.4 |
| Target users (no user study claimed) | Done | §1.5 |
| Scope and out-of-scope items | Done | §1.6 |
| Features with their real state (Live / Implemented, off / Experimental / Pending PR) | Done | §1.7 |
| Functional requirements (FR-01 … FR-16) | Done | §1.8 |
| Non-functional requirements (NFR-01 … NFR-10) | Done | §1.9 |
| User stories and acceptance criteria | Done | §1.10 |
| User journey with real screenshots from the live site | Done | §1.11, Figures 1.1–1.13 |
| Current implementation and known limitations | Done | §1.12 |

## 2. System Architecture and AI Workflow

| Requirement | Status | Where |
|---|---|---|
| Diagram A: system architecture, with explanation | Done | §2.1 (Figure 2.1 on a full landscape page, "In plain words", component table) |
| Diagram B: AI workflow including clarification, approval, repair and failure paths, with explanation | Done | §2.2 (Figure 2.2 on a full landscape page, step list, state table) |
| Where a language model is used and where it is not | Done | §2.3 |

## 3. Tech Stack and Engineering Decisions

| Requirement | Status | Where |
|---|---|---|
| Technologies with role, reason, benefits and alternatives actually evaluated | Done | §3.1 (no alternative listed where none was evaluated) |
| Key engineering decisions with reasons | Done | §3.2 |
| Approaches the team changed, with evidence | Done | §3.3 |

## 4. Challenges, Testing and Results

| Requirement | Status | Where |
|---|---|---|
| Two major challenges (problem, investigation, root cause, solution, verification, lesson) | Done | §4.1 blank preview; §4.2 safe releases |
| Other challenges | Done | §4.3 |
| Testing methodology | Done | §4.4 |
| Automated results from a real CI run | Done | §4.5 (run 47084343615 on `main`: 732 Python tests, React 30/30, Docker image 12/12) |
| Experiments table, 8–12+ real experiments | Done | §4.6: 15 experiments (E01–E15), each with type, evidence and failures shown as failures |
| Results summary, including what was not proven | Done | §4.7 |

## 5. Team Contributions and Project Links

| Requirement | Status | Where |
|---|---|---|
| Six members, roles and contributions verified from commits, PRs and `docs/team-roles.md` | Done | §5.1 |
| Project links (repository, live platform, README, docs, CI) | Done | §5.2, Appendix A |
| Important pull requests | Done | §5.3 |

## Design and presentation

| Requirement | Status |
|---|---|
| Purple and white Bunyan identity; a cover modelled on the live site's homepage (night-time Riyadh photo from the site, same palette); contents with page numbers | Done |
| The cover separates the one language-model step (Business Analyst, off on the public site) from the four deterministic agents | Done |
| Page numbers on every page after the cover | Done |
| Clickable links (35 internal contents links, external links to GitHub, CI runs and the live site) | Done; every external link checked on 2026-12-09 |
| Screenshots from real platform interactions (mock mode, no paid AI); the idea matches the generated app (an idea to organise work → Task Manager) | Done; [capture log](img/screens/capture-log.json), also linked from the PDF by commit so it opens before and after merge. The platform interface itself is Arabic-only (English "coming soon"), so its menus appear in Arabic |
| Appendix (evidence index) | Done |
| Every page inspected visually | Done |

## Demo video

| Requirement | Status |
|---|---|
| Demo video | **Linked; content not verified.** [Google Drive](https://drive.google.com/file/d/1SSKTCSMvHQsBlkDPmS0P_UUBFXyvuWCb/view?usp=drivesdk), provided by the team lead; linked on the cover, in §5.2 and in Appendix A. **Access:** opens without a Google sign-in (checked 2026-12-09), so external reviewers can reach it. **Content:** playback failed in the automated browser check ("an unexpected error occurred"), so it was **not confirmed** that the video shows the full live journey. A team member should play it once in a normal browser before submission. The recording script is in [BUNYAN-AI-Demo-Script.md](BUNYAN-AI-Demo-Script.md). |

## Honesty checks

- Mock-mode results are labelled as mock; the five paid Claude requests (E06) are reported separately, with their CI runs.
- No user study, model comparison or performance benchmark is claimed (§1.5, §3.3, §4.7).
- PR #30 (the clarification fix and the exact server versions) is labelled **pending** everywhere: verified in CI, not merged and not deployed. Deployed fixes (PR #27, PR #28) are labelled separately (§1.12, §4.2, §4.7).
- The report states that the platform interface is Arabic-only, while ideas, requirements and generated apps support Arabic and English (§1.1, NFR-07, §1.11).
- No application logic, agent behaviour, infrastructure, environment variables or Railway settings were changed for this submission.

## Known gaps

- Links to files added by this PR (`diagrams.py`, the capture log) point to the exact commit, so they open now and after merge.
- The README link to the final PDF is in this PR; it appears on `main` once the PR is merged.
- **Open:** the demo video's content has not been confirmed (see above).
- The report text is English throughout; only the platform's own menus in the screenshots are Arabic.
