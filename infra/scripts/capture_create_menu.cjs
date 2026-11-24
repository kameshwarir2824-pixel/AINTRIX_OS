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

  // 1. Visit aintrix-home and click "+ Create" in top header
  await page.goto(base + '/desk/aintrix-home', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);
  const createBtn = page.locator('.aurora-create-trigger');
  if (await createBtn.count() > 0) {
    await createBtn.first().click();
    await page.waitForTimeout(600);
    await page.screenshot({ path: 'docs/engineering/preview_create_menu.png', fullPage: false });
    console.log('Saved docs/engineering/preview_create_menu.png');
  }

  // 2. Visit aintrix-organization
  await page.goto(base + '/desk/aintrix-organization', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'docs/engineering/preview_org_creation_buttons.png', fullPage: false });
  console.log('Saved docs/engineering/preview_org_creation_buttons.png');

  await browser.close();
  console.log('Verification screenshots captured.');
})();
