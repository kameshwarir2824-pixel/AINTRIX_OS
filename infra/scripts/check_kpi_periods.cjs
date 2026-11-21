const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const base = 'http://127.0.0.1:18088';
const api = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.';
const company = 'Workflow Test Venture';

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const page = await (await browser.newContext()).newPage(); page.setDefaultTimeout(45000);
        const password = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'workflow-admin'), 'utf8').trim();
        assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: 'Administrator', pwd: password } })).status(), 200);
        await page.goto(base + '/desk/aintrix-kpi-portfolio');
        await page.waitForFunction(() => window.frappe?.boot);
        const identity = await page.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200); assert.equal((await identity.json()).message.baseline_distinct, true);
        const headers = { 'X-Frappe-CSRF-Token': await page.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type) + (name ? '/' + encodeURIComponent(name) : '');
        const create = async (type, data) => {
            const response = await page.request.post(resource(type), { headers, data });
            assert.equal(response.status(), 200, await response.text()); return (await response.json()).data;
        };
        const stamp = Date.now(); const title = 'Synthetic exact KPI ' + stamp; const metric = '=synthetic-' + stamp;
        const goal = await create('Aintrix Strategic Goal', { title, company, metric, measurement_unit: 'activities', target_direction: 'At Most',
            goal_owner: 'phase2-workflow-restricted@example.invalid', start_date: '2098-01-01', end_date: '2098-01-31', target: 10, actual: 0, progress_method: 'Actual / Target' });
        const values = { goal: goal.name, company, unit: 'activities', evidence_reference: 'Synthetic selected period evidence' };
        const prior = { period_start: '2098-01-01', period_end: '2098-01-07', measured_on: '2098-01-07' };
        const original = await create('Aintrix Goal Measurement', { ...values, ...prior, actual: 4 });
        const corrected = await create('Aintrix Goal Measurement', { ...values, ...prior, actual: 0, supersedes: original.name, notes: 'Synthetic corrected zero' });
        assert.equal((await page.request.put(resource('Aintrix Strategic Goal', goal.name), { headers, data: { target: 20 } })).status(), 200);
        const current = await create('Aintrix Goal Measurement', { ...values, period_start: '2098-01-08', period_end: '2098-01-14', measured_on: '2098-01-14', actual: 2 });
        const args = { company, from_date: '2098-01-08', to_date: '2098-01-14', previous_from: '2098-01-01', previous_to: '2098-01-07' };
        const get = async changes => { const response = await page.request.get(api + 'compare_periods', { params: { ...args, ...changes } }); assert.equal(response.status(), 200); return (await response.json()).message; };
        const row = (await get()).comparisons.find(row => row.goal === goal.name);
        assert.equal(Number(row.actual_delta), 2); assert.equal(row.previous.name, corrected.name); assert.equal(row.current.name, current.name);
        assert.equal(row.previous.actual, 0); assert.equal(row.previous.target_snapshot, 10); assert.equal(row.current.target_snapshot, 20);
        const missing = (await get({ from_date: '2098-01-15', to_date: '2098-01-21' })).comparisons.find(row => row.goal === goal.name);
        assert.equal(missing.comparison_available, false); assert.equal(missing.actual_delta, null); assert.equal(missing.current, null);
        assert.equal((await page.request.get(api + 'compare_periods', { params: { ...args, previous_to: args.from_date } })).status(), 417);
        assert.ok(!(await get({ company: 'Workflow Setup Company' })).comparisons.some(row => row.goal === goal.name));
        for (const file_type of ['CSV', 'XLSX']) {
            const response = await page.request.get(api + 'export_periods', { params: { ...args, file_type } }); assert.equal(response.status(), 200);
            const bytes = await response.body();
            if (file_type === 'CSV') { assert.ok(bytes.toString().includes("'" + metric)); assert.ok(bytes.toString().includes(corrected.name)); assert.ok(!bytes.toString().includes(original.name)); }
            else assert.equal(bytes.subarray(0, 2).toString(), 'PK');
        }
        await page.locator('input[data-fieldname="company"]:visible').fill(company);
        await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        for (const [field, value] of Object.entries(args).filter(([field]) => field !== 'company')) {
            const input = page.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await page.evaluate(value => frappe.datetime.str_to_user(value), value)); await input.press('Tab');
        }
        await page.getByRole('button', { name: 'Compare Exact Periods', exact: true }).click();
        const card = page.locator('article').filter({ has: page.getByRole('button', { name: title, exact: true }) });
        await card.getByText('Previous 0 activities · Current 2 activities · Actual delta 2', { exact: true }).waitFor();
        for (const width of [1280, 320]) for (const theme of ['light', 'dark']) {
            await page.setViewportSize({ width, height: 900 }); await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const scan = await new AxeBuilder({ page }).include('section[aria-label="Goal comparisons"]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            assert.deepEqual(scan.violations.map(row => row.id), []);
        }
        const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export exact periods CSV', exact: true }).click()]);
        assert.equal(await download.failure(), null);
        const sourceButton = card.getByRole('button', { name: /^Current source/ }); await sourceButton.focus(); await sourceButton.press('Enter');
        await page.waitForFunction(name => window.cur_frm?.doc.name === name, current.name);
        await page.reload(); await page.waitForFunction(name => window.cur_frm?.doc.name === name, current.name);
        assert.equal(await page.evaluate(() => cur_frm.doc.actual), 2);
        assert.equal((await (await page.request.get(resource('Aintrix Goal Measurement', original.name))).json()).data.actual, 4);
        assert.equal((await page.request.put(resource('Aintrix Goal Measurement', current.name), { headers, data: { actual: 7 } })).status(), 417);
        for (const usr of ['Guest', 'phase2-workflow-restricted@example.invalid']) {
            const actor = await (await browser.newContext()).newPage();
            if (usr !== 'Guest') { const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'restricted'), 'utf8').trim(); assert.equal((await actor.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200); }
            for (const method of ['compare_periods', 'export_periods']) assert.equal((await actor.request.get(api + method, { params: args })).status(), 403);
            assert.equal((await actor.request.get(resource('Aintrix Goal Measurement', current.name))).status(), 403);
        }
        console.log('PASS persisted exact KPI periods, zero/correction snapshots, missing/overlap/Company checks, exports, keyboard source drilldown, four Axe scans and restricted/Guest denial');
    } finally { await browser.close(); }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
