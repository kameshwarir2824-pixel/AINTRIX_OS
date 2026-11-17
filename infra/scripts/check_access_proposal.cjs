const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const principal = 'phase2-workflow-restricted@example.invalid';
const resource = base + '/api/resource/Aintrix%20Access%20Proposal';
const profile = base + '/api/resource/Aintrix%20Entity%20Profile/WTV';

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
        await login(restricted, principal, 'restricted');
        assert.equal((await restricted.request.get(profile)).status(), 403);

        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const options = data => ({ data, headers: { 'X-Frappe-CSRF-Token': csrf } });
        const draft = {
            company: 'Workflow Test Venture', principal, purpose: 'Synthetic access review',
            valid_from: '2026-11-17', valid_until: '2099-12-01',
        };
        const invalid = await admin.request.post(resource, options({ ...draft, valid_until: '2026-11-16' }));
        assert.equal(invalid.status(), 417);
        assert.match(JSON.stringify(await invalid.json()), /Valid Until must be on or after Valid From/);
        const created = await admin.request.post(resource, options(draft));
        assert.equal(created.status(), 200);
        const name = (await created.json()).data.name;
        await admin.evaluate(name => frappe.set_route('Form', 'Aintrix Access Proposal', name), name);
        const purpose = admin.locator('textarea[data-fieldname="purpose"]:visible');
        await purpose.waitFor();
        assert.equal(await purpose.inputValue(), draft.purpose);
        const review = admin.locator('select[data-fieldname="review_status"]:visible');
        await review.selectOption('Reviewed');
        await admin.waitForFunction(() => cur_frm.doc.review_status === 'Reviewed');
        await admin.evaluate(() => cur_frm.save());
        const reviewed = (await (await admin.request.get(resource + '/' + name)).json()).data;
        assert.equal(reviewed.review_status, 'Reviewed');
        assert.ok(reviewed.reviewed_at);
        assert.equal((await admin.request.put(resource + '/' + name, options({ purpose: 'Changed after review' }))).status(), 417);
        const withdrawn = admin.locator('input[data-fieldname="withdrawn"]:visible');
        await withdrawn.check();
        await admin.waitForFunction(() => Number(cur_frm.doc.withdrawn) === 1);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        await withdrawn.waitFor();
        assert.ok(await withdrawn.isChecked());
        await admin.locator('.timeline-item').filter({ hasText: 'Withdrawn' }).first().waitFor();
        const reopen = await admin.request.put(resource + '/' + name, options({ withdrawn: 0 }));
        assert.equal(reopen.status(), 417);
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(resource)).status(), 403);
            assert.equal((await actor.request.get(resource + '/' + name)).status(), 403);
            assert.equal((await actor.request.get(profile)).status(), 403);
            assert.equal((await actor.request.get(base + '/api/resource/Aintrix%20Proposal%20Expiry')).status(), 403);
        }
        const expired = await admin.request.post(resource, options({
            ...draft, valid_from: '2000-01-01', valid_until: '2000-01-02',
        }));
        assert.equal(expired.status(), 200);
        const expiredName = (await expired.json()).data.name;
        assert.equal((await admin.request.put(resource + '/' + expiredName, options({ review_status: 'Reviewed' }))).status(), 417);
        const extension = await admin.request.put(resource + '/' + expiredName, options({ valid_until: '2099-12-01' }));
        assert.equal(extension.status(), 417);
        assert.match(JSON.stringify(await extension.json()), /Expired proposal dates cannot change/);
        await admin.evaluate(() => frappe.set_route('List', 'Aintrix Access Proposal'));
        await admin.getByRole('button', { name: 'Expired', exact: true }).click();
        const expiredRow = admin.getByText(expiredName, { exact: true }).filter({ visible: true }).first();
        await expiredRow.waitFor();
        await admin.getByRole('button', { name: 'Pending Review', exact: true }).click();
        await expiredRow.waitFor({ state: 'hidden' });
        console.log('PASS proposal review, immutable history, withdrawal, expiry queues and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
