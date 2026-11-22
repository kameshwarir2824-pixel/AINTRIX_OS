const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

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
        const adminContext = await browser.newContext();
        const restrictedContext = await browser.newContext();
        const guestContext = await browser.newContext();
        const admin = await adminContext.newPage();
        const restricted = await restrictedContext.newPage();
        const guest = await guestContext.newPage();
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
            renewal_date: '2026-12-15', renewal_owner: owner, notice_days: 10, notes: 'Initial synthetic note',
        };
        const invalid = await admin.request.post(resource, { headers, data: { ...draft, expiry_date: '2026-11-16' } });
        assert.equal(invalid.status(), 417);
        assert.match(JSON.stringify(await invalid.json()), /Expiry Date must be on or after Effective Date/);
        const created = await admin.request.post(resource, { headers, data: draft });
        assert.equal(created.status(), 200);
        const saved = (await created.json()).data;
        const name = saved.name;
        assert.equal(saved.retention_classification, '7 Years Statutory');
        assert.equal(saved.notice_due_date, '2026-12-22');
        assert.equal((await admin.request.post(resource, { headers, data: { ...draft, notice_days: -1 } })).status(), 417);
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

        const upload = (isPrivate, route = '/api/method/upload_file', suffix = '') => admin.request.post(base + route, {
            headers, multipart: {
                doctype: type, docname: name, is_private: isPrivate,
                file: {
                    name: name + suffix + '.txt', mimeType: 'text/plain',
                    buffer: Buffer.from('Synthetic agreement evidence ' + name + suffix),
                },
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
        const revisions = base + '/api/resource/Aintrix%20Agreement%20Revision';
        const firstVersion = await admin.request.post(revisions, {
            headers, data: { agreement: name, document_file: file.name, reason: 'Initial synthetic document' },
        });
        assert.equal(firstVersion.status(), 200);
        const first = (await firstVersion.json()).data;
        assert.equal(first.version_number, 1);
        assert.equal(first.integrity_sha256,
            createHash('sha256').update('Synthetic agreement evidence ' + name).digest('hex'));
        assert.equal((await admin.request.put(revisions + '/' + first.name, { headers, data: { reason: 'Altered' } })).status(), 417);
        assert.equal((await admin.request.delete(fileMetadata, { headers })).status(), 417);
        const nextFile = await upload('1', '/api/method/upload_file', '-v2');
        assert.equal(nextFile.status(), 200);
        const nextData = {
            agreement: name, document_file: (await nextFile.json()).message.name, reason: 'Synthetic correction',
        };
        assert.equal((await admin.request.post(revisions, { headers, data: nextData })).status(), 417);
        const submissions = await Promise.all(Array.from({ length: 2 }, () => admin.request.post(revisions, {
            headers, data: { ...nextData, previous_revision: first.name },
        })));
        assert.deepEqual(submissions.map(response => response.status()).sort(), [200, 417]);
        const second = submissions.find(response => response.ok());
        const latest = (await second.json()).data;
        assert.equal(latest.version_number, 2);
        assert.equal(latest.retention_classification, '7 Years Statutory');

        const recordDl = base + '/api/method/aintrix_os.aintrix_os.doctype.aintrix_agreement_revision.aintrix_agreement_revision.record_revision_download';
        const dlRes = await admin.request.post(recordDl, { headers, data: { revision_name: latest.name } });
        assert.equal(dlRes.status(), 200);
        const dlData = await dlRes.json();
        assert.equal(dlData.message.status, 'recorded');
        assert.equal(dlData.message.entry.user, 'Administrator');

        const getDlHist = base + '/api/method/aintrix_os.aintrix_os.doctype.aintrix_agreement_revision.aintrix_agreement_revision.get_download_history?' + new URLSearchParams({ agreement: name });
        const histRes = await admin.request.get(getDlHist);
        assert.equal(histRes.status(), 200);
        const histData = (await histRes.json()).message;
        assert.equal(histData.length, 1);
        assert.equal(histData[0].user, 'Administrator');
        assert.equal(histData[0].version_number, 2);

        await admin.reload();
        await admin.getByRole('button', { name: 'Current Revision 2', exact: true }).waitFor();
        await admin.getByRole('button', { name: 'Download History', exact: true }).click();
        await admin.locator('.modal-title:has-text("Agreement Download History")').waitFor();
        await admin.locator('.modal-body:has-text("Rev 2")').waitFor();
        const modalAxe = await new AxeBuilder({ page: admin })
            .include('.modal-dialog')
            .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
            .analyze();
        assert.deepEqual(modalAxe.violations.map(row => row.id), []);
        await admin.locator('.modal:visible .btn-modal-close').click();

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
            for (const route of [resource, resource + '/' + name, fileMetadata, base + file.file_url,
                exportRoute, pdfRoute, revisions, revisions + '/' + latest.name,
                getDlHist,
                base + '/api/resource/Aintrix%20Renewal%20Reminder']) {
                assert.equal((await actor.request.get(route)).status(), 403, route);
            }
            assert.equal((await actor.request.post(recordDl, { data: { revision_name: latest.name } })).status(), 403);
            const lookup = await actor.request.get(search);
            assert.ok(lookup.status() === 403 || (lookup.ok() && !(await lookup.text()).includes(name)));
        }
        await admin.setViewportSize({ width: 390, height: 850 });
        await notes.focus();
        assert.ok(await notes.isVisible());
        assert.ok(await notes.evaluate(element => element === document.activeElement));
        const overdueTitle = title + ' overdue';
        assert.equal((await admin.request.post(resource, {
            headers, data: {
                ...draft, title: overdueTitle, effective_date: '2000-01-01', expiry_date: '2000-02-01',
                renewal_date: '2000-01-15',
            },
        })).status(), 200);
        await admin.setViewportSize({ width: 1280, height: 850 });
        await admin.evaluate(() => frappe.set_route('List', 'Aintrix Agreement'));
        await admin.getByRole('button', { name: 'Overdue Renewal Reviews', exact: true }).click();
        const overdue = admin.getByText(overdueTitle, { exact: true }).filter({ visible: true }).first();
        await overdue.waitFor();
        await admin.getByRole('button', { name: 'Upcoming Renewal Reviews', exact: true }).click();
        await overdue.waitFor({ state: 'hidden' });

        // Template lifecycle and approval verification
        const templateDraft = {
            title: 'Synthetic Standard MSA Template', category: 'Legal', agreement_type: 'Service',
            company: 'Workflow Test Venture', responsible_owner: owner, counterparty: 'Standard Form',
            effective_date: '2026-11-17', expiry_date: '2028-11-17', is_template: 1, template_status: 'Approved',
        };
        // Unapproved template without approval record yields 417
        const invalidTemplate = await admin.request.post(resource, { headers, data: templateDraft });
        assert.equal(invalidTemplate.status(), 417);
        assert.match(JSON.stringify(await invalidTemplate.json()), /Approved templates must record approval history/);

        // Valid approved template with approval record
        const validTemplateRes = await admin.request.post(resource, {
            headers, data: { ...templateDraft, approval_record: 'Approved by Legal Committee LC-2026-04' }
        });
        assert.equal(validTemplateRes.status(), 200);
        const tplDoc = (await validTemplateRes.json()).data;
        assert.equal(tplDoc.template_status, 'Approved');

        // Retire template
        assert.equal((await admin.request.put(resource + '/' + tplDoc.name, { headers, data: { template_status: 'Retired' } })).status(), 200);
        // Cannot reinstate retired template
        assert.equal((await admin.request.put(resource + '/' + tplDoc.name, { headers, data: { template_status: 'Approved' } })).status(), 417);

        // Executed agreement immutability verification
        assert.equal((await admin.request.put(resource + '/' + name, { headers, data: { agreement_status: 'Executed' } })).status(), 200);
        const stealthChange = await admin.request.put(resource + '/' + name, { headers, data: { title: 'Stealth Altered Agreement' } });
        assert.equal(stealthChange.status(), 417);
        assert.match(JSON.stringify(await stealthChange.json()), /Executed agreements cannot be silently modified/);
        const revertDraft = await admin.request.put(resource + '/' + name, { headers, data: { agreement_status: 'Draft' } });
        assert.equal(revertDraft.status(), 417);
        assert.match(JSON.stringify(await revertDraft.json()), /Executed agreements cannot be reverted to Draft/);

        console.log('PASS agreement history, renewal queues, private attachment, template governance, executed immutability, search/export and access denial');
    } finally {
        await browser.close();
        process.exit(0);
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
