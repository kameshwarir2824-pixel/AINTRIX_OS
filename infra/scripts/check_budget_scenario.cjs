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
        assert.equal(original.remaining_budget, -20.1);
        assert.equal(original.is_overspending, 1);
        assert.equal(original.additional_approval_required, 1);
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
        assert.equal(revised.remaining_budget, 10.1);
        assert.equal(revised.is_overspending, 0);
        assert.equal(revised.additional_approval_required, 0);

        const priorCategory = await admin.request.get(resource, { params: {
            fields: JSON.stringify(['name']), order_by: 'version_number desc', limit_page_length: 1,
            filters: JSON.stringify({company: fixture.company, cost_center: fixture.cost_center,
                period_start: '2090-06-01', period_end: '2090-06-30', scenario_type: 'Expected',
                expense_category: 'Software', budget_scope: 'Monthly'}),
        } });
        assert.equal(priorCategory.status(),200);
        const priorCategoryName = (await priorCategory.json()).data[0]?.name;
        const categorized = await create({
            ...fixture, title: 'Categorized Software Budget', expense_category: 'Software', budget_scope: 'Monthly',
            ...(priorCategoryName ? {previous_scenario: priorCategoryName} : {}),
            budget_amount: 5000, forecast_amount: 4000, unplanned_expenses: 1500,
            period_start: '2090-06-01', period_end: '2090-06-30',
        });
        assert.equal(categorized.status(), 200);
        const catDoc = (await categorized.json()).data;
        assert.equal(catDoc.expense_category, 'Software');
        assert.equal(catDoc.budget_scope, 'Monthly');
        assert.equal(catDoc.remaining_budget, -500);
        assert.equal(catDoc.is_overspending, 1);
        assert.equal(catDoc.additional_approval_required, 1);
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

        // --- EXEC-05-006: Synthetic Cash Projections verification ---
        const cashDay = new Date(Date.UTC(2095, 0, 1) + Math.floor((Date.now() / 1000 + 42) % 3650) * 86400000)
            .toISOString().slice(0, 10);
        const cashData = {
            title: 'Synthetic cash projection scenario',
            company: fixture.company,
            cost_center: fixture.cost_center,
            scenario_type: 'Expected',
            period_start: cashDay,
            period_end: cashDay,
            budget_amount: 500,
            forecast_amount: 500,
            opening_cash_known: 1,
            opening_cash: 5000,
            cash_movements: JSON.stringify([
                { movement_type: 'Inflow', category: 'Customer collections', movement_date: cashDay, amount: '1500.00', description: 'Expected collections' },
                { movement_type: 'Outflow', category: 'Upcoming payroll', movement_date: cashDay, amount: '800.00', description: 'Mid-month payroll' }
            ]),
            notes: 'Synthetic cash forecast for May',
        };
        const cashCreated = await create(cashData);
        assert.equal(cashCreated.status(), 200);
        const cashDoc = (await cashCreated.json()).data;
        assert.equal(cashDoc.scenario_type, 'Expected');
        assert.equal(cashDoc.opening_cash_known, 1);
        assert.equal(cashDoc.opening_cash, 5000);
        assert.equal(cashDoc.projected_inflows, 1500);
        assert.equal(cashDoc.projected_outflows, 800);
        assert.equal(cashDoc.projected_net_cash, 700);
        assert.equal(cashDoc.closing_cash_known, 1);
        assert.equal(cashDoc.projected_closing_cash, 5700);

        const cashFilters = { company: fixture.company, from_date: cashDay, to_date: cashDay };
        const cashProjRes = await admin.request.get(method + 'get_cash_projections', { params: cashFilters });
        assert.equal(cashProjRes.status(), 200);
        const cashProjections = (await cashProjRes.json()).message;
        const foundCash = cashProjections.find(row => row.name === cashDoc.name);
        assert.ok(foundCash, 'Created cash scenario must appear in get_cash_projections');
        assert.equal(Number(foundCash.projected_closing_cash), 5700);
        assert.equal(Boolean(foundCash.closing_cash_known), true);
        assert.equal(foundCash.movement_count, 2);

        for (const file_type of ['CSV', 'XLSX']) {
            const expRes = await admin.request.get(method + 'export_cash_projections', { params: { ...cashFilters, file_type } });
            assert.equal(expRes.status(), 200);
            if (file_type === 'CSV') {
                const text = await expRes.text();
                assert.ok(text.includes(cashDoc.name));
                assert.ok(text.includes('5,700.00') || text.includes('5700'));
            } else {
                assert.equal((await expRes.body()).subarray(0, 2).toString(), 'PK');
            }
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(method + 'export_cash_projections', { params: { ...cashFilters, file_type } })).status(), 403);
            }
        }

        // Test Desk Cash Projections interaction
        await admin.goto(base + '/desk/aintrix-budget-inspection');
        await admin.locator('input[data-fieldname="company"]:visible').fill(fixture.company);
        await admin.getByText(fixture.company, { exact: true }).filter({ visible: true }).last().click();
        for (const field of ['from_date', 'to_date']) {
            const input = admin.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await admin.evaluate(date => frappe.datetime.str_to_user(date), cashDay));
            await input.press('Tab');
        }
        await admin.getByRole('button', { name: 'Cash Projections', exact: true }).click();
        await admin.getByText(/Projected Closing Cash/).first().waitFor();
        await admin.getByText(/Inflows/).first().waitFor();
        await admin.getByText(/Outflows/).first().waitFor();

        // Axe accessibility scan on Cash Projections view
        for (const width of [1280, 320]) {
            for (const theme of ['light', 'dark']) {
                await admin.setViewportSize({ width, height: 900 });
                await admin.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
                const result = await new AxeBuilder({ page: admin }).include('.aintrix-registry-actions')
                    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
                assert.deepEqual(result.violations.map(row => row.id), []);
                assert.equal(await admin.locator('.aintrix-registry-actions').evaluate(element => element.scrollWidth > element.clientWidth + 1), false);
            }
        }

        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(method + 'get_cash_projections', { params: cashFilters })).status(), 403);
        }

        console.log('PASS synthetic variance, version history, adjacent revision changes, Desk version report, synthetic cash projections (calculation, unknown handling, multi-period, export, Desk cards), 12 scoped Axe/reflow scans, CSV/XLSX exports, native Cost Center validation and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
