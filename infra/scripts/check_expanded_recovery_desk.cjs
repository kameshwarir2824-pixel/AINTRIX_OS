const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = process.env.AINTRIX_RECOVERY_URL || 'http://127.0.0.1:18089';
const site = process.env.AINTRIX_RECOVERY_SITE || 'aintrix-expanded-recovery.localhost';
const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type)
    + (name ? '/' + encodeURIComponent(name) : '');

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
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), site);
        await login(restricted, 'phase2-workflow-restricted@example.invalid', 'restricted');
        const types = ['Aintrix Agreement Revision', 'Aintrix Goal Measurement', 'Opportunity',
            'Aintrix Funding Request', 'Aintrix Meeting Record', 'Aintrix Summary Audit'];
        if (['aintrix-capacity-calendar-recovery.localhost', 'aintrix-closure-recovery.localhost', 'aintrix-atomic-recovery.localhost', 'aintrix-import-recovery.localhost', 'aintrix-final-import-recovery.localhost', 'aintrix-import-lifecycle-recovery.localhost', 'aintrix-rc1-recovery.localhost'].includes(site)) types.push('Aintrix Working Calendar', 'Aintrix Capacity Allocation');
        if (['aintrix-closure-recovery.localhost', 'aintrix-atomic-recovery.localhost', 'aintrix-import-recovery.localhost', 'aintrix-final-import-recovery.localhost', 'aintrix-import-lifecycle-recovery.localhost', 'aintrix-rc1-recovery.localhost'].includes(site)) types.push('Aintrix Continuity Record');
        if (['aintrix-import-recovery.localhost', 'aintrix-final-import-recovery.localhost', 'aintrix-import-lifecycle-recovery.localhost', 'aintrix-rc1-recovery.localhost'].includes(site)) types.push('Aintrix Financial Import');
        for (const type of types) {
            const collection = await admin.request.get(resource(type), { params: { limit_page_length: '1' } });
            assert.equal(collection.status(), 200, type);
            const [{ name }] = (await collection.json()).data;
            const response = await admin.request.get(resource(type, name));
            assert.equal(response.status(), 200, type);
            if (type === 'Aintrix Financial Import') {
                const record = (await response.json()).data;
                const snapshot = JSON.parse(record.validation_snapshot);
                assert.equal(snapshot.posted, false);
                assert.equal(snapshot.approved, false);
                const file = (await (await admin.request.get(resource('File', record.source_file))).json()).data;
                assert.equal(file.is_private, 1);
                const bytes = await admin.request.get(base + file.file_url);
                assert.equal(bytes.status(), 200);
                assert.equal(createHash('sha256').update(await bytes.body()).digest('hex'), record.source_sha256);
                for (const actor of [restricted, guest]) assert.equal((await actor.request.get(base + file.file_url)).status(), 403);
            }
            if (type === 'Aintrix Agreement Revision') {
                const revision = (await response.json()).data;
                const fileApi = resource('File', revision.document_file);
                const file = (await (await admin.request.get(fileApi)).json()).data;
                const download = await admin.request.get(base + file.file_url);
                assert.equal(download.status(), 200);
                assert.equal(createHash('sha256').update(await download.body()).digest('hex'), revision.integrity_sha256);
                for (const actor of [restricted, guest]) {
                    assert.equal((await actor.request.get(fileApi)).status(), 403);
                    assert.equal((await actor.request.get(base + file.file_url)).status(), 403);
                }
                await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [type, name]);
                const hash = admin.getByText(revision.integrity_sha256, { exact: true }).filter({ visible: true }).first();
                await hash.waitFor();
            }
            if (type === 'Aintrix Working Calendar') {
                await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Working Calendar', name); }, name);
                await admin.waitForFunction(name => window.cur_frm?.doctype === 'Aintrix Working Calendar' && cur_frm.doc.name === name, name);
                assert.ok(await admin.evaluate(() => cur_frm.doc.days.length > 0));
            }
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(resource(type, name))).status(), 403, type);
            }
        }
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        assert.equal((await admin.request.post(base + '/api/method/logout', {
            headers: { 'X-Frappe-CSRF-Token': csrf },
        })).status(), 200);
        assert.equal((await admin.request.get(resource('Aintrix Agreement Revision'))).status(), 403);
        console.log('PASS restored Desk, %s module records, private revision integrity, authorization and logout', types.length);
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
