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

        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(resource)).status(), 403);
            assert.equal((await actor.request.get(resource + '/' + name)).status(), 403);
        }
        console.log('PASS goal validation, Desk measurement, history and owner/Guest denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
