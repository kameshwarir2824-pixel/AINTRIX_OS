const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';

(async () => {
    const browser = await chromium.launch({ channel: 'chrome' });
    const observations = [];
    try {
        const context = await browser.newContext({ reducedMotion: 'reduce' });
        const page = await context.newPage();
        page.setDefaultTimeout(45000);
        const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'workflow-admin'), 'utf8').trim();
        assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: 'Administrator', pwd } })).status(), 200);
        for (const [route, button, dates] of [
            ['aintrix-home', null, null], ['aintrix-organization', 'Show Organization', ['2026-11-18', '2026-11-23']],
            ['aintrix-crm', null, null], ['aintrix-kpi-portfolio', 'Compare', ['2026-11-17', '2026-12-01']],
        ]) {
            await page.setViewportSize({ width: 1280, height: 900 });
            await page.goto(base + '/desk/' + route);
            await page.waitForFunction(() => window.frappe?.boot);
            assert.equal(await page.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
            if (route !== 'aintrix-home') {
                await page.locator('input[data-fieldname="company"]:visible').fill(company);
                await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
            }
            if (dates) for (const [index, field] of ['from_date', 'to_date'].entries()) {
                const input = page.locator('input[data-fieldname="' + field + '"]:visible');
                await input.fill(await page.evaluate(date => frappe.datetime.str_to_user(date), dates[index]));
                await input.blur();
            }
            if (button) await page.getByRole('button', { name: button, exact: true }).click();
            if (route === 'aintrix-home') await page.getByRole('region', { name: 'Available modules' }).getByRole('link').first().waitFor();
            else if (route === 'aintrix-crm') await page.getByRole('link', { name: /weighted estimate/ }).first().waitFor();
            else if (route === 'aintrix-kpi-portfolio') await page.locator('article').first().waitFor();
            else await page.getByText(/Recorded capacity/).first().waitFor();
            for (const width of [1280, 768, 390, 320]) for (const theme of ['light', 'dark']) {
                await page.setViewportSize({ width, height: 900 });
                await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
                const result = await new AxeBuilder({ page }).include('.aintrix-registry-actions')
                    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
                const violations = result.violations.map(row => ({ id: row.id, impact: row.impact,
                    targets: row.nodes.map(node => node.target),
                    colors: row.nodes.map(node => node.any.find(check => check.id === 'color-contrast')?.data).filter(Boolean) }));
                const overflow = await page.locator('.aintrix-registry-actions:visible').evaluateAll(elements => elements
                    .filter(element => { const box = element.getBoundingClientRect(); return box.right > innerWidth + 1 || box.left < -1; })
                    .map(element => element.getAttribute('aria-label') || element.tagName));
                observations.push({ route, width, theme, violations, overflow, incomplete_rules: result.incomplete.map(row => row.id) });
                console.log(JSON.stringify({ route, width, theme, violations }));
            }
        }
        const output = path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'aurora-accessibility-results.json');
        fs.writeFileSync(output, JSON.stringify(observations, null, 2));
        assert.equal(observations.reduce((count, row) => count + row.violations.length, 0), 0, 'Confirmed AINTRIX-region accessibility violations remain');
        assert.ok(observations.every(row => row.overflow.length === 0), 'AINTRIX regions overflow the viewport');
        console.log('PASS scoped automated AINTRIX regions across four populated screens, four widths and light/dark themes; native ERPNext certification excluded');
    } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
