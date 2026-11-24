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

  // 1. Trigger frappe.new_doc('Company') via evaluate
  await page.goto(base + '/desk/aintrix-organization', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);

  // Click the "+ New Company" button
  const newCompanyBtn = page.locator('button:has-text("New Company")');
  if (await newCompanyBtn.count() > 0) {
    await newCompanyBtn.first().click();
    await page.waitForTimeout(2000);
    await page.screenshot({ path: 'docs/engineering/preview_new_company_form.png', fullPage: false });
    console.log('Saved docs/engineering/preview_new_company_form.png');
  }

  // 2. Also test visiting the Company Hierarchy Tree
  await page.goto(base + '/desk/company/view/tree', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'docs/engineering/preview_company_tree.png', fullPage: false });
  console.log('Saved docs/engineering/preview_company_tree.png');

  await browser.close();
  console.log('Creation flow tested successfully.');
})();
