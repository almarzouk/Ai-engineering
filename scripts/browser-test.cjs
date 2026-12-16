const assert = require('node:assert/strict');
const { chromium } = require('playwright');

// Drives the single-page academy (index.html) on a phone-sized viewport.
async function test() {
  const browser = await chromium.launch({ executablePath: process.env.ACADEMY_BROWSER });
  try {
    const base = (process.env.ACADEMY_URL || 'http://127.0.0.1:8127').replace(/\/$/, '') + '/';
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => dialog.accept());
    const open = async route => {
      await page.evaluate(target => { location.hash = target; }, route);
      await page.waitForFunction(target => location.hash === target && document.querySelector('main .page'), route);
    };
    assert((await page.goto(base)).ok());
    const data = await page.evaluate(() => JSON.parse(document.querySelector('#academy-data').textContent));
    const routes = ['#/', '#/roadmap', '#/projects', '#/playground', '#/dashboard', '#/review', '#/bookmarks', '#/notes',
      '#/glossary', '#/interview', '#/practices', '#/resources', '#/settings']
      .concat(data.stages.map(item => '#/stage/' + item.id), data.lessons.map(item => '#/lesson/' + item.id),
        data.projects.map(item => '#/project/' + item.id));
    for (const route of routes) {
      await open(route);
      assert.equal(await page.getByRole('heading', { name: 'الصفحة غير موجودة' }).count(), 0, route);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'horizontal overflow: ' + route);
    }
    await open('#/missing');
    await page.getByRole('heading', { name: 'الصفحة غير موجودة' }).waitFor();

    await page.evaluate(() => { localStorage.clear(); });
    await page.goto(base + '#/lesson/' + data.lessons[0].id);
    await page.reload();
    await page.getByRole('heading', { name: 'متابعة الدرس' }).waitFor();
    await page.locator('#theme').click();
    const theme = await page.locator('html').getAttribute('data-theme');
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
    assert.match(await page.locator('#score').textContent(), /100٪/);
    assert.equal(await page.locator('.option.is-right').count(), data.lessons[0].quiz.length);

    await page.reload();
    await page.locator('#note').waitFor();
    assert.equal(await page.locator('#note').inputValue(), '<img src=x>');
    assert.equal(await page.locator('#lesson-status').inputValue(), 'completed');
    assert.equal(await page.locator('html').getAttribute('data-theme'), theme);

    await page.keyboard.press('Control+k');
    await page.locator('#query').fill('total_cents');
    await page.locator('#search-kind').selectOption('الأكواد');
    await page.locator('#results mark').first().waitFor();
    await page.keyboard.press('Escape');

    await open('#/settings');
    const download = page.waitForEvent('download');
    await page.locator('#export').click();
    const backup = await (await download).path();
    await page.locator('#reset').click();
    await open('#/bookmarks');
    assert.equal(await page.locator('main .row').count(), 0);
    await open('#/settings');
    await page.locator('#import').setInputFiles(backup);
    await page.waitForFunction(expected => document.documentElement.dataset.theme === expected, theme);
    await open('#/bookmarks');
    await page.locator('main').getByText(data.lessons[0].title).waitFor();
    await open('#/notes');
    await page.locator('main').getByText('<img src=x>', { exact: true }).waitFor();

    await open('#/lesson/functions');
    const solution = page.getByText('حل التمرين', { exact: true }).first();
    assert.equal(await solution.locator('..').getAttribute('open'), null);
    await solution.click();
    assert.equal(await solution.locator('..').locator('p').isVisible(), true);

    await open('#/lesson/python-modules-packages');
    await page.getByRole('button', { name: 'invoice_tools/totals.py' }).click();
    assert.match(await page.locator('#file-body').textContent(), /def total_cents/);
    const saved = page.waitForEvent('download');
    await page.locator('#file-save').click();
    assert.equal((await saved).suggestedFilename(), 'totals.py');
    assert.deepEqual(errors, []);
    console.log(`${routes.length} routes, mobile layout, search, theme, progress, quiz, notes, bookmarks, review scheduling, file viewer and backup passed`);
  } finally {
    await browser.close();
  }
}

test().catch(error => { console.error(error); process.exitCode = 1; });
