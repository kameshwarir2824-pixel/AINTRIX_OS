const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const base = process.env.AINTRIX_WORKFLOW_URL || 'http://127.0.0.1:18088';
const secretDir = path.join(process.env.LOCALAPPDATA, 'AINTRIX', 'phase2');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1400, height: 900 } });
  const page = await ctx.newPage();
  const pwd = fs.readFileSync(path.join(secretDir, 'workflow-admin'), 'utf8').trim();
  await page.request.post(base + '/api/method/login', { form: { usr: 'Administrator', pwd } });

  // 1. Visit aintrix-home
  await page.goto(base + '/desk/aintrix-home', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);
  await page.screenshot({ path: 'docs/engineering/preview_header_and_inputs.png', fullPage: false });
  console.log('Saved docs/engineering/preview_header_and_inputs.png');

  // Focus on the Company input to show glowing selected box animation
  const companyInput = page.locator('input[data-fieldname="company"]');
  if (await companyInput.count() > 0) {
    await companyInput.first().focus();
    await page.waitForTimeout(600);
    await page.screenshot({ path: 'docs/engineering/preview_input_focus_glow.png', fullPage: false });
    console.log('Saved docs/engineering/preview_input_focus_glow.png');
  }

  // 2. Visit aintrix-search
  await page.goto(base + '/desk/aintrix-search', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  const searchInput = page.locator('input[data-fieldname="text"]');
  if (await searchInput.count() > 0) {
    await searchInput.first().focus();
    await searchInput.first().fill('Holdings');
    await page.waitForTimeout(1000);
  }
  await page.screenshot({ path: 'docs/engineering/preview_search_page_enhanced.png', fullPage: false });
  console.log('Saved docs/engineering/preview_search_page_enhanced.png');

  // 3. Visit aintrix-accounting
  await page.goto(base + '/desk/aintrix-accounting', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'docs/engineering/preview_accounting_inputs.png', fullPage: false });
  console.log('Saved docs/engineering/preview_accounting_inputs.png');

  await browser.close();
  console.log('All screenshots captured successfully.');
})();
