const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';
const allocation = 'Aintrix Capacity Allocation';
const continuity = 'Aintrix Continuity Record';
const command = '/api/method/aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary';
const summarize = '/api/method/aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.summarize_company';

async function login(page, usr, secret) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, secret), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await (await browser.newContext()).newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const identity = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
        await login(restricted, owner, 'restricted');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type)
            + (name ? '/' + encodeURIComponent(name) : '');
        const create = (type, data) => admin.request.post(resource(type), { headers, data });
        const projectResponse = await create('Project', { project_name: 'Synthetic capacity project ' + Date.now(), company });
        assert.equal(projectResponse.status(), 200);
        const project = (await projectResponse.json()).data.name;
        const period = {
            company, project, capacity_pool: 'Synthetic specialists', period_start: '2026-11-17',
            period_end: '2026-11-30', capacity_hours: 80, allocated_hours: 40,
        };
        for (const changes of [{ company: 'Workflow Setup Company' }, { allocated_hours: 81 }, { period_end: '2026-11-16' }]) {
            assert.equal((await create(allocation, { ...period, ...changes })).status(), 417);
        }
        const created = await create(allocation, period);
        assert.equal(created.status(), 200);
        const capacity = (await created.json()).data;
        assert.equal(capacity.utilization_percent, 50);
        const overlap = await create(allocation, { ...period, period_start: '2026-11-30', period_end: '2026-12-02' });
        assert.equal(overlap.status(), 417);
        assert.match(JSON.stringify(await overlap.json()), /overlapping allocation/);
        const adjacent = await create(allocation, { ...period, period_start: '2026-12-01', period_end: '2026-12-02' });
        assert.equal(adjacent.status(), 200);

        const draft = {
            company, project, title: 'Synthetic critical process', recovery_owner: owner,
            dependencies: 'Synthetic power and data', review_date: '2026-12-15', exercise_date: '2000-01-01',
        };
        assert.equal((await create(continuity, draft)).status(), 417);
        const continuityResponse = await create(continuity, { ...draft, exercise_outcome: 'Synthetic recovery completed' });
        assert.equal(continuityResponse.status(), 200);
        const record = (await continuityResponse.json()).data;
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [continuity, record.name]);
        await admin.getByRole('button', { name: 'Record Plan Revision', exact: true }).click();
        await admin.waitForFunction(name => window.cur_frm?.is_new() && cur_frm.doc.supersedes === name, record.name);
        await admin.locator('textarea[data-fieldname="revision_reason"]:visible').fill('Synthetic exercise evidence revision');
        const outcome = admin.locator('textarea[data-fieldname="exercise_outcome"]:visible');
        await outcome.fill('Synthetic recovery evidence updated');
        await outcome.blur();
        await admin.waitForFunction(() => cur_frm.doc.exercise_outcome === 'Synthetic recovery evidence updated');
        await admin.getByRole('button', { name: 'Save', exact: true }).click();
        await admin.waitForFunction(() => window.cur_frm && !cur_frm.is_new());
        const revision = await admin.evaluate(() => cur_frm.doc.name);
        await admin.reload();
        assert.equal(await outcome.inputValue(), 'Synthetic recovery evidence updated');
        assert.equal((await (await admin.request.get(resource(continuity, record.name))).json()).data.exercise_outcome, 'Synthetic recovery completed');
        assert.equal((await admin.request.put(resource(continuity, record.name), { headers, data: { dependencies: 'Silent edit' } })).status(), 417);
        const historyURL = base + '/api/method/aintrix_os.continuity.get_history?name=' + encodeURIComponent(record.name);
        const history = (await (await admin.request.get(historyURL)).json()).message;
        assert.deepEqual(history.rows.map(row => row.name), [record.name, revision]);
        assert.equal(history.business_readiness_evaluated, false);
        await admin.getByRole('button', { name: 'Plan History', exact: true }).click();
        await admin.getByText(/Business readiness is not evaluated/).waitFor();
        assert.deepEqual((await new AxeBuilder({ page: admin }).include('.modal .aintrix-registry-actions')
            .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations.map(row => row.id), []);
        await admin.keyboard.press('Tab');
        assert.ok(await admin.evaluate(() => !!document.activeElement.closest('.modal')));
        await admin.keyboard.press('Escape');
        for (const file_type of ['CSV', 'XLSX']) {
            const url = base + '/api/method/aintrix_os.continuity.export_history?' + new URLSearchParams({ name: record.name, file_type });
            const response = await admin.request.get(url);
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') assert.ok((await response.text()).includes(revision));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(url)).status(), 403);
                assert.equal((await actor.request.get(historyURL)).status(), 403);
            }
        }
        const companyQuery = '?company=' + encodeURIComponent(company);
        for (const actor of [restricted, guest]) {
            for (const route of [resource(allocation), resource(allocation, capacity.name),
                resource(continuity), resource(continuity, record.name), base + command + companyQuery]) {
                assert.equal((await actor.request.get(route)).status(), 403, route);
            }
        }
        const summary = await admin.request.get(base + command + companyQuery);
        assert.equal(summary.status(), 200);
        const { panels, recent } = (await summary.json()).message;
        assert.equal(panels.length, 20);
        assert.ok(recent.length > 0 && recent.length <= 5);
        const entity = panels.find(row => row.doctype === 'Aintrix Entity Profile');
        assert.equal(entity.count, 1);
        assert.equal(entity.filters.company, company);
        const emptyCompany = await admin.request.get(base + command + '?company=Workflow%20Setup%20Company');
        assert.equal(emptyCompany.status(), 200);
        assert.equal((await emptyCompany.json()).message.panels.find(row => row.doctype === 'Opportunity').count, 0);
        await admin.goto(base + '/desk/aintrix-command');
        const field = admin.locator('input[data-fieldname="company"]:visible');
        await field.fill(company);
        await admin.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        const indicator = admin.getByRole('button', { name: 'Entity profiles (1)', exact: true });
        await indicator.waitFor();
        const auditResponse = admin.waitForResponse(response => response.url().includes(summarize));
        await admin.getByRole('button', { name: 'Generate Local Mock Summary', exact: true }).click();
        const generated = await auditResponse;
        assert.equal(generated.status(), 200);
        const output = (await generated.json()).message;
        assert.match(output.summary, /Entity profiles: 1/);
        assert.match(output.summary, /Synthetic counts as of/);
        const auditRoute = resource('Aintrix Summary Audit', output.audit);
        const audit = (await (await admin.request.get(auditRoute)).json()).data;
        assert.equal(audit.summary_text, output.summary);
        assert.equal(JSON.parse(audit.source_snapshot).find(row => row.label === 'Entity profiles').count, 1);
        const verifyRoute = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.verify_summary?name=' +
            encodeURIComponent(output.audit);
        const verification = await admin.request.get(verifyRoute);
        assert.equal(verification.status(), 200);
        const verified = (await verification.json()).message;
        assert.equal(verified.matches_snapshot, true);
        assert.match(verified.snapshot_sha256, /^[a-f0-9]{64}$/);
        await admin.evaluate(name => frappe.set_route('Form', 'Aintrix Summary Audit', name), output.audit);
        await admin.getByRole('button', { name: 'Verify Source Snapshot', exact: true }).click();
        await admin.getByText(new RegExp('Summary matches its recorded source snapshot')).first().waitFor();
        await admin.keyboard.press('Escape');
        await admin.goto(base + '/desk/aintrix-command');
        await field.fill(company);
        await admin.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        await indicator.waitFor();
        assert.equal((await admin.request.put(auditRoute, { headers, data: { summary_text: 'Altered' } })).status(), 403);
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(auditRoute)).status(), 403);
            assert.equal((await actor.request.get(verifyRoute)).status(), 403);
        }
        await restricted.goto(base + '/desk');
        await restricted.waitForFunction(() => window.frappe?.csrf_token);
        const restrictedCSRF = await restricted.evaluate(() => frappe.csrf_token);
        assert.equal((await restricted.request.post(base + summarize, {
            headers: { 'X-Frappe-CSRF-Token': restrictedCSRF }, data: { company },
        })).status(), 403);
        for (const width of [1280, 390]) {
            await admin.setViewportSize({ width, height: 850 });
            await indicator.focus();
            assert.ok(await indicator.evaluate(element => element === document.activeElement));
            assert.ok((await indicator.boundingBox()).height >= 44);
        }
        await indicator.press('Enter');
        await admin.waitForURL(/aintrix-entity-profile/);
        await admin.getByText('WTV', { exact: true }).first().waitFor();
        console.log('PASS capacity overlap, utilization, continuity history, Company dashboard, mobile drill-down and denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
