# BUNYAN AI (<bdi lang="ar">بُنيان</bdi>) · Presentation Notes

Short lines to say in our own words, one part for each of the five evaluation sections. Every number
here is documented in the [technical documentation](BUNYAN-TECHNICAL-DOCUMENTATION.md); we do not add
numbers of our own.

One thing to keep in mind for the whole talk: we always separate three things.

- **What runs on the live site now.**
- **What we tested with a real Claude model.**
- **What is in the code but switched off.**

---

## 1. The idea and the problem

> "If you have a simple idea, say a website to manage your shop's inventory, you need several skills
> to turn it into an app: requirements analysis, design, coding, testing and planning. Most students
> and small teams don't have all of those at once."

> "BUNYAN takes you through the same steps a small software team would, using five AI agents. You
> write your idea in Arabic or English, you review and approve the requirements, and then the app is
> built, tested and handed back to you, ready to preview and download."

Say the scope clearly: simple CRUD apps with one entity, so add, view, edit and delete. We don't build
mobile apps, payments or enterprise systems.

The users we aim at are students, entrepreneurs, non-technical people and teams that want a quick
prototype. And be honest about it: we did not run a formal user study.

## 2. How the system works (with the diagram)

> "The user only talks to our website. The website talks to one FastAPI server, every visitor gets
> their own guest identity, and nobody can see anyone else's projects."

> "The first agent is the Business Analyst. It turns the idea into clear requirements. The user
> reviews them, and nothing gets built until they approve."

> "After approval, the others run in order. The Architect designs the screens and fields, the
> Developer builds the app from a tested template, and the QA agent opens the app in a real browser
> and runs eight checks. If a check fails, the Developer can repair the app at most twice, and QA tests
> again after every real change. At the end, the Project Manager writes the plan and the risks from
> the actual results."

> "What you get is a safe preview and a ZIP file. All of this runs in one Docker image on Railway."

If they ask where the AI is: only in the Business Analyst, using Claude. The other agents follow fixed
rules, because design, code and tests have one right answer, so we compute them in code instead of
letting a model guess.

## 3. The technology and why we chose it

> "We used Python and FastAPI for the server, React for the website, Playwright to test the generated
> app in a real browser, Docker and Railway to deploy, and GitHub Actions so that every change is
> checked automatically."

The most important decision to talk about: every agent hands over a JSON file with a fixed shape, and
if something is wrong with it, it is rejected instead of being passed on to the next agent. That made
integration problems show up clearly, so we could fix them.

Things we changed after trying them:

- CrewAI was very heavy (about 150 packages), so we now call the Anthropic library directly.
- Instead of login accounts for the public demo, every visitor gets a guest session.
- A daily budget was not enough, so we added a $5 cap for the whole experiment.

And say it plainly: we did not compare different models; we used one model only.

## 4. Challenges and results

**Challenge one: getting five agents to understand each other.**

> "Each agent worked well on its own, but when we connected them, problems showed up. The website
> sent one field name and the server expected another, and the Architect couldn't read the way the
> real model wrote its validation messages. We fixed this with one integration branch and tests that
> use Claude's real outputs as they are. After that, an app built from real model output passed eight
> out of eight checks."

**Challenge two: the site is public and the AI costs money.**

> "We put protection at several levels: one request per analysis, ordinary visitors can never reach
> the paid model, and there is a cap for the whole experiment. Our real spending was about $1.29 for
> five requests in total."

**Numbers to mention:**

- Latest CI run on `main`: 700 Python tests passed, 56 of them in a real browser, and 27 out of 27 for
  the website.
- Three ideas (tasks in English, inventory in Arabic, appointment booking) all reached the end with
  eight out of eight.
- We broke an app on purpose, and the real tests caught the defect.
- The first Claude analysis took 96 seconds and cost about $0.27.

**Mistakes we learned from**, said with confidence:

- We had a CI pipeline that showed green but didn't test anything.
- Safari showed a visitor raw JSON instead of the site; we found the cause was the request limit on
  the homepage and fixed it.

**And our limits:**

- The public site uses the demo analyst.
- One entity per app.
- The AI repair exists but has not been tried with a paid request.

## 5. The team

> "BUNYAN is a team of six, and each of us has a clear part:"

- **Ghala Alshreef** founded and led the project, built the Business Analyst, connected all the
  agents, and handled deployment and security.
- **Naifah** built the Architect.
- **Yara** built the Developer and the app template.
- **Sara** built the QA agent and its eight checks.
- **Jood** built the website, the visual identity and the Project Manager agent.
- **Alanoud** built the server foundation and the API.

> "We used Claude Code as a coding tool; it is not a member of the team."

Links:

- GitHub: https://github.com/lolo67fa/bunyan-ai
- Live site: https://bunyan-production-dfa4e72b.up.railway.app

---

## Questions to expect

- **"Does the site really use Claude?"**
  - "Not on the public site, to keep costs under control. But we tested it with five paid requests, and one real
    output went through the whole pipeline with eight out of eight."
- **"Why don't all the agents use AI?"**
  - "Anything with one right answer we compute in code, so it is more accurate, cheaper and never
    guesses."
- **"What happens if a test fails?"**
  - "The Developer repairs at most twice and we test after every change, and the failure stays
    visible in the report."
- **"Can one visitor see another visitor's project?"**
  - "No, they get a 404, and that is tested."
