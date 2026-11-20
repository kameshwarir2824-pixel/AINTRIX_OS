const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const base = 'http://127.0.0.1:18088';
const resource = type => base + '/api/resource/' + encodeURIComponent(type);

(async () => {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        admin.setDefaultTimeout(45000);
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        for (const [page, usr, file] of [[admin, 'Administrator', 'workflow-admin'],
            [restricted, 'phase2-workflow-restricted@example.invalid', 'restricted']]) {
            const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
            assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
        }
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const identity = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const permissionUrl = resource('User Permission') + '?fields=["name","user","allow","for_value","modified"]&limit_page_length=0&order_by=name%20asc';
        const permissions = (await (await admin.request.get(permissionUrl)).json()).data;
        for (const [doctype, route, action] of [['Aintrix Access Proposal', 'aintrix-access-proposal', 'Grant'],
            ['Aintrix Funding Request', 'aintrix-funding-request', 'Approve']]) {
            const collection = await admin.request.get(resource(doctype), { params: { limit_page_length: 1 } });
            assert.equal(collection.status(), 200);
            const name = (await collection.json()).data[0].name;
            const recordUrl = resource(doctype) + '/' + encodeURIComponent(name);
            const before = (await (await admin.request.get(recordUrl)).json()).data;
            const params = { doctype, name };
            const previewUrl = base + '/api/method/aintrix_os.lab_governance.preview?' + new URLSearchParams(params);
            const preview = await admin.request.get(previewUrl);
            assert.equal(preview.status(), 200);
            const data = (await preview.json()).message;
            assert.equal(data.enabled, false);
            assert.equal(data.business_authority_verified, false);
            assert.ok(data.pending_decisions.length > 0);
            await admin.goto(base + '/desk/' + route + '/' + encodeURIComponent(name));
            await admin.getByRole('button', { name: 'Governance Readiness', exact: true }).click();
            await admin.getByText(/Execution is disabled in this synthetic lab/).waitFor();
            const execute = base + '/api/method/aintrix_os.lab_governance.execute';
            assert.equal((await admin.request.post(execute, { headers, data: { ...params, action, approved: true } })).status(), 403);
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(previewUrl)).status(), 403);
                assert.equal((await actor.request.post(execute, { data: { ...params, action } })).status(), 403);
            }
            const after = (await (await admin.request.get(recordUrl)).json()).data;
            for (const field of ['status', 'review_status', 'reviewed_at', 'withdrawn', 'amount', 'currency', 'modified']) {
                assert.equal(after[field], before[field], field);
            }
            if (doctype === 'Aintrix Funding Request') {
                assert.equal((await admin.request.put(recordUrl, { headers, data: { status: 'Approved' } })).status(), 417);
            }
        }
        assert.deepEqual((await (await admin.request.get(permissionUrl)).json()).data, permissions);
        assert.equal((await admin.request.post(resource('User Permission'), { headers, data: {
            user: 'phase2-workflow-restricted@example.invalid', allow: 'Company', for_value: 'Workflow Test Venture',
        } })).status(), 403);
        assert.deepEqual((await (await admin.request.get(permissionUrl)).json()).data, permissions);
        const nativePermissionMethod = base + '/api/method/frappe.core.doctype.user_permission.user_permission.';
        for (const [method, data] of [
            ['clear_user_permissions', { user: 'phase2-workflow-restricted@example.invalid', for_doctype: 'Company' }],
            ['add_user_permissions', { data: { user: 'phase2-workflow-restricted@example.invalid', doctype: 'Company',
                docname: 'Workflow Test Venture', apply_to_all_doctypes: 1 } }],
        ]) {
            assert.equal((await admin.request.post(nativePermissionMethod + method, { headers, data })).status(), 403);
        }
        console.log('PASS governance previews, native Desk dialogs, client approval-flag rejection, unchanged permissions/state and denied users');
    } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
