const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function test() {
  const browser = await chromium.launch({ executablePath: process.env.ACADEMY_BROWSER });
  try {
    const base = process.env.ACADEMY_URL || 'http://127.0.0.1:8127';
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => dialog.accept());
    const data = await (await page.request.get(base + '/data/curriculum.json')).json();
    const publicPages = ['index', 'dashboard', 'roadmap', 'projects', 'glossary', 'resources',
      'playground', 'interview', 'best-practices', 'settings', 'bookmarks', 'notes', 'assessments'];
    const routes = publicPages.map(name => name + '.html')
      .concat([...data.stages, ...data.lessons, ...data.projects].map(item => item.url));
    for (const route of routes) {
      const result = await page.goto(base + '/' + route);
      assert(result.ok(), route);
      await page.locator('#nav a[aria-current], #nav .nested').first().waitFor({ state: 'attached' });
      assert.equal(await page.getByText('تعذّر تحميل الأكاديمية').count(), 0, route);
    }
    await page.goto(base + '/' + data.lessons[0].url);
    await page.getByRole('heading', { name: 'متابعة الدرس' }).waitFor();
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.getByRole('button', { name: 'المظهر الداكن' }).click();
    await page.getByRole('button', { name: 'إكمال الدرس' }).click();
    await page.locator('#bookmark').check();
    await page.locator('#note').fill('<img src=x>');
    await page.locator('#save-note').click();
    await page.locator('#confidence').selectOption('2');
    assert.match(await page.locator('#due-date').textContent(), /المراجعة التالية/);
    for (const [index, question] of data.lessons[0].quiz.entries()) {
      await page.locator(`[name=q${index}][value="${question.good}"]`).check();
    }
    await page.getByRole('button', { name: 'احسب النتيجة' }).click();
    assert.match(await page.locator('#score').textContent(), /النتيجة/);
    await page.reload();
    await page.locator('#note').waitFor();
    assert.equal(await page.locator('#note').inputValue(), '<img src=x>');
    assert.equal(await page.locator('#lesson-status').inputValue(), 'completed');
    assert.equal(await page.locator('html').getAttribute('data-theme'), 'dark');
    await page.keyboard.press('Control+k');
    await page.locator('#query').fill('total_cents');
    await page.locator('#search-kind').selectOption('الأكواد');
    await page.locator('#results mark').first().waitFor();
    await page.keyboard.press('Escape');
    await page.goto(base + '/settings.html');
    const download = page.waitForEvent('download');
    await page.locator('#export').click();
    const backup = await (await download).path();
    await page.locator('#reset').click();
    await page.locator('#export').waitFor();
    await page.locator('#import').setInputFiles(backup);
    await page.locator('#export').waitFor();
    await page.waitForFunction(() => document.documentElement.dataset.theme === 'dark');
    await page.goto(base + '/bookmarks.html');
    await page.locator('main').getByRole('link', { name: data.lessons[0].title }).waitFor();
    await page.goto(base + '/notes.html');
    await page.locator('main').getByText('<img src=x>', { exact: true }).waitFor();
    await page.goto(base + '/curriculum/01-python/functions.html');
    const exerciseSolution = page.getByText('حل التمرين', { exact: true }).first();
    await exerciseSolution.waitFor();
    assert.equal(await exerciseSolution.locator('..').getAttribute('open'), null);
    await exerciseSolution.click();
    assert.equal(await exerciseSolution.locator('..').locator('p').isVisible(), true);
    for (const [index, answer] of ['None', '0', 'الخصم Keyword-only'].entries()) {
      await page.locator(`[name=q${index}][value="${answer}"]`).check();
    }
    await page.getByRole('button', { name: 'احسب النتيجة' }).click();
    assert.match(await page.locator('#score').textContent(), /100٪/);
    assert.match(await page.locator('#score').textContent(), /قيمة الاستدعاء الافتراضية/);
    await page.goto(base + '/curriculum/01-python/python-modules-packages.html');
    const companion = page.getByRole('link', { name: 'invoice_tools/totals.py' });
    await companion.waitFor();
    const response = await page.request.get(new URL(await companion.getAttribute('href'), page.url()).href);
    assert(response.ok());
    assert.match(await response.text(), /def total_cents/);
    assert.deepEqual(errors, []);
    console.log(`${routes.length} pages, mobile layout, search, theme, progress, quiz, notes, bookmarks, review scheduling and backup passed`);
  } finally {
    await browser.close();
  }
}

test().catch(error => { console.error(error); process.exitCode = 1; });
