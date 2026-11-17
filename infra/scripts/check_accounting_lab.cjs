const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const endpoint = '/api/method/aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.inspect_company';
const command = '/api/method/aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary';

async function login(page, usr, secret) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, secret), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await login(restricted, 'phase2-workflow-restricted@example.invalid', 'restricted');
        const query = '?company=' + encodeURIComponent(company);
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(base + endpoint + query)).status(), 403);
        }
        const result = await admin.request.get(base + endpoint + query);
        assert.equal(result.status(), 200);
        const report = (await result.json()).message;
        assert.equal(report.company, company);
        assert.equal(report.currency, 'INR');
        assert.equal(report.active_ledger_entry_count, 0);
        assert.equal(report.checks.length, 5);
        assert.ok(report.account_count > 0 && report.cost_center_count > 0);

        await admin.goto(base + '/desk/aintrix-accounting');
        const field = admin.locator('input[data-fieldname="company"]:visible');
        await field.fill(company);
        await admin.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        await admin.getByRole('status').filter({ hasText: '0 active GL entries' }).waitFor();
        const trialBalance = admin.getByRole('button', { name: 'Trial Balance', exact: true });
        await trialBalance.press('Enter');
        await admin.waitForURL(/trial-balance|Trial(?:%20| )Balance/i);
        await admin.waitForFunction(name => window.frappe?.query_report?.get_filter_value('company') === name, company);

        const elapsed = [];
        for (let index = 0; index < 20; index++) {
            const start = performance.now();
            assert.equal((await admin.request.get(base + command + query)).status(), 200);
            elapsed.push(performance.now() - start);
        }
        elapsed.sort((left, right) => left - right);
        console.log('PASS read-only accounting inspection, Trial Balance Company scope and access denial');
        console.log('Local Command Centre · 20 serial calls · p50 %s ms · p95 %s ms',
            elapsed[9].toFixed(1), elapsed[18].toFixed(1));
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
