const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';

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
        const postHeaders = { 'X-Frappe-CSRF-Token': csrf, 'Content-Type': 'application/json' };

        // 2. Negative Authorization (403 for guest and restricted user)
        const guestDenied = await guest.request.get(base + '/api/method/aintrix_os.operations_governance.get_operations_dashboard', {
            params: { company },
        });
        assert.equal(guestDenied.status(), 403);

        const restrictedDenied = await restricted.request.get(base + '/api/method/aintrix_os.operations_governance.get_operations_dashboard', {
            params: { company },
        });
        assert.equal(restrictedDenied.status(), 403);

        const guestTaskDenied = await guest.request.post(base + '/api/method/aintrix_os.operations_governance.create_task', {
            data: { company, title: 'Unauthorized Task' },
            headers: postHeaders,
        });
        assert.equal(guestTaskDenied.status(), 403);

        const restrictedIssueDenied = await restricted.request.post(base + '/api/method/aintrix_os.operations_governance.record_operations_issue', {
            data: { company, kind: 'Blocker', title: 'Unauthorized Blocker' },
            headers: postHeaders,
        });
        assert.equal(restrictedIssueDenied.status(), 403);

        const restrictedExportDenied = await restricted.request.get(base + '/api/method/aintrix_os.operations_governance.export_operations_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(restrictedExportDenied.status(), 403);

        // 3. Task Management (M11 - SRS-0293 to 0311)
        const t1Res = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.create_task', {
            data: {
                company,
                title: 'Playwright Setup Prerequisite',
                description: 'Initial pipeline bootstrap task',
                owner: 'eng.lead@example.invalid',
                priority: 'High',
                status: 'In progress',
            },
            headers: postHeaders,
        });
        assert.equal(t1Res.status(), 200);
        const t1 = (await t1Res.json()).message;
        assert.equal(t1.company, company);
        assert.equal(t1.status, 'In progress');

        // Task 2 depends on Task 1 (EXEC-09-009)
        const t2Res = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.create_task', {
            data: {
                company,
                title: 'Playwright Deploy Feature',
                description: 'Follow-up deployment task',
                owner: 'eng.dev@example.invalid',
                priority: 'Critical',
                status: 'In progress',
                dependencies: [t1.task_id],
            },
            headers: postHeaders,
        });
        assert.equal(t2Res.status(), 200);
        const t2 = (await t2Res.json()).message;

        // Completing T1 allows T2 to complete
        const doneT1 = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.update_task_status', {
            data: { task_id: t1.task_id, new_status: 'Completed' },
            headers: postHeaders,
        });
        assert.equal(doneT1.status(), 200);

        const doneT2 = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.update_task_status', {
            data: { task_id: t2.task_id, new_status: 'Completed', evidence: 'EVID-DEPLOY-PASS' },
            headers: postHeaders,
        });
        assert.equal(doneT2.status(), 200);
        assert.equal((await doneT2.json()).message.status, 'Completed');

        // 4. M12 Operations Issues: Risk, Blocker, Incident (SRS-0313 to 0329)
        const issueKinds = ['Risk', 'Blocker', 'Incident'];
        let testIssueId = null;
        for (const k of issueKinds) {
            const issueRes = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.record_operations_issue', {
                data: {
                    kind: k,
                    title: `Playwright ${k} Issue`,
                    description: `Detailed report for ${k}`,
                    company,
                    owner: 'risk.ops@example.invalid',
                    severity: 'High',
                    financial_impact: 20000.0,
                    operational_impact: 'Minor delay',
                    escalation_level: 'Level 1: Department Head',
                    task_id: t1.task_id,
                },
                headers: postHeaders,
            });
            assert.equal(issueRes.status(), 200);
            const issData = (await issueRes.json()).message;
            assert.equal(issData.kind, k);
            testIssueId = issData.issue_id;
        }

        // 5. Mitigation, Resolution & Reopen Lifecycle (EXEC-09-006 to 012)
        const mitRes = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.assign_mitigation', {
            data: {
                issue_id: testIssueId,
                mitigation_strategy: 'Deploy load-balancer patch',
                assigned_to: 'eng.patch@example.invalid',
            },
            headers: postHeaders,
        });
        assert.equal(mitRes.status(), 200);

        const resolveRes = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.resolve_operations_issue', {
            data: {
                issue_id: testIssueId,
                resolution_summary: 'Patch verified under stress test',
                resolution_evidence: 'EVID-LOAD-TEST-2026',
            },
            headers: postHeaders,
        });
        assert.equal(resolveRes.status(), 200);
        assert.equal((await resolveRes.json()).message.status, 'Resolved');

        const reopenRes = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.reopen_operations_issue', {
            data: {
                issue_id: testIssueId,
                reopen_reason: 'Edge case recurrence in secondary cluster',
            },
            headers: postHeaders,
        });
        assert.equal(reopenRes.status(), 200);
        assert.equal((await reopenRes.json()).message.status, 'Reopened');

        // 6. M16 Product Portfolio Governance (SRS-0396 to 0416)
        const prodRes = await admin.request.post(base + '/api/method/aintrix_os.operations_governance.register_portfolio_product', {
            data: {
                product_name: 'CREO',
                product_code: 'CREO',
                company,
                product_owner: 'prod.creo@example.invalid',
                problem_statement: 'Next-gen generative creator workstation',
                target_market: 'Creative Agencies',
                business_model: 'Subscription Tier',
                budget: 500000.0,
                revenue_target: 2000000.0,
                current_status: 'Development',
                progress: 75.0,
                spending: 220000.0,
                business_potential: 'Strategic',
            },
            headers: postHeaders,
        });
        assert.equal(prodRes.status(), 200);
        const prod = (await prodRes.json()).message;
        assert.equal(prod.product_name, 'CREO');
        assert.equal(prod.progress, 75.0);

        // 7. Operations Dashboard & Hero Figures
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.operations_governance.get_operations_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        assert.equal(dash.company, company);
        assert.ok(dash.hero_figures.total_tasks, 'total_tasks hero figure must exist');
        assert.ok(dash.hero_figures.open_blockers, 'open_blockers hero figure must exist');
        assert.ok(dash.provenance.contentHash, 'provenance contentHash must exist');

        // 8. Unified Search & Formula-Safe CSV Export
        const searchRes = await admin.request.get(base + '/api/method/aintrix_os.operations_governance.search_operations', {
            params: { company, query: 'Playwright' },
            headers,
        });
        assert.equal(searchRes.status(), 200);
        assert.ok((await searchRes.json()).message.total_matches >= 1, 'Search must match registered items');

        const exportRes = await admin.request.get(base + '/api/method/aintrix_os.operations_governance.export_operations_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(exportRes.status(), 200);
        const csvContent = await exportRes.text();
        assert.ok(csvContent.includes('Total Tasks'), 'CSV must contain metrics');
        assert.ok(!csvContent.startsWith('='), 'CSV must be sanitized against formula injection');

        console.log('ALL PLAYWRIGHT OPERATIONS GOVERNANCE CHECKS PASSED!');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error('Playwright operations test failed:', err);
    process.exit(1);
});
