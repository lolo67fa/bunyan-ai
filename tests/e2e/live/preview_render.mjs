// Does the generated app really render and work where the user sees it?
//
// Opens a running BUNYAN backend as a guest browser would: gets the guest cookie, creates a
// project, approves it, waits for the pipeline, then opens the preview
//   - "iframe": inside a frame with the same sandbox attribute as frontend/src/project/PreviewView.jsx
//   - "tab":    on its own, as "open in a new tab" does
//   - "file":   FILE_URL, the index.html of the downloaded ZIP, opened from disk
//   - "document": DOC_HTML, a preview page the pipeline built, served with DOC_POLICY (its CSP,
//               "ORIGIN" standing for this server) in the same sandboxed frame; every other
//               request is refused, as a sandboxed preview's cookieless requests are
//               (backend/orchestrator/preview_check.py)
// and checks what a person can see and do, in Chromium, at desktop or phone width.
// Prints one JSON result line and exits 1 when a check fails.
//
//   BASE_URL=http://127.0.0.1:8000 IDEA="..." MODE=iframe VIEWPORT=desktop OUT=dir \
//     node tests/e2e/live/preview_render.mjs
//
// The 8 functional QA checks serve the app from tests/e2e/lib/serve.js. That server has no
// owner check and no sandbox, so it can never see a preview that fails to load its files.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:8000';
const IDEA = process.env.IDEA ?? 'أبغى موقع بسيط لإدارة الحجوزات، أضيف حجز جديد، أشوف الحجوزات، أعدل الموعد وألغي الحجز.';
const MODE = process.env.MODE ?? 'iframe';
const VIEWPORT = process.env.VIEWPORT ?? 'desktop';
const OUT = process.env.OUT ?? 'preview-render';
const PROJECT_ID = process.env.PROJECT_ID; // reuse a project created by an earlier run
const FILE_URL = process.env.FILE_URL;
// requirements.json of the app, for valid form values (document and file modes; the API otherwise).
let requirements = process.env.REQUIREMENTS_JSON ? JSON.parse(readFileSync(process.env.REQUIREMENTS_JSON, 'utf8')) : null;
const { buildPlan, recordValues } = createRequire(import.meta.url)('../lib/requirements.js');
const SANDBOX = 'allow-scripts allow-forms allow-same-origin'; // PreviewView.jsx
const SIZES = { desktop: { width: 1280, height: 900 }, mobile: { width: 390, height: 844 } };

mkdirSync(OUT, { recursive: true });
const result = { mode: MODE, viewport: VIEWPORT, idea: IDEA, checks: {}, problems: [], console: [], failedRequests: [] };
const check = (name, ok, detail) => {
  result.checks[name] = ok ? 'passed' : 'failed';
  if (!ok) result.problems.push(`${name}: ${detail}`);
  return ok;
};

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: SIZES[VIEWPORT], isMobile: VIEWPORT === 'mobile', hasTouch: VIEWPORT === 'mobile' });
const page = await context.newPage();
// The browser asks for /favicon.ico on its own when the preview is a tab; that is not the app.
page.on('console', (m) => { if (m.type() === 'error' && !(m.location()?.url ?? '').endsWith('/favicon.ico')) result.console.push(m.text()); });
page.on('pageerror', (e) => result.console.push(`pageerror: ${e.message}`));
page.on('requestfailed', (r) => result.failedRequests.push(`${r.url()} ${r.failure()?.errorText}`));
page.on('response', (r) => {
  if (/\/(preview|app)\//.test(r.url()) && r.status() >= 400) result.failedRequests.push(`${r.url()} ${r.status()}`);
});
page.on('dialog', (d) => d.accept());

let server;
try {
  let app;
  if (MODE === 'file') {
    await page.goto(FILE_URL);
    app = page.mainFrame();
  } else if (MODE === 'document') {
    const html = readFileSync(process.env.DOC_HTML, 'utf8');
    server = createServer((req, res) => {
      const origin = `http://127.0.0.1:${server.address().port}`;
      if (req.url === '/') {
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end('<!doctype html><body style="margin:0"></body>');
      } else if (req.url === '/app/') {
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'X-Content-Type-Options': 'nosniff',
          'Content-Security-Policy': process.env.DOC_POLICY.replaceAll('ORIGIN', origin) }).end(html);
      } else {
        res.writeHead(404).end(); // what a sandboxed preview gets for a request without the cookie
      }
    });
    await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.evaluate((sb) => {
      document.body.innerHTML = `<iframe id="preview" sandbox="${sb}" src="/app/" style="width:100vw;height:100vh;border:0"></iframe>`;
    }, SANDBOX);
    app = await (await page.waitForSelector('#preview')).contentFrame();
  } else {
    await page.goto(`${BASE}/health`); // same origin as the site, like the React app
    const id = PROJECT_ID ?? await page.evaluate(async (idea) => {
      const json = (r) => r.json();
      let p = await fetch('/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: idea }) }).then(json);
      const pid = p.project_id;
      for (let i = 0; i < 60 && p.status === 'analyzing'; i++) { await new Promise((s) => setTimeout(s, 500)); p = await fetch(`/projects/${pid}`).then(json); }
      if (p.status !== 'awaiting_approval') throw new Error(`analysis ended as ${p.status}`);
      await fetch(`/projects/${pid}/approve`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved: true }) });
      for (let i = 0; i < 600; i++) {
        await new Promise((s) => setTimeout(s, 500)); p = await fetch(`/projects/${pid}`).then(json);
        if (['completed', 'failed'].includes(p.status)) break;
      }
      if (p.status !== 'completed') throw new Error(`pipeline ended as ${p.status}: ${JSON.stringify(p.error)}`);
      return pid;
    }, IDEA);
    result.project_id = id;
    requirements ??= await page.evaluate(async (pid) => (await fetch(`/projects/${pid}`).then((r) => r.json())).requirements, id);
    const src = `/projects/${id}/preview/`;
    if (MODE === 'tab') {
      await page.goto(BASE + src);
      app = page.mainFrame();
    } else {
      await page.evaluate(([s, sb]) => {
        document.body.style.margin = '0';
        document.body.innerHTML = `<iframe id="preview" sandbox="${sb}" src="${s}" style="width:100vw;height:100vh;border:0"></iframe>`;
      }, [src, SANDBOX]);
      const handle = await page.waitForSelector('#preview');
      app = await handle.contentFrame();
    }
  }
  await app.waitForLoadState('load');
  await page.waitForTimeout(500);

  // 1. Something meaningful is visible: the app's own title, its main action, the records table.
  const title = app.locator('#app-title');
  const titleText = ((await title.textContent().catch(() => '')) ?? '').trim();
  check('title_visible', titleText.length > 0 && await title.isVisible(), `app title is "${titleText}"`);
  const add = app.getByTestId('btn-add');
  const addText = ((await add.textContent().catch(() => '')) ?? '').trim();
  const addBox = await add.boundingBox().catch(() => null);
  check('add_button_usable', addText.length > 0 && await add.isVisible() && addBox && addBox.width >= 40 && addBox.height >= 24,
    `add button text "${addText}", size ${addBox ? `${Math.round(addBox.width)}x${Math.round(addBox.height)}` : 'none'}`);
  const headers = app.locator('[data-testid="records-table"] th');
  const headerCount = await headers.count();
  check('table_headers_visible', headerCount >= 2 && await headers.first().isVisible(), `${headerCount} column headers`);

  // 2. The app's stylesheet is applied, and its text can be read against its background.
  const look = await app.evaluate(() => {
    const rgb = (c) => (c.match(/[\d.]+/g) || []).map(Number);
    const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length === 3 || (c.length === 4 && c[3] > 0)) return c; } return [255, 255, 255]; };
    const contrast = (el) => { if (!el) return 0; const a = lum(rgb(getComputedStyle(el).color)), b = lum(bgOf(el)); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
    const rules = [...document.styleSheets].reduce((n, s) => { try { return n + s.cssRules.length; } catch { return n; } }, 0);
    const btn = document.querySelector('[data-testid="btn-add"]');
    return { rules, radius: btn ? getComputedStyle(btn).borderTopLeftRadius : '0px',
      titleContrast: contrast(document.querySelector('#app-title')), buttonContrast: contrast(btn),
      dir: document.documentElement.dir, overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth };
  });
  result.look = look;
  // An unstyled button has no rounded corners; the app's style.css gives it 9px. (CSS rules cannot be
  // counted on file://, so the computed style is the evidence.)
  check('stylesheet_applied', look.radius !== '0px', `${look.rules} CSS rules readable, button radius ${look.radius}`);
  check('text_readable', look.titleContrast >= 3 && look.buttonContrast >= 3,
    `contrast title ${look.titleContrast.toFixed(2)}, button ${look.buttonContrast.toFixed(2)}`);
  check('fits_the_width', look.overflow <= 2, `page is ${look.overflow}px wider than the viewport`);
  await page.screenshot({ path: join(OUT, `${MODE}-${VIEWPORT}-list.png`) });

  // 3. It works: open the form, refuse empty input, create a record, see it, delete it.
  await add.click();
  const form = app.locator('#record-form');
  check('form_visible', await form.isVisible() && await app.locator('#record-form label').first().isVisible(), 'form or its labels are not visible');
  await app.getByTestId('btn-save').click();
  check('validation_message_visible', await app.locator('#record-form .error:not([hidden])').first().isVisible().catch(() => false),
    'saving an empty form showed no visible error');
  if (requirements?.entities?.length === 1) {
    // The same valid values the 8 functional checks use (tests/e2e/lib/requirements.js).
    const values = recordValues(buildPlan(requirements.entities[0]), 'Preview 1');
    result.filled_from = 'requirements';
    for (const [name, value] of Object.entries(values)) {
      const input = app.getByTestId(`input-${name}`);
      const tag = await input.evaluate((e) => e.tagName.toLowerCase());
      const type = (await input.getAttribute('type')) || '';
      if (tag === 'select') await input.selectOption(String(value));
      else if (type === 'checkbox') await input.setChecked(Boolean(value));
      else await input.fill(String(value));
    }
  } else {
    result.filled_from = 'form'; // no requirements.json: plausible values by input type
    const controls = app.locator('#record-form input, #record-form select, #record-form textarea');
    for (let i = 0; i < await controls.count(); i++) {
      const c = controls.nth(i);
      const tag = await c.evaluate((e) => e.tagName.toLowerCase());
      const type = (await c.getAttribute('type')) ?? 'text';
      if (tag === 'select') {
        const values = await c.locator('option').evaluateAll((os) => os.map((o) => o.value).filter(Boolean));
        if (values.length) await c.selectOption(values[0]);
      } else if (type === 'checkbox') await c.check();
      else if (type === 'date') await c.fill('2026-12-20');
      else if (type === 'time') await c.fill('10:30');
      else if (type === 'datetime-local') await c.fill('2026-12-20T10:30');
      else if (type === 'number') await c.fill(String(Number((await c.getAttribute('min')) ?? 1) || 1));
      else if (type === 'email') await c.fill('test@example.com');
      else if (type === 'tel') await c.fill('0501234567');
      else if (type === 'url') await c.fill('https://example.com');
      else await c.fill(tag === 'textarea' ? 'ملاحظة تجريبية' : 'سارة أحمد');
    }
  }
  await app.getByTestId('btn-save').click();
  const rows = app.getByTestId('record-row');
  await rows.first().waitFor({ state: 'visible', timeout: 4000 }).catch(() => {});
  check('created_record_visible', await rows.count() === 1 && await rows.first().isVisible(), `${await rows.count()} rows after saving`);
  await page.screenshot({ path: join(OUT, `${MODE}-${VIEWPORT}-created.png`) });
  if (await rows.count() === 1) {
    await rows.first().getByTestId('btn-delete').click();
    await app.getByTestId('btn-confirm-delete').click().catch(() => {});
    await page.waitForTimeout(300);
    check('record_deleted', await rows.count() === 0, `${await rows.count()} rows after deleting`);
  }
  check('no_console_errors', result.console.length === 0, result.console.join(' | '));
  check('no_failed_requests', result.failedRequests.length === 0, result.failedRequests.join(' | '));
} catch (e) {
  check('ran', false, e.message);
  await page.screenshot({ path: join(OUT, `${MODE}-${VIEWPORT}-error.png`) }).catch(() => {});
} finally {
  await browser.close();
  server?.close();
}

result.status = result.problems.length ? 'failed' : 'passed';
writeFileSync(join(OUT, `${MODE}-${VIEWPORT}.json`), JSON.stringify(result, null, 2));
console.log(JSON.stringify(result));
process.exit(result.problems.length ? 1 : 0);
