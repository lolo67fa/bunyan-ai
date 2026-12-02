# Blank preview for guests although QA passed 8/8: root cause and fix

**Reported on the live site:** project `452c5386-…` ("حجز المواعيد"). Every stage completed and QA
showed 8/8, but the preview showed only "BUNYAN AI", a tiny empty control and nothing else.
The affected project itself was not opened: it belongs to another guest's session, and the
investigation did not bypass guest isolation. The same failure was reproduced with a new project.

## Root cause

The preview is served with `Content-Security-Policy: sandbox …` (`backend/main.py`). This gives the
preview document an **opaque origin**, which is intended: the generated app cannot read the site's
cookies or storage or call the API.

A consequence that was missed: the document's **own** requests for `style.css` and `app.js` are now
cross-site requests. In guest mode, the visitor's identity is a `SameSite=Lax` cookie, which
browsers do not send with cross-site subresource requests. Only the first request, the frame or
tab navigation that loads `index.html`, carries it.

| Request | Guest cookie | Response |
|---|---|---|
| `…/preview/` (index.html) | sent | 200 |
| `…/preview/style.css` | **blocked** (`SchemefulSameSiteLax`) | 404 → `ERR_BLOCKED_BY_ORB` |
| `…/preview/app.js` | **blocked** (`SchemefulSameSiteLax`) | 404 → `ERR_BLOCKED_BY_ORB` |

*Measured in headless Microsoft Edge (Chromium) over the DevTools protocol, local backend in guest
mode, preview in a frame with the same `sandbox` attribute as `PreviewView.jsx`.*

Without the cookie, the owner check finds no owner and answers 404. The app then has no style and
no script. `index.html` is a static shell that the script fills in, so all that remains is the
"BUNYAN AI" eyebrow and the empty Add button: exactly the live symptom.

- **Was the generated app broken?** No. The same files render and work when served directly, and
  from the ZIP.
- **Was the preview broken?** Yes, for every guest-mode project, since guest mode replaced login
  mode. Login mode (HTTP Basic credentials) and `BUNYAN_AUTH=off` did not show it.

## Why QA reported 8/8

The 8 functional checks (`tests/e2e/specs/crud.spec.js`) are real Playwright checks in Chromium:
create, list, edit, delete, persistence after reload, refusal of incomplete input, empty state, and
visible error messages. They use `toBeVisible()`, so a broken app would fail them.

They do not test the preview. The QA Tester serves the generated files from its own plain static
server (`tests/e2e/lib/serve.js`), with no owner check, no guest cookie and no sandbox. It therefore
tested the app the user would have got, not the page the preview delivered. Nothing was mocked or
hard-coded. Console errors were not checked.

So **yes, a blank preview could pass 8/8**, and it did.

## The fix

**Preview delivery** (`backend/artifacts.py`, `backend/main.py`). `…/preview/` now returns one
self-contained document: the generated `index.html` with its own `style.css` and `app.js` placed
inside it. The CSP allows exactly that one inline script and one inline style **by their SHA-256
hashes**.

Nothing is weakened: the `sandbox` and its opaque origin stay, as do `default-src 'none'`,
`base-uri 'none'` and `form-action 'none'`. There is no `'unsafe-inline'`, no `allow-same-origin`,
and no change to the cookie.

- The code is unchanged. A closing tag inside it (`</script`, `</style`, `<!--`) is escaped so it
  cannot end the element early.
- The separate files are still served and still go into the ZIP unchanged.
- Old projects are fixed without regeneration: the document is built when it is requested.

**QA** (`backend/orchestrator/preview_check.py`, `tests/e2e/live/preview_render.mjs`). A new
**preview rendering check** runs after the functional checks, whenever the real QA runs. It renders
the preview document exactly as the backend serves it (same builder, same CSP) in the same
sandboxed frame, refuses every second request, and checks in Chromium that:

- the title, the Add button and the table headers are visible;
- the style is applied and the text is readable;
- the page fits the width;
- an empty form shows a visible error;
- a record can be created and deleted;
- there are no console errors and no failed requests.

The result is stored in `project.qa.preview` (`verified`, `failed` or `unavailable`) and in
`preview_check.json`. Screenshots are kept only on failure.

The 8 functional checks and the `test_report.json` contract are unchanged. The new check is
reported **next to** them.

**UI** (`frontend/src/lib/qa.js`, `TestsView.jsx`, `DeliveryView.jsx`). "Your app is ready" now
needs the functional checks **and** a verified preview:

| Result | What the UI shows |
|---|---|
| 8/8 with a failed preview | A failure: "فشل عرض المعاينة", with the reasons in the Tests view |
| 8/8 with no preview check (older projects, or the check could not run) | "لم يُتحقق من المعاينة" |

## Evidence

| | Before the fix | After the fix |
|---|---|---|
| Guest preview in the sandboxed frame | ![before](img/preview-guest-before.png) | ![after](img/preview-guest-after.png) |
| CI | Tests only, commit `3d12afa` (run 46925883960): 6 Python and 7 browser tests **failed** | With the fix, commit `ef0126b` (run 46930130767): **every step passed**, 16/16 preview tests, real QA 3/3 apps with a verified preview, frontend 30/30 |

The browser test's own words before the fix:

> `title_visible: app title is ""` · `add_button_usable: add button text "", size 16x6` ·
> `stylesheet_applied: 0 CSS rules, button radius 0px`

## Tests added

- `tests/test_preview_delivery.py`: the guest preview needs no second request; inline code is
  allowed by hash; the sandbox is unchanged; the preview is still private; the ZIP keeps the
  separate files; escaping and CRLF hashing.
- `tests/test_preview_browser.py` with `tests/e2e/live/preview_render.mjs`: the real backend in
  guest mode, real Chromium. Covers Arabic and English booking, Arabic inventory and English tasks;
  the preview frame, its own tab and phone width; and the downloaded ZIP opened standalone. Each
  run checks visible UI, readable text and CRUD.
- `tests/test_preview_check.py`: the rendering check is reported beside the 8 checks; a failure or
  a crash is never "verified".
- `tests/test_qa_pipeline.py`: the real QA run through the API now also requires a verified
  preview.

## Remaining risks

- The rendering check needs Node.js and Chromium, like the QA suite. Without them it reports
  `unavailable`, never success.
- The production site needs a new deployment for the fix to reach it (see the PR).
