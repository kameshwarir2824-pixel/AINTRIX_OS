const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const type = 'Aintrix Budget Scenario';
const resource = base + '/api/resource/' + encodeURIComponent(type);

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
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        await login(restricted, 'phase2-workflow-restricted@example.invalid', 'restricted');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const day = new Date(Date.UTC(2090, 0, 1) + Math.floor(Date.now() / 1000 % 3650) * 86400000)
            .toISOString().slice(0, 10);
        const fixture = {
            title: 'Synthetic budget scenario', company: 'Workflow Test Venture', cost_center: 'Main - WTV',
            period_start: day, period_end: day, budget_amount: 100.15, forecast_amount: 120.25,
            notes: 'Synthetic estimate without posting',
        };
        const create = data => admin.request.post(resource, { headers, data });
        assert.equal((await create({ ...fixture, company: 'Workflow Setup Company' })).status(), 417);
        assert.equal((await create({ ...fixture, forecast_amount: -1 })).status(), 417);
        const created = await create(fixture);
        assert.equal(created.status(), 200);
        const original = (await created.json()).data;
        assert.equal(original.forecast_variance, 20.1);
        assert.equal(original.currency, 'INR');
        assert.equal((await create(fixture)).status(), 417);
        assert.equal((await admin.request.put(resource + '/' + original.name, {
            headers, data: { forecast_amount: 0 },
        })).status(), 417);
        const changed = await create({
            ...fixture, previous_scenario: original.name, forecast_amount: 90.05, notes: 'Revised synthetic estimate',
        });
        assert.equal(changed.status(), 200);
        const revised = (await changed.json()).data;
        assert.equal(revised.version_number, 2);
        assert.equal(revised.forecast_variance, -10.1);
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [type, revised.name]);
        await admin.getByText('Forecast minus Budget', { exact: true }).first().waitFor();
        await admin.reload();
        const notes = admin.locator('textarea[data-fieldname="notes"]:visible');
        await notes.waitFor();
        assert.equal(await notes.inputValue(), 'Revised synthetic estimate');

        const exportRoute = base + '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
            doctype: type, fields: '["name"]', filters: JSON.stringify({ name: revised.name }), file_format_type: 'CSV',
        });
        assert.match(await (await admin.request.get(exportRoute)).text(), new RegExp(revised.name));
        for (const actor of [restricted, guest]) {
            for (const route of [resource, resource + '/' + revised.name, exportRoute]) {
                assert.equal((await actor.request.get(route)).status(), 403);
            }
        }
        console.log('PASS synthetic variance, version history, native Cost Center validation and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
