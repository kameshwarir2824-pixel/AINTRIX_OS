const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const type = 'Aintrix Operations Issue';
const owner = 'phase2-workflow-restricted@example.invalid';
const resource = base + '/api/resource/' + encodeURIComponent(type);

async function login(page, usr, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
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
        await login(restricted, owner, 'restricted');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const company = 'Workflow Test Venture';
        const taskResponse = await admin.request.post(base + '/api/resource/Task', {
            headers, data: { subject: 'Synthetic dependency ' + Date.now(), company, priority: 'Medium' },
        });
        assert.equal(taskResponse.status(), 200);
        const task = (await taskResponse.json()).data.name;
        const fixture = {
            title: 'Synthetic operations blocker', kind: 'Blocker', company, task, responsible_owner: owner,
            review_date: '2026-12-01', description: 'Fixture dependency is delayed',
        };
        const create = data => admin.request.post(resource, { headers, data });
        assert.equal((await create({ ...fixture, company: 'Workflow Setup Company' })).status(), 417);
        assert.equal((await create({ ...fixture, status: 'Resolved' })).status(), 417);
        const risk = await create({
            ...fixture, kind: 'Risk', title: 'Synthetic delivery risk', likelihood: 'Medium',
            impact: 'High', mitigation: 'Prepare a synthetic contingency',
        });
        assert.equal(risk.status(), 200);
        const result = await create(fixture);
        assert.equal(result.status(), 200);
        const name = (await result.json()).data.name;
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [type, name]);
        const status = admin.locator('select[data-fieldname="status"]:visible');
        await status.selectOption('Monitoring');
        await admin.waitForFunction(() => cur_frm.doc.status === 'Monitoring');
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        assert.equal(await status.inputValue(), 'Monitoring');
        await admin.locator('.timeline-item').filter({ hasText: 'Monitoring' }).first().waitFor();
        assert.equal((await admin.request.put(resource + '/' + name, {
            headers, data: { status: 'Resolved' },
        })).status(), 417);
        assert.equal((await admin.request.put(resource + '/' + name, {
            headers, data: { status: 'Resolved', resolution_notes: 'Fixture resolved' },
        })).status(), 200);
        assert.equal((await admin.request.put(resource + '/' + name, {
            headers, data: { status: 'Open' },
        })).status(), 417);

        const params = new URLSearchParams({
            doctype: type, fields: '["name"]', filters: JSON.stringify({ name }), file_format_type: 'CSV',
        });
        const exportRoute = base + '/api/method/frappe.desk.reportview.export_query?' + params;
        const searchRoute = base + '/api/method/frappe.desk.search.search_link?' + new URLSearchParams({
            doctype: type, txt: name,
        });
        assert.match(await (await admin.request.get(exportRoute)).text(), new RegExp(name));
        assert.match(await (await admin.request.get(searchRoute)).text(), new RegExp(name));
        for (const actor of [restricted, guest]) {
            for (const route of [resource, resource + '/' + name, exportRoute]) {
                assert.equal((await actor.request.get(route)).status(), 403);
            }
            const lookup = await actor.request.get(searchRoute);
            assert.ok(lookup.status() === 403 || (lookup.ok() && !(await lookup.text()).includes(name)));
        }
        await admin.setViewportSize({ width: 390, height: 850 });
        await status.focus();
        assert.ok(await status.isVisible());
        console.log('PASS native Task linkage, risk/blocker lifecycle, history, mobile, search/export and denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
