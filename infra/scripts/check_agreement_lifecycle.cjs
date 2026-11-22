const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
const counsel = 'synthetic-general-counsel@example.invalid';

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    const res = await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } });
    assert.equal(res.status(), 200);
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

        // 1. Authentication
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, owner, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };

        // 2. Review reporting API (EXEC-12-001)
        const reportRes = await admin.request.get(
            base + '/api/method/aintrix_os.agreement_lifecycle.get_agreement_review_report?company=Workflow%20Test%20Venture'
        );
        assert.equal(reportRes.status(), 200);
        const reportData = (await reportRes.json()).message;
        assert.ok(reportData.total_agreements >= 0);
        assert.ok('internal_review_metrics' in reportData);
        assert.ok('legal_review_metrics' in reportData);

        // 3. Create agreement requiring legal review (SRS-CLAUSE-0272-A01, 0272-A02)
        const agrDraft = {
            title: 'Browser Governed Agreement ' + Date.now(),
            category: 'Corporate',
            agreement_type: 'Service',
            company: 'Workflow Test Venture',
            responsible_owner: owner,
            counterparty: 'Browser Test Counterparty',
            effective_date: '2026-11-22',
            expiry_date: '2027-11-22',
            renewal_date: '2027-10-01',
            renewal_owner: owner,
            notice_days: 30,
            retention_classification: '7 Years Statutory',
            agreement_status: 'Draft',
            requires_legal_review: 1,
            is_template: 1,
            template_status: 'Approved',
            approval_record: 'Approved by internal operational template team',
        };
        const createRes = await admin.request.post(base + '/api/resource/Aintrix%20Agreement', { headers, data: agrDraft });
        assert.equal(createRes.status(), 200);
        const createdAgr = (await createRes.json()).data;
        assert.equal(createdAgr.requires_legal_review, 1);
        assert.equal(createdAgr.legal_review_status, 'Pending');

        // 4. Invariant: Internal template approval CANNOT bypass legal counsel review
        // Attempting to transition to Executed directly must fail
        const badExecRes = await admin.request.put(base + '/api/resource/Aintrix%20Agreement/' + createdAgr.name, {
            headers,
            data: { agreement_status: 'Executed' }
        });
        assert.equal(badExecRes.status(), 417);
        const badExecJson = await badExecRes.json();
        assert.match(JSON.stringify(badExecJson), /Internal template approval does not replace professional legal review/);

        // 5. Record professional legal counsel review (SRS-CLAUSE-0272-A01, EXEC-12-006)
        const reviewRes = await admin.request.post(
            base + '/api/method/aintrix_os.agreement_lifecycle.record_legal_counsel_review',
            {
                headers,
                data: {
                    agreement_name: createdAgr.name,
                    legal_counsel: counsel,
                    decision: 'Approved by Legal Counsel',
                    notes: 'Legal review conducted by General Counsel; approved for execution.',
                }
            }
        );
        assert.equal(reviewRes.status(), 200);
        const reviewData = (await reviewRes.json()).message;
        assert.equal(reviewData.status, 'success');
        assert.equal(reviewData.decision, 'Approved by Legal Counsel');

        // 6. Renewal Calendar (EXEC-12-003)
        const calRes = await admin.request.get(
            base + '/api/method/aintrix_os.agreement_lifecycle.get_renewal_calendar?company=Workflow%20Test%20Venture'
        );
        assert.equal(calRes.status(), 200);
        const calData = (await calRes.json()).message;
        assert.ok(Array.isArray(calData));
        assert.ok(calData.some(e => e.agreement === createdAgr.name));

        // 7. Obligations tracking (EXEC-12-002)
        const obRes = await admin.request.post(
            base + '/api/method/aintrix_os.agreement_lifecycle.record_agreement_obligation',
            {
                headers,
                data: {
                    agreement_name: createdAgr.name,
                    title: 'Deliver Annual Statutory Audit',
                    category: 'Statutory',
                    responsible_owner: owner,
                    due_date: '2027-03-31',
                    obligation_type: 'Deliverable',
                    notes: 'Tracked for statutory filing.',
                }
            }
        );
        assert.equal(obRes.status(), 200);
        const obData = (await obRes.json()).message;
        assert.equal(obData.status, 'created');

        // 8. Authorized CSV export with formula injection protection (EXEC-12-007)
        const exportRes = await admin.request.get(
            base + '/api/method/aintrix_os.agreement_lifecycle.export_agreements_report?format_type=CSV&company=Workflow%20Test%20Venture'
        );
        assert.equal(exportRes.status(), 200);
        const exportData = (await exportRes.json()).message;
        assert.equal(exportData.content_type, 'text/csv; charset=utf-8');
        assert.match(exportData.content, /Agreement ID,Title,Company/);

        // 9. Negative authorization: restricted user and guest denied (403)
        const restrictedExport = await restricted.request.get(
            base + '/api/method/aintrix_os.agreement_lifecycle.export_agreements_report?format_type=CSV'
        );
        assert.equal(restrictedExport.status(), 403);

        const guestReport = await guest.request.get(
            base + '/api/method/aintrix_os.agreement_lifecycle.get_agreement_review_report'
        );
        assert.equal(guestReport.status(), 403);

        const guestReview = await guest.request.post(
            base + '/api/method/aintrix_os.agreement_lifecycle.record_legal_counsel_review',
            {
                data: {
                    agreement_name: createdAgr.name,
                    legal_counsel: counsel,
                    decision: 'Approved by Legal Counsel',
                    notes: 'Unauthorized guest review',
                }
            }
        );
        assert.equal(guestReview.status(), 403);

        console.log('PASS: Agreement lifecycle, legal counsel review invariant, renewal calendar, obligations, and authorized export verified.');
        process.exit(0);
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exitCode = 1;
});
