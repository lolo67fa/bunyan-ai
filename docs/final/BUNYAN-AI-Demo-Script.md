# BUNYAN AI — Ready-to-Record Demo Script

**Status:** no demo video has been recorded. No video file or video link exists in the repository or in
the final report. This script is for recording one; after recording, add the real link to §5.2 of the
report and to the compliance checklist.

- **Length:** about 5 minutes
- **Site:** https://bunyan-production-dfa4e72b.up.railway.app (the live site, free mock analyst; no paid AI)
- **Format:** 1920×1080 screen recording, browser at 100 % zoom, voice-over in English
- **Before recording:** use a fresh private window, so you start as a new guest. Close other tabs and
  turn off notifications.

## Honesty rules for the recording

- Say that the public site uses the **deterministic mock Business Analyst**, not a live language model.
- Say that the Architect, Developer, QA Tester and Project Manager are **deterministic** (no language model).
- Show only what really happens on screen: no edited results, no mock screenshots.
- If a step fails during recording, keep it or re-record it; never cut it so that a failure looks like a pass.
- Do not switch on any paid AI setting.

## Shot list and narration

| # | Time | On screen (action) | Narration |
|---|---|---|---|
| 1 | 0:00–0:20 | Homepage of the live site | "This is BUNYAN AI, built by a six-member team at Tuwaiq Club, King Saud University. It turns an idea written in plain language into a tested web application, using a pipeline of five agents." |
| 2 | 0:20–0:45 | Click the main homepage button, **Start your project** (the interface labels are in Arabic). Type the idea: *I want an app to record student attendance in my class: add a student and mark them present or absent* | "I describe my idea in English. The interface is Arabic, and ideas can be in Arabic or English. On this public site the Business Analyst runs in a free, deterministic mock mode. A protected Claude mode exists, but it is switched off here." |
| 3 | 0:45–1:15 | Submit. The clarification questions appear | "The idea does not say which records to manage, so the Business Analyst asks blocking questions before it writes anything. Nothing is built yet." |
| 4 | 1:15–1:45 | Choose **Appointments** (the options are in English, like the idea); type *Student name, date, time, status* in the second answer; submit | "I answer the questions. The answers are saved, and the idea is analysed again." |
| 5 | 1:45–2:20 | Requirements review: overview, the entity and its fields, functional requirements | "Here are the requirements: the entity, its typed fields with validation rules, the user stories and the acceptance criteria. I can ask for changes. Nothing is designed or built until I approve." |
| 6 | 2:20–2:35 | Click **Approve requirements** (the purple button) | "I approve. Only now does the orchestrator start the other four agents." |
| 7 | 2:35–3:00 | Progress screen with the stages | "The Architect, Developer, QA Tester and Project Manager are deterministic code, with no language model. The Architect produces `architecture.json`, and the Developer fills a tested CRUD template." |
| 8 | 3:00–3:25 | Delivery screen: the app is ready | "QA opened the generated app in a real Chromium browser and ran eight fixed checks. A separate preview check then rendered the app exactly as I receive it." |
| 9 | 3:25–3:50 | **Tests** tab: 8 of 8 checks, preview verified | "Here is the real test report: eight of eight checks, and the preview is verified. If a check failed, the repair loop would restore the files from the approved contracts at most twice, and re-test only after a real change." |
| 10 | 3:50–4:05 | **Files** and **Plan** tabs | "These are the generated files, and the plan and risk report the Project Manager wrote from the real results." |
| 11 | 4:05–4:35 | **Preview** tab: add a record, then a second one; edit one; delete one | "The preview is the real generated app, in a sandboxed frame. I can add, edit, search and delete records." |
| 12 | 4:35–4:55 | Click **Download ZIP** (the purple ZIP button); open `app/index.html` from the extracted folder; add a record; reload the page | "The ZIP contains the app and all the project documents. The app runs from disk, and the data stays after a reload because it is kept in the browser's localStorage." |
| 13 | 4:55–5:10 | Back on the homepage, or the GitHub repository | "Limits: one entity per app, data in the browser only, and the public demo uses the mock analyst. The full report, the tests and the CI history are in the GitHub repository. Thank you." |

## After recording

1. Watch the whole recording once, and check that every result shown is real and readable.
2. Upload it where the team can share it, for example a GitHub release asset (under 2 GB), or a
   video platform set to *unlisted*.
3. Add the real link to §5.2 of `BUNYAN-AI-Final-Project-Report.md`, rebuild the PDF with
   `python docs/final/src/build_report.py`, and update the Demo video row of the compliance checklist.
