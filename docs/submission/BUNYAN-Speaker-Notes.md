# BUNYAN AI · Speaker Notes

Slide-by-slide script for the 18-slide presentation ([BUNYAN-Final-Presentation.pdf](BUNYAN-Final-Presentation.pdf)).
The notes are separate from the slides on purpose: the slides stay clean, and this script is for the speakers.

**How to use it.** Speak, do not read. Each note takes about 30 to 50 seconds, so the whole talk fits in
about 12 minutes. Numbers come from GitHub Actions run 44944833894 on `main` @ `03ea778` and the recorded
paid runs; the technical documentation §7 lists every source.

**Three words to use carefully.** *Mock* = the free, deterministic analyst used on the public demo.
*Real Claude* = a paid request, only in recorded GitHub Actions runs. *In code* = tested with a simulated
model, never with money.

## Part 1 · The idea

### Slide 1 · From an idea to a tested web app, with five AI agents

Hi everyone. We are the BUNYAN team. BUNYAN means "structure" or "building". In the next few minutes we will show how five AI agents take a simple idea and turn it into a tested web app, what works today, what we learned, and who built each part.

### Slide 2 · Turning an idea into an app takes five skills

If you have a simple idea, say a website to manage your shop's inventory, you need several skills to turn it into an app: requirements analysis, design, coding, testing and planning. Most students and small teams don't have all of those at once, and documentation and testing are usually the first things skipped.

### Slide 3 · Five agents work like a small software team

BUNYAN takes you through the same steps a small software team would, using five AI agents. You write your idea in Arabic or English, you review and approve the requirements, and then the app is built, tested and handed back to you, ready to preview and download.

### Slide 4 · Simple CRUD apps, and we say where we stop

Say the scope clearly: simple CRUD apps with one entity, so add, view, edit and delete. We don't build mobile apps, payments or enterprise systems. The users we aim at are students, entrepreneurs, non-technical people and teams that want a quick prototype. And be honest about it: we did not run a formal user study.

## Part 2 · How the system works

### Slide 5 · One website, one backend, five agents

The user only talks to our website. The website talks to one FastAPI server; every visitor gets their own guest identity, and nobody can see anyone else's projects. The first agent is the Business Analyst, which turns the idea into clear requirements. On the public demo it runs in mock mode; the gold dashed box is Claude, which is only reachable in a protected mode that is switched off on the demo. After approval, the orchestrator runs the other four agents in order. QA uses Playwright with a real Chromium browser. Every file is saved on a persistent volume, and the user gets a safe preview and a ZIP. All of this runs in one Docker image on Railway.

### Slide 6 · From idea to app, one status at a time

After approval, the others run in order. The Architect designs the screens and fields, the Developer builds the app from a tested template, and the QA agent opens the app in a real browser and runs eight checks. If a check fails, the Developer can repair the app at most twice, and QA tests again after every real change. If a repair changes nothing, we stop and don't claim a repair. At the end, the Project Manager writes the plan and the risks from the actual results.

### Slide 7 · Only one agent calls a language model

If they ask where the AI is: only in the Business Analyst, using Claude. The other agents follow fixed rules, because design, code and tests have one right answer, so we compute them in code instead of letting a model guess. On the public site the analyst runs in mock mode to keep costs under control; we tested the real model with five paid requests in four recorded runs. There is also an experimental AI repair, but it is switched off.

## Part 3 · Technology and decisions

### Slide 8 · What we used, and what it costs us

We used Python and FastAPI for the server, React for the website, Playwright to test the generated app in a real browser, Docker and Railway to deploy, and GitHub Actions so that every change is checked automatically. The most important decision: every agent hands over a JSON file with a fixed shape, and if something is wrong with it, it is rejected instead of being passed on. That made integration problems show up clearly, so we could fix them.

### Slide 9 · Things we tried, then changed

Things we changed after trying them. CrewAI was very heavy, about 150 packages, so we now call the Anthropic library directly. Instead of login accounts for the public demo, every visitor gets a guest session. A daily budget was not enough, so we added a $5 cap for the whole experiment. And five separate pull requests each worked alone but clashed together, so we integrated them on one branch. Say it plainly: we did not compare different models; we used one model only.

## Part 4 · Challenges, testing and results

### Slide 10 · Multi-agent integration

Each agent worked well on its own, but when we connected them, problems showed up. The website sent one field name and the server expected another, and the Architect couldn't read the way the real model wrote its validation messages. We fixed this with one integration branch and tests that use Claude's real outputs as they are. After that, an app built from real model output passed eight out of eight checks.

### Slide 11 · Reliable and secure AI operations

The second challenge was making the AI operations reliable and safe. QA runs in a real browser, and a report that does not match its checks is rejected. A repair only counts if it really changed files, and we test again after it. The site is public and the AI costs money, so we put protection at several levels: one request per analysis, ordinary visitors can never reach the paid model, and there is a cap for the whole experiment. Each request reserves its worst case of 72 cents before it is sent. Our real spending was about $1.29 for five requests in total.

### Slide 12 · What the tests show

Numbers to mention. Latest CI run on main: 700 Python tests passed, 56 of them in a real browser, and 27 out of 27 for the website. Three ideas, tasks in English, inventory in Arabic and appointment booking, all reached the end with eight out of eight. We broke an app on purpose, and the real tests caught the defect. The first Claude analysis took 96 seconds and cost about 27 cents.

### Slide 13 · Generating, testing and repairing apps

Our experiments, in two parts. First, generating and testing apps. Arabic and English ideas both reach the end with eight out of eight checks in a real browser; that runs on every CI build with the mock analyst, and we also took a real Claude output all the way to eight out of eight. Then we broke an app on purpose, and the real tests caught it. In Docker, a real-Claude app started at seven out of eight, the repair restored app.js, and the re-test passed eight out of eight. And guests cannot see each other's projects: they get a 404.

### Slide 14 · Cost safety, deployment, and one failure

The second part is about cost and operations. The five-dollar budget and the protected analyst are tested in code with a simulated model, so no money was spent, and both are switched off on the live site. Experiment G, keeping data across a Railway deployment, comes from our deployment records. H is a real failure: the first time we gave the Architect real Claude output, it could not map seven validation messages, then eight, and it crashed once. We fixed the mapping and added tests that use those exact outputs. Now it maps all of them, and the app passes eight out of eight.

### Slide 15 · Mistakes we learned from

Mistakes we learned from, said with confidence. We had a CI pipeline that showed green but didn't test anything. Safari showed a visitor raw JSON instead of the site; we found the cause was the request limit on the homepage and fixed it. The Architect crashed on a real model output, and we fixed it with a test that uses that exact output. And one paid run was refused by its own safety check, which is exactly what it was built to do.

### Slide 16 · Where we stand honestly

And our limits: the public site uses the demo analyst, there is one entity per app, and the AI repair exists but has not been tried with a paid request. We also found that some of our budget and repair tests pass when we run them but are not in CI yet. Next, we want to turn on the real analyst for one invited tester, add those tests to CI, and move toward one QA test per acceptance criterion.

## Part 5 · Team and links

### Slide 17 · Six members, each with a clear part

BUNYAN is a team of six, and each of us has a clear part. Ghala Alshreef founded and led the project, built the Business Analyst, connected all the agents, and handled deployment and security. Naifah built the Architect. Yara built the Developer and the app template. Sara built the QA agent and its eight checks. Jood built the website, the visual identity and the Project Manager agent. Alanoud built the server foundation and the API. We used Claude Code as a coding tool; it is not a member of the team.

### Slide 18 · Thank you

Thank you. Likely questions. Does the site really use Claude? Not on the public site, to keep costs under control, but we tested it with five paid requests, and one real output went through the whole pipeline with eight out of eight. Why don't all the agents use AI? Anything with one right answer we compute in code, so it is more accurate, cheaper and never guesses. What happens if a test fails? The Developer repairs at most twice and we test after every change, and the failure stays visible in the report. Can one visitor see another visitor's project? No, they get a 404, and that is tested.

## Likely evaluation questions

| Question | Accurate answer |
|---|---|
| Does the live site really use Claude? | Not for anonymous visitors: the public demo uses the mock analyst to keep cost under control. Real Claude ran in five paid requests in four recorded runs, and one real output went through the whole pipeline with QA 8/8. |
| Do all five agents use AI? | No. Only the Business Analyst can call a model. The Architect, Developer, QA and Project Manager follow fixed rules, because their outputs have one right answer. An AI repair strategy exists but is experimental and off. |
| What happens when a test fails? | The Developer repairs at most twice. A repair counts only if files really changed, and QA re-tests after each one. If QA still fails, the failure is reported, not hidden. |
| Can a visitor see someone else's project? | No. Every route checks the owner and returns 404 for anyone else; 18 guest-mode tests cover this, and the live site returns 404 for an unknown project. |
| How much did the AI cost? | About $1.29 in total for five requests, an estimate from logged token usage. A $5 lifetime cap reserves the worst case ($0.72) before each request; it is implemented and tested, and off in production. |
| What can it not build? | Apps with several linked record types, logins, payments, server databases, native mobile apps, ERP/CRM. The analyst flags these, and the Architect refuses multi-entity designs. |
| How do we know the test numbers are real? | They come from the GitHub Actions log of run 44944833894 on `main`: 700 Python tests, 56 of them in real Chromium, and React 27/27. The QA report is rejected if its summary disagrees with its checks. |
| Did you compare models or frameworks? | No. We used one model only. We did replace CrewAI with the direct Anthropic SDK because CrewAI needed about 150 packages. |
| What failed? | CI that ran no tests, an `idea`/`prompt` field mismatch, the Architect crashing on real Claude output, Safari showing raw JSON, a QA port clash in Docker. Each one was fixed and now has a test. |
| Who did what? | Ghala: project lead, Business Analyst, orchestrator, integration, deployment and security. Naifah: Architect. Yara: Developer. Sara: QA. Jood: frontend, identity and Project Manager. Alanoud: FastAPI foundation and first CI. Claude Code was a coding tool, not a team member. |

**Links.** Live demo: https://bunyan-production-dfa4e72b.up.railway.app · Code: https://github.com/lolo67fa/bunyan-ai
