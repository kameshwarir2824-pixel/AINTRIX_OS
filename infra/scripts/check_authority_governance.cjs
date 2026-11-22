const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const principal = 'phase2-workflow-restricted@example.invalid';

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } })).status(), 200);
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

        await login(restricted, principal, 'restricted');

        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const options = data => ({ data, headers: { 'X-Frappe-CSRF-Token': csrf } });

        // 2. Group Authority Overview API (SRS §3.1: 13 domains)
        const overviewRes = await admin.request.get(base + '/api/method/aintrix_os.authority_governance.get_group_authority_overview');
        assert.equal(overviewRes.status(), 200);
        const overview = (await overviewRes.json()).message;
        assert.equal(overview.is_group_authority, true);
        assert.equal(overview.total_domains, 13);
        assert.equal(overview.domains.length, 13);

        const domainNames = overview.domains.map(d => d.name);
        assert.ok(domainNames.includes('All legal entities'));
        assert.ok(domainNames.includes('Consolidated and entity-level financial reports'));
        assert.ok(domainNames.includes('Venture performance'));
        assert.ok(domainNames.includes('CEO reporting'));
        assert.ok(domainNames.includes('KPIs'));
        assert.ok(domainNames.includes('Budgets'));
        assert.ok(domainNames.includes('Debts and repayments'));
        assert.ok(domainNames.includes('Agreements'));
        assert.ok(domainNames.includes('Approvals'));
        assert.ok(domainNames.includes('Projects'));
        assert.ok(domainNames.includes('Risks and blockers'));
        assert.ok(domainNames.includes('Meetings and decisions'));
        assert.ok(domainNames.includes('Audit records'));

        // 3. Negative Authorization (403 for restricted user and guest)
        assert.equal((await restricted.request.get(base + '/api/method/aintrix_os.authority_governance.get_group_authority_overview')).status(), 403);
        assert.equal((await guest.request.get(base + '/api/method/aintrix_os.authority_governance.get_group_authority_overview')).status(), 403);

        // 4. High-Value Dual Approval Workflow (SRS-CLAUSE-0036, 0037)
        // A. Standard transaction approval (single approval)
        const stdApprovalRes = await admin.request.post(
            base + '/api/method/aintrix_os.authority_governance.process_governed_transaction_approval',
            options({
                transaction_id: 'TX-PW-STD-01',
                transaction_type: 'Operational Expense',
                amount: 75000,
                notes: 'Playwright standard test transaction',
            })
        );
        assert.equal(stdApprovalRes.status(), 200);
        const stdData = (await stdApprovalRes.json()).message;
        assert.equal(stdData.status, 'APPROVED');
        assert.equal(stdData.dual_approval_required, false);
        assert.ok(stdData.primary_hash);
        assert.ok(stdData.decision_record);

        // B. High-value transaction without secondary approver (Pending Second Approval)
        const hvPendingRes = await admin.request.post(
            base + '/api/method/aintrix_os.authority_governance.process_governed_transaction_approval',
            options({
                transaction_id: 'TX-PW-HV-01',
                transaction_type: 'Capital Expenditure',
                amount: 1500000,
                notes: 'Playwright high-value test transaction',
            })
        );
        assert.equal(hvPendingRes.status(), 200);
        const hvPendingData = (await hvPendingRes.json()).message;
        assert.equal(hvPendingData.status, 'PENDING_SECOND_APPROVAL');
        assert.equal(hvPendingData.dual_approval_required, true);

        // C. Dual approval with distinct approvers
        const hvDualRes = await admin.request.post(
            base + '/api/method/aintrix_os.authority_governance.process_governed_transaction_approval',
            options({
                transaction_id: 'TX-PW-HV-02',
                transaction_type: 'Capital Expenditure',
                amount: 2000000,
                primary_approver: 'group-ceo-synthetic@example.invalid',
                secondary_approver: 'managing-director-synthetic@example.invalid',
                notes: 'Playwright joint high-value dual approval',
            })
        );
        assert.equal(hvDualRes.status(), 200);
        const hvDualData = (await hvDualRes.json()).message;
        assert.equal(hvDualData.status, 'APPROVED');
        assert.equal(hvDualData.dual_approval_required, true);
        assert.ok(hvDualData.primary_hash);
        assert.ok(hvDualData.secondary_hash);
        assert.ok(hvDualData.decision_record);

        // 5. Developer Maintenance Logging (SRS §28 Case 25 / SRS-CLAUSE-0663)
        const logRes = await admin.request.post(
            base + '/api/method/aintrix_os.authority_governance.log_developer_maintenance_action',
            options({
                action_type: 'Playwright Automated Verification',
                target_doctype: 'Aintrix Entity Profile',
                target_docname: 'WSC',
                details: { test_run: 'Milestone 12 Browser Verification', automated: true },
            })
        );
        assert.equal(logRes.status(), 200);
        const logData = (await logRes.json()).message;
        assert.equal(logData.status, 'LOGGED');
        assert.ok(logData.log_id);

        console.log('PASS: Group Authority visibility, dual approval, and governance isolation verified.');
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exit(1);
});
