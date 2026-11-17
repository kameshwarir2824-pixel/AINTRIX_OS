const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const type = 'Aintrix Agreement';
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
        const title = 'Synthetic agreement ' + Date.now();
        const draft = {
            title, category: 'Synthetic collaboration', company: 'Workflow Test Venture',
            responsible_owner: owner, counterparty: 'Fixture Party',
            effective_date: '2026-11-17', expiry_date: '2027-01-01',
            renewal_date: '2026-12-15', notes: 'Initial synthetic note',
        };
        const invalid = await admin.request.post(resource, { headers, data: { ...draft, expiry_date: '2026-11-16' } });
        assert.equal(invalid.status(), 417);
        assert.match(JSON.stringify(await invalid.json()), /Expiry Date must be on or after Effective Date/);
        const created = await admin.request.post(resource, { headers, data: draft });
        assert.equal(created.status(), 200);
        const name = (await created.json()).data.name;
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [type, name]);
        const notes = admin.locator('textarea[data-fieldname="notes"]:visible');
        await notes.waitFor();
        assert.equal(await notes.inputValue(), draft.notes);
        await notes.fill('Updated synthetic note');
        await notes.blur();
        await admin.waitForFunction(() => cur_frm.doc.notes === 'Updated synthetic note');
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        await notes.waitFor();
        assert.equal(await notes.inputValue(), 'Updated synthetic note');
        await admin.locator('.timeline-item').filter({ hasText: 'Updated synthetic note' }).first().waitFor();

        const upload = (isPrivate, route = '/api/method/upload_file') => admin.request.post(base + route, {
            headers, multipart: {
                doctype: type, docname: name, is_private: isPrivate,
                file: { name: name + '.txt', mimeType: 'text/plain', buffer: Buffer.from('Synthetic agreement evidence ' + name) },
            },
        });
        const uploaded = await upload('1');
        assert.equal(uploaded.status(), 200);
        const file = (await uploaded.json()).message;
        assert.equal(file.is_private, 1);
        assert.match(file.file_url, /^\/private\/files\//);
        const fileMetadata = base + '/api/resource/File/' + encodeURIComponent(file.name);
        assert.equal((await admin.request.get(fileMetadata)).status(), 200);
        assert.equal(await (await admin.request.get(base + file.file_url)).text(), 'Synthetic agreement evidence ' + name);
        assert.equal((await admin.request.put(fileMetadata, { headers, data: { is_private: 0 } })).status(), 417);
        const publicUpload = await upload('0');
        assert.equal(publicUpload.status(), 417);
        assert.match(JSON.stringify(await publicUpload.json()), /Attachments linked to an agreement must be private/);
        assert.equal((await upload('0', '/api/v2/method/upload_file')).status(), 417);
        const publicPath = base + '/files/' + encodeURIComponent(name + '.txt');
        assert.equal((await guest.request.get(publicPath)).status(), 404);

        const search = base + '/api/method/frappe.desk.search.search_link?' + new URLSearchParams({
            doctype: type, txt: name,
        });
        const exportRoute = base + '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
            doctype: type, fields: '["name"]', filters: JSON.stringify({ name }), file_format_type: 'CSV',
        });
        const pdfRoute = base + '/api/method/frappe.utils.print_format.download_pdf?' + new URLSearchParams({
            doctype: type, name, no_letterhead: '1', pdf_generator: 'wkhtmltopdf',
        });
        assert.match(await (await admin.request.get(search)).text(), new RegExp(name));
        assert.match(await (await admin.request.get(exportRoute)).text(), new RegExp(name));
        const rendered = await admin.request.get(pdfRoute);
        assert.equal(rendered.status(), 200);
        assert.equal((await rendered.body()).subarray(0, 4).toString(), '%PDF');
        for (const actor of [restricted, guest]) {
            for (const route of [resource, resource + '/' + name, fileMetadata, base + file.file_url, exportRoute, pdfRoute]) {
                assert.equal((await actor.request.get(route)).status(), 403, route);
            }
            const lookup = await actor.request.get(search);
            assert.ok(lookup.status() === 403 || (lookup.ok() && !(await lookup.text()).includes(name)));
        }
        await admin.setViewportSize({ width: 390, height: 850 });
        await notes.focus();
        assert.ok(await notes.isVisible());
        assert.ok(await notes.evaluate(element => element === document.activeElement));
        console.log('PASS agreement validation, Desk edit/history, private attachment, search/export and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
