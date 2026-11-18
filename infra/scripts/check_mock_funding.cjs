const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHmac } = require('node:crypto');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';
const mock = 'Aintrix Mock Signature';
const funding = 'Aintrix Funding Request';
const method = '/api/method/aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature.transition';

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
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        await login(restricted, owner, 'restricted');
        await restricted.goto(base + '/desk');
        await restricted.waitForFunction(() => window.frappe?.csrf_token);
        const restrictedHeaders = { 'X-Frappe-CSRF-Token': await restricted.evaluate(() => frappe.csrf_token) };
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type)
            + (name ? '/' + encodeURIComponent(name) : '');
        const insert = (type, data) => admin.request.post(resource(type), { headers, data });
        const create = async (type, data) => {
            const response = await insert(type, data);
            const result = await response.json();
            assert.equal(response.status(), 200, result.exception || type);
            return result.data;
        };
        const agreement = await create('Aintrix Agreement', {
            company, title: 'Synthetic mock signing fixture', category: 'Synthetic', responsible_owner: owner,
            counterparty: 'Synthetic counterparty', effective_date: '2026-11-17', expiry_date: '2090-01-01',
        });
        const file = await admin.request.post(base + '/api/method/upload_file', {
            headers, multipart: {
                doctype: agreement.doctype || 'Aintrix Agreement', docname: agreement.name, is_private: '1',
                file: { name: agreement.name + '-mock.txt', mimeType: 'text/plain', buffer: Buffer.from('Synthetic mock ' + agreement.name) },
            },
        });
        assert.equal(file.status(), 200);
        const revision = await create('Aintrix Agreement Revision', {
            agreement: agreement.name, document_file: (await file.json()).message.name, reason: 'Synthetic mock input',
        });
        const request = sequence => ({ revision: revision.name, signer_role: 'Synthetic role', sequence, expires_on: '2090-01-01' });
        const first = await create(mock, request(1));
        const second = await create(mock, request(2));
        assert.equal((await insert(mock, request(1))).status(), 417);
        const transition = (name, action, actor = admin) => actor.request.post(base + method, {
            headers: actor === admin ? headers : actor === restricted ? restrictedHeaders : {}, data: { name, action },
        });
        assert.equal((await transition(second.name, 'complete')).status(), 417);
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [mock, first.name]);
        await admin.getByRole('button', { name: 'Record Mock Completion', exact: true }).click();
        await admin.waitForFunction(() => cur_frm.doc.status === 'Mock Completed');
        const receipts = [];
        for (let attempt = 0; attempt < 2; attempt++) {
            const result = await transition(second.name, 'complete');
            assert.equal(result.status(), 200);
            receipts.push((await result.json()).message.receipt);
        }
        assert.match(receipts[0], /^[a-f0-9]{64}$/);
        assert.equal(receipts[0], receipts[1]);
        const cancelled = await create(mock, request(3));
        assert.equal((await transition(cancelled.name, 'cancel')).status(), 200);
        assert.equal((await transition(cancelled.name, 'complete')).status(), 417);
        const callbackUpload = await admin.request.post(base + '/api/method/upload_file', {
            headers, multipart: {
                doctype: 'Aintrix Agreement', docname: agreement.name, is_private: '1',
                file: {
                    name: agreement.name + '-callback.txt', mimeType: 'text/plain',
                    buffer: Buffer.from('Synthetic callback evidence ' + agreement.name),
                },
            },
        });
        assert.equal(callbackUpload.status(), 200);
        const callbackFile = (await callbackUpload.json()).message;
        const callbackRevision = await create('Aintrix Agreement Revision', {
            agreement: agreement.name, document_file: callbackFile.name,
            reason: 'Local mock callback fixture', previous_revision: revision.name,
        });
        const callbackRequest = await create(mock, { ...request(1), revision: callbackRevision.name });
        const payload = {
            request: callbackRequest.name, revision: callbackRevision.name,
            document_hash: callbackRevision.integrity_sha256, timestamp: Math.floor(Date.now() / 1000),
        };
        const key = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'mock-callback-key'), 'utf8').trim();
        const callbackRoute = base + '/api/method/aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature.mock_callback';
        const sendCallback = (data, valid = true) => {
            const raw = JSON.stringify(data);
            const signature = valid ? createHmac('sha256', key).update(raw).digest('hex') : 'invalid';
            return guest.request.post(callbackRoute, {
                headers: { 'Content-Type': 'application/json', 'X-Aintrix-Mock-Signature': signature }, data: raw,
            });
        };
        assert.equal((await sendCallback(payload, false)).status(), 403);
        assert.equal((await sendCallback({ ...payload, timestamp: payload.timestamp - 3600 })).status(), 417);
        assert.equal((await sendCallback({ ...payload, document_hash: '0'.repeat(64) })).status(), 417);
        assert.equal((await sendCallback({
            ...payload, request: cancelled.name, revision: revision.name, document_hash: revision.integrity_sha256,
        })).status(), 417);
        const callback = await sendCallback(payload);
        assert.equal(callback.status(), 200);
        const receipt = (await callback.json()).message.receipt;
        const replayCallback = await sendCallback(payload);
        assert.equal(replayCallback.status(), 200);
        assert.equal((await replayCallback.json()).message.receipt, receipt);
        assert.equal((await sendCallback({ ...payload, timestamp: payload.timestamp + 1 })).status(), 417);
        const finalized = (await (await admin.request.get(resource(mock, callbackRequest.name))).json()).data;
        assert.equal(finalized.callback_event, callbackRequest.name);
        assert.match(finalized.callback_payload_hash, /^[a-f0-9]{64}$/);

        const draft = {
            source_company: company, destination_company: 'Workflow Setup Company', currency: 'INR', amount: 125,
            purpose: 'Synthetic intake',
        };
        assert.equal((await insert(funding, { ...draft, destination_company: company })).status(), 417);
        assert.equal((await insert(funding, { ...draft, amount: 0 })).status(), 417);
        const intake = await create(funding, draft);
        const update = data => admin.request.put(resource(funding, intake.name), { headers, data });
        assert.equal((await update({ status: 'Ready for Review' })).status(), 417);
        await admin.evaluate(([type, name]) => frappe.set_route('Form', type, name), [funding, intake.name]);
        const evidence = admin.locator('input[data-fieldname="evidence_reference"]:visible');
        await evidence.fill('Synthetic local reference');
        await evidence.blur();
        const status = admin.locator('select[data-fieldname="status"]:visible');
        await status.selectOption('Ready for Review');
        await admin.waitForFunction(() => cur_frm.doc.status === 'Ready for Review' && cur_frm.doc.evidence_reference);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        assert.equal(await status.inputValue(), 'Ready for Review');
        await admin.locator('.timeline-item').filter({ hasText: 'Ready for Review' }).first().waitFor();
        assert.equal((await update({ status: 'Draft' })).status(), 417);
        for (const actor of [restricted, guest]) {
            assert.equal((await transition(first.name, 'cancel', actor)).status(), 403);
            for (const [type, name] of [[mock, first.name], [funding, intake.name]]) {
                assert.equal((await actor.request.get(resource(type))).status(), 403);
                assert.equal((await actor.request.get(resource(type, name))).status(), 403);
            }
        }
        console.log('PASS mock sequence, hash-backed receipt replay, cancellation, funding evidence and authorization');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
