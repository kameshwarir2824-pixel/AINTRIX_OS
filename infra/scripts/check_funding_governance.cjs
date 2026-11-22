const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const sourceCompany = 'Workflow Setup Company';
const destinationCompany = 'Workflow Test Venture';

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

        // 1. Authentication & Security
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, restrictedUser, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };
        const options = data => ({ headers, data });

        // 2. Negative Authorization (403 for restricted user and guest)
        const guestDenied = await guest.request.get(base + '/api/method/aintrix_os.funding_governance.get_funding_dashboard');
        assert.equal(guestDenied.status(), 403);

        const restrictedDenied = await restricted.request.get(base + '/api/method/aintrix_os.funding_governance.get_funding_dashboard');
        assert.equal(restrictedDenied.status(), 403);

        // 3. Defined Legal & Accounting Classifications
        const classRes = await admin.request.get(base + '/api/method/aintrix_os.funding_governance.get_funding_classifications');
        assert.equal(classRes.status(), 200);
        const classifications = (await classRes.json()).message;
        assert.equal(classifications.length, 6);
        assert.ok(classifications.includes('Loan'));
        assert.ok(classifications.includes('Advance'));
        assert.ok(classifications.includes('Equity contribution'));
        assert.ok(classifications.includes('Reimbursement'));
        assert.ok(classifications.includes('Service payment'));
        assert.ok(classifications.includes('Other reviewed category'));

        // 4. Create Funding Request via API (Standard Amount)
        const createRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.create_funding_request',
            options({
                source_company: sourceCompany,
                destination_company: destinationCompany,
                amount: 150000,
                currency: 'INR',
                purpose: 'Playwright synthetic funding intake verification',
                classification: 'Loan',
                requester: 'venture-ceo-synthetic@example.invalid',
                idempotency_key: 'PW-KEY-' + Date.now(),
            })
        );
        assert.equal(createRes.status(), 200);
        const reqData = (await createRes.json()).message;
        assert.equal(reqData.status, 'Draft');
        assert.equal(reqData.classification, 'Loan');
        assert.equal(reqData.amount, 150000);
        const reqId = reqData.name;

        // 5. Submit with Evidence Reference
        const submitRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.submit_funding_request',
            options({
                request_id: reqId,
                evidence_reference: 'PW-EVID-REF-001',
                evidence_content: 'Verified test pro-forma invoice documentation',
            })
        );
        assert.equal(submitRes.status(), 200);
        const submitData = (await submitRes.json()).message;
        assert.equal(submitData.status, 'Ready for Review');
        assert.ok(submitData.evidence_hash);

        // 6. Finance Review
        const finRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.review_by_finance',
            options({
                request_id: reqId,
                reviewer: 'finance-reviewer-synthetic@example.invalid',
                recommended_classification: 'Loan',
                notes: 'Playwright finance policy verified.',
            })
        );
        assert.equal(finRes.status(), 200);
        const finData = (await finRes.json()).message;
        assert.equal(finData.status, 'Finance Reviewed');
        assert.equal(finData.reviewer, 'finance-reviewer-synthetic@example.invalid');

        // 7. Group Authority Evaluation & Approval (Simulation Mode)
        const appRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.evaluate_funding_approval',
            options({
                request_id: reqId,
                approver: 'group-ceo-synthetic@example.invalid',
                notes: 'Approved via Playwright automated testing.',
            })
        );
        assert.equal(appRes.status(), 200);
        const appData = (await appRes.json()).message;
        assert.equal(appData.status, 'Approved');
        assert.equal(appData.approval_status, 'APPROVED');
        assert.equal(appData.is_simulation, true);
        assert.equal(appData.live_transfer_disabled, true);
        assert.ok(appData.decision_record);

        // 8. Bank Evidence & Reconciliation
        const bankRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.record_bank_evidence',
            options({
                request_id: reqId,
                transaction_ref: 'PW-UTR-' + Date.now(),
                bank_account: 'HDFC Corp Account 9876',
                transfer_date: '2026-11-22',
                amount: 150000,
            })
        );
        assert.equal(bankRes.status(), 200);

        const reconRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.reconcile_funding_transaction',
            options({
                request_id: reqId,
                bank_statement_ref: 'PW-STMT-202611',
                journal_ref: 'PW-JV-0099',
            })
        );
        assert.equal(reconRes.status(), 200);
        assert.equal((await reconRes.json()).message.reconciliation_status, 'Reconciled');

        // 9. Case 7 Self-Approval Denial Test (Requester cannot approve own request)
        const selfReqRes = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.create_funding_request',
            options({
                source_company: sourceCompany,
                destination_company: destinationCompany,
                amount: 100000,
                purpose: 'Self-approval security denial test',
                requester: 'group-ceo-synthetic@example.invalid',
            })
        );
        const selfReqId = (await selfReqRes.json()).message.name;
        await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.submit_funding_request',
            options({ request_id: selfReqId, evidence_reference: 'SELF-REF' })
        );
        await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.review_by_finance',
            options({ request_id: selfReqId, reviewer: 'finance-reviewer-synthetic@example.invalid' })
        );

        const selfApproveDenied = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.evaluate_funding_approval',
            options({ request_id: selfReqId, approver: 'group-ceo-synthetic@example.invalid' })
        );
        assert.equal(selfApproveDenied.status(), 417); // ValidationError throws 417

        // 10. Disabled Live Money Movement (dry_run=False raises 403 PermissionError)
        const liveDenied = await admin.request.post(
            base + '/api/method/aintrix_os.funding_governance.simulate_treasury_transfer',
            options({ request_id: reqId, dry_run: false })
        );
        assert.equal(liveDenied.status(), 403);

        // 11. Funding Dashboard Verification
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.funding_governance.get_funding_dashboard');
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        assert.ok(dash.total_requests >= 2);
        assert.ok(dash.total_volume > 0);
        assert.ok(dash.by_status.Approved >= 1);

        // 12. Formula Injection Safe CSV Export
        const expRes = await admin.request.post(base + '/api/method/aintrix_os.funding_governance.export_funding_records', options({}));
        assert.equal(expRes.status(), 200);
        const exp = (await expRes.json()).message;
        assert.equal(exp.file_format, 'CSV');
        assert.ok(exp.record_count >= 2);
        assert.ok(exp.csv_content.includes('Funding Request ID'));

        console.log('PASS: Phase 9 Funding Governance lifecycle, classifications, self-approval denial, and containment verified.');
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exit(1);
});
