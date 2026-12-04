// The clarification step through the real React UI and backend, in Chromium.
//
// Live bug (project 71a9b326, 2026-12-04): after answering the analyst's questions, the button
// stayed on "جاري الإرسال…" for ever. POST /answers had succeeded (200) and the answers were
// saved, but the mock analyst asked the same questions again, and the screen only released the
// button on failure.
//
//   BASE_URL=http://127.0.0.1:8000 SCENARIO=journey OUT=dir node tests/e2e/live/clarification.mjs
//
// SCENARIO:
//   journey   Arabic idea -> clarification -> a free answer (same questions come back: the button
//             is released, answers kept, the reason shown) -> a suggested type -> review ->
//             approve -> generated app
//   error     POST /answers answers 500: the button is released and an Arabic error is shown
//   timeout   POST /answers never answers: released after the client's 15 s timeout, with its message
//   double    two quick clicks send exactly one POST /answers
// Prints one JSON line; exits 1 when a check fails. Needs the backend serving the production
// frontend build (VITE_API_MODE=http, BUNYAN_FRONTEND_DIR) with the mock analyst; a default
// build talks to the frontend's own mock API and never reaches the backend.

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';

const BASE = (process.env.BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');
const SCENARIO = process.env.SCENARIO ?? 'journey';
const OUT = process.env.OUT ?? 'clarification-evidence';
const IDEA = 'أبغى تطبيق لتسجيل حضور الطلاب في الفصل، أضيف الطالب وأسجل حضوره وغيابه';
const SUBMIT_IDLE = 'إرسال الإجابات';

mkdirSync(OUT, { recursive: true });
const result = { scenario: SCENARIO, checks: {}, problems: [], console: [] };
const check = (name, ok, detail = '') => {
  result.checks[name] = ok ? 'passed' : 'failed';
  if (!ok) result.problems.push(`${name}: ${detail}`);
  return ok;
};

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
page.on('pageerror', (e) => result.console.push(`pageerror: ${e.message}`));
let answersPosts = 0;
page.on('request', (r) => { if (r.method() === 'POST' && r.url().endsWith('/answers')) answersPosts += 1; });

async function startProject() {
  await page.goto(`${BASE}/#/new`);
  await page.getByTestId('idea-input').fill(IDEA);
  await page.getByTestId('submit-idea').click();
  await page.getByTestId('clarification-form').waitFor({ timeout: 30_000 });
}

/** Free answers: "إجابة أخرى" + text for Q-1, text for Q-2. */
async function answerFreely() {
  const q1 = page.getByTestId('question-Q-1');
  await q1.locator('input[value="__other__"]').check();
  await q1.locator('textarea').fill('حضور الطلاب');
  await page.getByTestId('question-Q-2').locator('textarea').fill('اسم الطالب، الفصل، التاريخ، حاضر أو غائب');
}

const button = () => page.getByTestId('submit-answers');
async function released(ms) {
  try {
    await page.waitForFunction((label) => {
      const b = document.querySelector('[data-testid="submit-answers"]');
      return b && !b.disabled && b.textContent.trim() === label;
    }, SUBMIT_IDLE, { timeout: ms });
    return true;
  } catch {
    return false;
  }
}

try {
  await startProject();
  if (SCENARIO === 'journey') {
    await answerFreely();
    await button().click();
    check('button_released_after_success', await released(10_000), `button: "${(await button().textContent())?.trim()}"`);
    check('reason_shown', await page.getByTestId('still-unclear').isVisible().catch(() => false), 'no still-unclear notice');
    check('answers_kept', (await page.getByTestId('question-Q-2').locator('textarea').inputValue()).includes('اسم الطالب'),
      'the answer to Q-2 was lost');
    await page.screenshot({ path: join(OUT, 'journey-still-unclear.png') });
    // Now one of the analyst's own suggestions: the analysis completes.
    await page.getByTestId('question-Q-1').locator('input[value="المواعيد"]').check();
    await button().click();
    const approve = page.getByTestId('approve').first(); // one in the header, one after the review
    check('review_reached', await approve.waitFor({ timeout: 30_000 }).then(() => true).catch(() => false), 'no review screen');
    await page.screenshot({ path: join(OUT, 'journey-review.png') });
    await approve.click();
    const delivered = await page.getByTestId('delivery').waitFor({ timeout: 300_000 }).then(() => true).catch(() => false);
    check('app_generated', delivered, 'the run did not reach the delivery screen');
    if (delivered) await page.screenshot({ path: join(OUT, 'journey-delivery.png') });
    check('one_post_per_click', answersPosts === 2, `${answersPosts} POST /answers for 2 clicks`);
  } else if (SCENARIO === 'error') {
    await page.route('**/answers', (route) => route.fulfill({
      status: 500, contentType: 'application/json', body: JSON.stringify({ detail: 'تعذّر حفظ الإجابات الآن.' }),
    }));
    await answerFreely();
    await button().click();
    check('button_released_after_error', await released(10_000), `button: "${(await button().textContent())?.trim()}"`);
    const alert = page.getByTestId('clarification-form').getByRole('alert');
    check('arabic_error_shown', (await alert.textContent().catch(() => '')).includes('تعذّر حفظ الإجابات'), 'no visible error');
    check('answers_kept', (await page.getByTestId('question-Q-2').locator('textarea').inputValue()).includes('اسم الطالب'), 'lost');
    await page.screenshot({ path: join(OUT, 'error.png') });
  } else if (SCENARIO === 'timeout') {
    await page.route('**/answers', () => {}); // never answered
    await answerFreely();
    await button().click();
    check('loading_while_waiting', (await button().textContent()).includes('جاري الإرسال'), 'no loading state');
    check('button_released_after_timeout', await released(25_000), `button: "${(await button().textContent())?.trim()}"`);
    const alert = page.getByTestId('clarification-form').getByRole('alert');
    check('timeout_message_shown', (await alert.textContent().catch(() => '')).includes('15 ثانية'), 'no timeout message');
    await page.screenshot({ path: join(OUT, 'timeout.png') });
  } else if (SCENARIO === 'double') {
    await page.route('**/answers', async (route) => { await new Promise((r) => setTimeout(r, 800)); await route.continue(); });
    await answerFreely();
    await button().click();
    await button().click({ force: true }).catch(() => {});
    await released(10_000);
    check('one_post_for_two_clicks', answersPosts === 1, `${answersPosts} POST /answers`);
  }
  check('no_page_errors', result.console.length === 0, result.console.join(' | '));
} catch (e) {
  check('ran', false, e.message);
  await page.screenshot({ path: join(OUT, `${SCENARIO}-error.png`) }).catch(() => {});
} finally {
  await browser.close();
}

result.status = result.problems.length ? 'failed' : 'passed';
writeFileSync(join(OUT, `${SCENARIO}.json`), JSON.stringify(result, null, 2));
console.log(JSON.stringify(result));
process.exit(result.problems.length ? 1 : 0);
