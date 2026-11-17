const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
const type = 'Aintrix Strategic Goal';
const resource = base + '/api/resource/' + encodeURIComponent(type);

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } })).status(), 200);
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
        await login(restricted, owner, 'restricted');

        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const options = data => ({ data, headers: { 'X-Frappe-CSRF-Token': csrf } });
        const goal = {
            title: 'Synthetic delivery goal', company: 'Workflow Test Venture', goal_owner: owner,
            metric: 'Completed activities (count)', target: 10, actual: 3, progress_method: 'Actual / Target',
            start_date: '2026-11-17', end_date: '2026-12-01',
        };
        const invalid = await admin.request.post(resource, options({ ...goal, end_date: '2026-11-16' }));
        assert.equal(invalid.status(), 417);
        assert.match(JSON.stringify(await invalid.json()), /End Date must be on or after Start Date/);
        const created = await admin.request.post(resource, options(goal));
        assert.equal(created.status(), 200);
        const stored = (await created.json()).data;
        assert.equal(stored.progress_percent, 30);
        const name = stored.name;
        assert.equal((await admin.request.post(resource, options({ ...goal, target: 0 }))).status(), 417);
        const child = await admin.request.post(resource, { ...options({ ...goal, parent_goal: name, title: 'Child goal' }) });
        assert.equal(child.status(), 200);
        const childName = (await child.json()).data.name;
        const crossCompany = await admin.request.post(resource, options({
            ...goal, company: 'Workflow Setup Company', parent_goal: name,
        }));
        assert.equal(crossCompany.status(), 417);
        assert.match(JSON.stringify(await crossCompany.json()), /same company/);
        const cycle = await admin.request.put(resource + '/' + name, options({ parent_goal: childName }));
        assert.equal(cycle.status(), 417);
        assert.match(JSON.stringify(await cycle.json()), /parent goal are fixed/);
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [type, name]);
        const actual = admin.locator('input[data-fieldname="actual"]:visible');
        await actual.waitFor();
        assert.equal(Number(await actual.inputValue()), 3);
        await actual.fill('7');
        await actual.blur();
        await admin.waitForFunction(() => Number(cur_frm.doc.actual) === 7);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        await actual.waitFor();
        assert.equal(Number(await actual.inputValue()), 7);
        const updated = (await (await admin.request.get(resource + '/' + name)).json()).data;
        assert.equal(updated.progress_percent, 70);
        await admin.locator('.timeline-item').filter({ hasText: 'Latest Measurement' }).first().waitFor();

        const measurements = base + '/api/resource/Aintrix%20Goal%20Measurement';
        const observation = {
            goal: name, company: goal.company, period_start: '2026-11-20', period_end: '2026-11-23',
            measured_on: '2026-11-23', actual: 4, unit: 'activities', evidence_reference: 'Synthetic fixture A',
        };
        for (const changes of [
            { period_start: '2026-11-24' }, { period_end: '2026-12-02' }, { company: 'Workflow Setup Company' },
        ]) {
            assert.equal((await admin.request.post(measurements, options({ ...observation, ...changes }))).status(), 417);
        }
        const first = await admin.request.post(measurements, options(observation));
        assert.equal(first.status(), 200);
        const original = (await first.json()).data;
        assert.equal(original.progress_percent, 40);
        assert.equal(original.owner, 'Administrator');
        assert.ok(original.creation);
        assert.equal((await admin.request.post(measurements, options(observation))).status(), 417);
        assert.equal((await admin.request.put(measurements + '/' + original.name, options({ actual: 1 }))).status(), 417);
        const correction = { ...observation, actual: 6, supersedes: original.name, notes: 'Fixture count corrected' };
        const corrected = await admin.request.post(measurements, options(correction));
        assert.equal(corrected.status(), 200);
        const revised = (await corrected.json()).data;
        assert.equal(revised.progress_percent, 60);
        assert.equal((await admin.request.post(measurements, options(correction))).status(), 417);
        assert.equal((await (await admin.request.get(measurements + '/' + original.name)).json()).data.actual, 4);
        const earlier = await admin.request.post(measurements, options({
            ...observation, period_start: '2026-11-17', period_end: '2026-11-19', measured_on: '2026-11-19', actual: 2,
        }));
        assert.equal(earlier.status(), 200);
        await admin.reload();
        await admin.getByText(/Latest period .*6 activities.*Previous period ending 2026-11-19: 2 activities/).first().waitFor();
        const goalUrl = admin.url();
        await admin.getByRole('button', { name: 'Record Measurement', exact: true }).click();
        await admin.waitForFunction(([goal, company]) => window.cur_frm?.doctype === 'Aintrix Goal Measurement' &&
            cur_frm.doc.goal === goal && cur_frm.doc.company === company, [name, observation.company]);
        await admin.goto(goalUrl);
        await admin.getByRole('button', { name: 'Measurement History', exact: true }).click();
        await admin.getByText(revised.name, { exact: true }).first().waitFor();
        await admin.getByText(original.name, { exact: true }).first().waitFor();

        const exportRoute = base + '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
            doctype: 'Aintrix Goal Measurement', fields: '["name"]', filters: JSON.stringify({ goal: name }), file_format_type: 'CSV',
        });
        assert.match(await (await admin.request.get(exportRoute)).text(), new RegExp(revised.name));
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(resource)).status(), 403);
            assert.equal((await actor.request.get(resource + '/' + name)).status(), 403);
            assert.equal((await actor.request.get(measurements)).status(), 403);
            assert.equal((await actor.request.get(measurements + '/' + revised.name)).status(), 403);
            assert.equal((await actor.request.get(exportRoute)).status(), 403);
        }
        console.log('PASS goal and periodic measurement validation, correction, immutable history, Desk summary and denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
