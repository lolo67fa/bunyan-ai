# Clarification answers left the button on "جاري الإرسال…": root cause and fix

**Reported on the live site (2026-12-04):** project `71a9b326-…`, an Arabic student-attendance idea.
After the required questions were answered and submitted, the button stayed on "جاري الإرسال…" and
nothing moved on. The project belongs to another guest's session, so it was not opened. The Railway
logs and a new test project were enough.

## What the backend did (production logs)

```
Business Analyst: project 71a9b326-…, mode mock, kind initial, verdict needs_clarification
POST /projects/71a9b326-…/answers  200 OK
Business Analyst: project 71a9b326-…, mode mock, kind answers, verdict needs_clarification
GET  /projects/71a9b326-…  200 OK   (repeated: the page kept polling)
```

**The answers were received, saved** (`project.answers`, merged with earlier rounds) **and
analysed.** The request was not pending, failing or timing out. The analysis returned
`needs_clarification` again. The free mock analyst only recognises the record types it suggests
in its first question (tasks, products / inventory, appointments). A free answer such as
"حضور الطلاب" leads it to ask the same questions again. The project correctly stayed in
`awaiting_clarification`.

## Root cause (frontend)

`ClarificationView.onSubmit` set `sending = true` and released it **only in the `catch` branch**.
On success it called `onDone(p)` and relied on the screen being replaced.

When the project came back still in clarification, `ProjectPage` rendered the **same**
`ClarificationView`. `sending` stayed `true`, so the button stayed disabled on "جاري الإرسال…" for
ever, and nothing explained why.

Other possibilities that were checked:

- **Timeouts:** the HTTP client already aborts after 15 s and the failure path releases the button.
- **Cookies and CSRF:** the guest cookie was sent (200).
- **Duplicate work and validation:** a submission outside `awaiting_clarification` is refused
  with 409, so repeated submissions cannot corrupt the state.

## Fix

- `ClarificationView.jsx`:
  - the loading state is released in `finally` (success, failure, timeout);
  - one submission at a time;
  - the toast says when the analyst still needs clarification;
  - 409 and 422 get Arabic messages (the backend's are English);
  - the answers stay in the form.
- `lib/analysis.js`: a notice after an answers round that still needs clarification: "حُفظت
  إجاباتك…". It is honest about the mock analyst: pick one of the suggested types, or edit the idea.
- `RequirementsView.jsx`: the approve and request-changes buttons release their state the same way.

## A second finding: unpinned server dependencies

CI broke on 2026-12-04, before this fix ran. `fastapi 0.165.1` and `opentelemetry-api 1.46.0`
(released that day) failed every request with `TypeError: get_logger() takes 1 positional
argument`. This happened in the tests and in the built image, whose `/health` returned 500.

The Dockerfile installed `fastapi>=0.110,<1`, so **any rebuild of production would have broken
the site**. The new health check would have kept such a deployment from taking traffic.

`backend/requirements-server.txt` now pins the last green set (`fastapi 0.165.0`,
`opentelemetry-api 1.45.3`, …). CI and the Dockerfile both use it.

## Tests

- `tests/test_clarification_browser.py` + `tests/e2e/live/clarification.mjs` run the real React
  UI and backend in Chromium, with the production build, guest mode and the mock analyst:
  - **journey:** an Arabic idea → clarification → a free answer (the same questions come back:
    the button is released, the answers are kept, the reason is shown) → a suggested type →
    review → approve → generated app;
  - **error:** a 500 from the server;
  - **timeout:** no answer at all; the button is released after 15 s, with the message;
  - **double click:** exactly one `POST /answers`.

  Before the fix the journey failed in CI, with exactly the live symptom: `button: "جاري الإرسال…"`
  (run 47407764558). After the fix, all 4 scenarios pass (run 47409302714).
- `frontend/tests/analysis.test.mjs`: the new notice and the Arabic error messages (33/33).
