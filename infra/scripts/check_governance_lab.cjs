const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';
const compliance = 'Aintrix Compliance Obligation';
const meeting = 'Aintrix Meeting Record';
const decisionType = 'Aintrix Decision Record';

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
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type)
            + (name ? '/' + encodeURIComponent(name) : '');
        const create = (type, data) => admin.request.post(resource(type), { headers, data });
        const open = (type, name) => admin.evaluate(args => frappe.set_route('Form', ...args), [type, name]);
        const evidence = [];
        const token = String(Date.now());
        const obligation = {
            company, title: 'Synthetic obligation ' + token, responsible_owner: owner,
            category: 'Fixture review', due_date: '2000-12-01',
        };
        assert.equal((await create(compliance, { ...obligation, status: 'Reviewed' })).status(), 417);
        const obligationResponse = await create(compliance, obligation);
        assert.equal(obligationResponse.status(), 200);
        const obligationName = (await obligationResponse.json()).data.name;
        await admin.evaluate(type => frappe.set_route('List', type), compliance);
        await admin.getByRole('button', { name: 'Overdue Reviews', exact: true }).click();
        await admin.getByText(obligation.title, { exact: true }).first().waitFor();
        await open(compliance, obligationName);
        const notes = admin.locator('textarea[data-fieldname="notes"]:visible');
        await notes.fill('Synthetic review complete');
        await notes.blur();
        const reviewStatus = admin.locator('select[data-fieldname="status"]:visible');
        await reviewStatus.selectOption('Reviewed');
        await admin.waitForFunction(() => cur_frm.doc.status === 'Reviewed' && cur_frm.doc.notes);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        assert.equal(await reviewStatus.inputValue(), 'Reviewed');
        await admin.locator('.timeline-item').filter({ hasText: 'Synthetic review complete' }).first().waitFor();

        const taskResponse = await create('Task', { subject: 'Synthetic meeting follow-up ' + token, company });
        assert.equal(taskResponse.status(), 200);
        const task = (await taskResponse.json()).data.name;
        const draft = {
            company, title: 'Synthetic meeting ' + token, organizer: owner, participants: owner,
            meeting_date: '2026-11-17', agenda: 'Discuss the synthetic fixture', follow_up_task: task,
            compliance_obligation: obligationName,
        };
        assert.equal((await create(meeting, { ...draft, company: 'Workflow Setup Company' })).status(), 417);
        assert.equal((await create(meeting, { ...draft, status: 'Recorded' })).status(), 417);
        const meetingResponse = await create(meeting, draft);
        assert.equal(meetingResponse.status(), 200);
        const meetingName = (await meetingResponse.json()).data.name;
        await open(meeting, meetingName);
        const minutes = admin.locator('textarea[data-fieldname="minutes"]:visible');
        await minutes.fill('Synthetic decision and notes');
        await minutes.blur();
        await reviewStatus.selectOption('Recorded');
        await admin.waitForFunction(() => cur_frm.doc.status === 'Recorded' && cur_frm.doc.minutes);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        assert.equal(await minutes.inputValue(), 'Synthetic decision and notes');
        await admin.locator('.timeline-item').filter({ hasText: 'Synthetic decision and notes' }).first().waitFor();

        const decisionData = {
            title: 'Synthetic Decision ' + token,
            company,
            description: 'Evaluate vendor consolidation alternatives',
            reason_for_decision: 'Improve administrative efficiency',
            decision_maker: owner,
            financial_implications: 'Estimated 10% operational savings',
            alternatives_considered: '1. Status quo; 2. Dual vendor; 3. Full consolidation',
            date_approved: '2026-11-20',
            implementation_owner: owner,
            review_date: '2027-05-20',
            outcome: 'Approved',
            meeting_record: meetingName,
            follow_up_task: task,
        };
        const decisionResponse = await create(decisionType, decisionData);
        assert.equal(decisionResponse.status(), 200);
        const decisionDoc = (await decisionResponse.json()).data;
        const decisionName = decisionDoc.name;
        assert.ok(decisionDoc.name.startsWith('DEC-'));
        assert.equal(decisionDoc.decision_id, decisionDoc.name);
        assert.equal(decisionDoc.outcome, 'Approved');
        assert.match(decisionDoc.alternatives_considered, /Dual vendor/);

        for (const [type, docname] of [[compliance, obligationName], [meeting, meetingName], [decisionType, decisionName]]) {
            const upload = isPrivate => admin.request.post(base + '/api/method/upload_file', {
                headers, multipart: {
                    doctype: type, docname, is_private: isPrivate,
                    file: { name: docname + '.txt', mimeType: 'text/plain', buffer: Buffer.from('Synthetic evidence for ' + docname) },
                },
            });
            assert.equal((await upload('0')).status(), 417);
            assert.equal((await guest.request.get(base + '/files/' + docname + '.txt')).status(), 404);
            const uploaded = await upload('1');
            assert.equal(uploaded.status(), 200);
            const file = (await uploaded.json()).message;
            assert.match(file.file_url, /^\/private\/files\//);
            assert.equal((await admin.request.get(base + file.file_url)).status(), 200);
            evidence.push([type, docname, file]);
        }
        for (const [type, name, file] of evidence) {
            const csv = base + '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
                doctype: type, fields: '["name"]', filters: JSON.stringify({ name }), file_format_type: 'CSV',
            });
            assert.match(await (await admin.request.get(csv)).text(), new RegExp(name));
            for (const actor of [restricted, guest]) {
                for (const route of [resource(type), resource(type, name), resource('File', file.name), base + file.file_url, csv]) {
                    assert.equal((await actor.request.get(route)).status(), 403, route);
                }
            }
        }
        await open(compliance, obligationName);
        await admin.getByRole('button', { name: 'Related Meetings', exact: true }).click();
        await admin.getByText(draft.title, { exact: true }).filter({ visible: true }).first().waitFor();
        await open(compliance, obligationName);
        await admin.getByRole('button', { name: 'Reminder History', exact: true }).click();
        await admin.waitForURL(/aintrix-compliance-reminder/);
        console.log('PASS overdue compliance review, meeting minutes, Task scope, history, private evidence and denial');
    } finally {
        await browser.close();
        process.exit(0);
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
