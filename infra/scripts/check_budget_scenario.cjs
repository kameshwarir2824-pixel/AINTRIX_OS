const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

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
        const adminContext = await browser.newContext({ reducedMotion: 'reduce' });
        const admin = await adminContext.newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const identity = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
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
        const method = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.';
        const filters = { company: fixture.company, from_date: day, to_date: day };
        const versionsResponse = await admin.request.get(method + 'get_versions', { params: filters });
        assert.equal(versionsResponse.status(), 200);
        const versions = (await versionsResponse.json()).message;
        const revision = versions.find(row => row.name === revised.name);
        assert.equal(Number(revision.forecast_change), -30.2);
        assert.equal(revision.estimate_only, true);
        assert.equal(revision.is_latest, true);
        assert.equal(versions.find(row => row.name === original.name).is_latest, false);
        for (const file_type of ['CSV', 'XLSX']) {
            const response = await admin.request.get(method + 'export_versions', { params: { ...filters, file_type } });
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') assert.ok((await response.text()).includes(revised.name));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(method + 'export_versions', { params: { ...filters, file_type } })).status(), 403);
        }
        await admin.goto(base + '/desk/aintrix-budget-inspection');
        await admin.locator('input[data-fieldname="company"]:visible').fill(fixture.company);
        await admin.getByText(fixture.company, { exact: true }).filter({ visible: true }).last().click();
        for (const field of ['from_date', 'to_date']) {
            const input = admin.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await admin.evaluate(date => frappe.datetime.str_to_user(date), day));
            await input.press('Tab');
        }
        await admin.getByRole('button', { name: 'Compare Versions', exact: true }).click();
        await admin.getByRole('link', { name: /Version 2.*Latest estimate/ }).waitFor();
        await admin.getByText(/Change from.*forecast -30.2/).waitFor();
        for (const width of [1280, 768, 390, 320]) for (const theme of ['light', 'dark']) {
            await admin.setViewportSize({ width, height: 900 });
            await admin.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const result = await new AxeBuilder({ page: admin }).include('.aintrix-registry-actions')
                .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            assert.deepEqual(result.violations.map(row => row.id), []);
            assert.equal(await admin.locator('.aintrix-registry-actions').evaluate(element => element.scrollWidth > element.clientWidth + 1), false);
        }
        await admin.setViewportSize({ width: 1280, height: 900 });
        for (const actor of [restricted, guest]) assert.equal((await actor.request.get(method + 'get_versions', { params: filters })).status(), 403);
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
        console.log('PASS synthetic variance, version history, adjacent revision changes, Desk version report, 8 scoped Axe/reflow scans, CSV/XLSX exports, native Cost Center validation and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
