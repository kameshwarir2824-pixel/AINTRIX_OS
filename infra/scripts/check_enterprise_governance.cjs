const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';
const targetCompany = 'Demo Venture Alpha';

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
        await admin.goto(base + '/desk', { waitUntil: 'domcontentloaded', timeout: 45000 });
        await admin.waitForFunction(() => window.frappe?.boot, null, { timeout: 45000 });
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, restrictedUser, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };
        const postHeaders = { 'X-Frappe-CSRF-Token': csrf, 'Content-Type': 'application/json' };

        // 2. Negative Authorization (403 for guest and restricted user)
        const guestDashDenied = await guest.request.get(base + '/api/method/aintrix_os.enterprise_governance.get_enterprise_dashboard', {
            params: { company },
        });
        assert.equal(guestDashDenied.status(), 403);

        const restrictedDashDenied = await restricted.request.get(base + '/api/method/aintrix_os.enterprise_governance.get_enterprise_dashboard', {
            params: { company },
        });
        assert.equal(restrictedDashDenied.status(), 403);

        const guestObDenied = await guest.request.post(base + '/api/method/aintrix_os.enterprise_governance.create_compliance_obligation', {
            data: { company, obligation_name: 'Unauthorized Ob', category: 'GST returns', due_date: '2027-01-01' },
            headers: postHeaders,
        });
        assert.equal(guestObDenied.status(), 403);

        const restrictedPlanDenied = await restricted.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_continuity_plan', {
            data: { company, scenario_type: 'Data loss', description: 'Unauthorized Plan' },
            headers: postHeaders,
        });
        assert.equal(restrictedPlanDenied.status(), 403);

        const restrictedResDenied = await restricted.request.post(base + '/api/method/aintrix_os.enterprise_governance.request_resource_allocation', {
            data: { requesting_venture: company, requested_amount: 5000.0 },
            headers: postHeaders,
        });
        assert.equal(restrictedResDenied.status(), 403);

        const restrictedExportDenied = await restricted.request.get(base + '/api/method/aintrix_os.enterprise_governance.export_enterprise_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(restrictedExportDenied.status(), 403);

        // 3. M17 Compliance Obligations & Reminders (SRS-0417 to 0439, EXEC-14-001 to 004)
        const obRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.create_compliance_obligation', {
            data: {
                company,
                obligation_name: 'Advance Income Tax Q3 Instalment',
                category: 'Income tax deadlines',
                responsible_person: 'workflow-user-alpha@example.invalid',
                due_date: '2026-12-15',
                required_documents: ['Advance Tax Computation Sheet', 'Bank Challan 280'],
                external_professional: 'Tax Advisory Associates',
            },
            headers: postHeaders,
        });
        assert.equal(obRes.status(), 200);
        const ob = (await obRes.json()).message;
        assert.equal(ob.company, company);
        assert.equal(ob.category, 'Income tax deadlines');
        assert.equal(ob.status, 'Pending');

        // Status update with completion evidence (SRS-0437)
        const upRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.update_compliance_status', {
            data: {
                obligation_id: ob.obligation_id,
                new_status: 'Filed',
                completion_evidence: 'CHALLAN-IT-2026-Q3.pdf',
                notes: 'Deposited and verified on statutory portal',
            },
            headers: postHeaders,
        });
        assert.equal(upRes.status(), 200);
        const up = (await upRes.json()).message;
        assert.equal(up.status, 'Filed');
        assert.equal(up.completion_evidence, 'CHALLAN-IT-2026-Q3.pdf');

        // Reminders & Overdue Escalation (SRS-0438, EXEC-14-002, 004)
        const remRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.generate_compliance_reminders', {
            data: { company, horizon_days: 30 },
            headers: postHeaders,
        });
        assert.equal(remRes.status(), 200);
        const remData = (await remRes.json()).message;
        assert.ok(typeof remData.reminders_generated_count === 'number');

        // 4. M20 Business Continuity & Critical Incidents (SRS-0478 to 0500, EXEC-14-009 to 012)
        const planRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_continuity_plan', {
            data: {
                company,
                scenario_type: 'Cybersecurity incident',
                description: 'End-to-end credential revocation and isolated restore plan',
                severity: 'Critical',
                critical_process_dependencies: ['Identity Provider', 'Payment Engine'],
                immediate_mitigation: 'Block rogue egress traffic and activate KMS failover',
                backup_resources: ['Offline HSM backup', 'Disaster Recovery Cold Cluster'],
                readiness_score: 94.0,
            },
            headers: postHeaders,
        });
        assert.equal(planRes.status(), 200);
        const plan = (await planRes.json()).message;
        assert.equal(plan.company, company);
        assert.equal(plan.readiness_score, 94.0);

        // Record Critical Incident (SRS-0659-A02)
        const incRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_critical_incident', {
            data: {
                company,
                scenario_type: 'Cybersecurity incident',
                summary: 'Anomalous token generation detected on auxiliary API gateway',
                severity: 'Critical',
            },
            headers: postHeaders,
        });
        assert.equal(incRes.status(), 200);
        const inc = (await incRes.json()).message;
        assert.equal(inc.status, 'Active Response');
        assert.equal(inc.escalation_level, 'Level 3: Group Authority & Emergency Response');

        // Continuity Exercise Outcome (EXEC-14-011)
        const exRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_exercise_outcome', {
            data: {
                plan_id: plan.plan_id,
                exercise_name: 'Quarterly Security Drill',
                exercise_outcome: 'Passed',
                lessons_learned: 'Cold cluster recovered within 9 minutes.',
            },
            headers: postHeaders,
        });
        assert.equal(exRes.status(), 200);
        const ex = (await exRes.json()).message;
        assert.equal(ex.outcome, 'Passed');

        // 5. M23 Resource Allocation & Strict Invariant (SRS-0537 to 0555)
        const reqRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.request_resource_allocation', {
            data: {
                requesting_venture: company,
                requested_amount: 180000.0,
                business_justification: 'GPU compute infrastructure expansion for AI models',
                expected_return: '40% ARR growth',
                strategic_importance: 'High',
                risk: 'Low',
            },
            headers: postHeaders,
        });
        assert.equal(reqRes.status(), 200);
        const reqData = (await reqRes.json()).message;
        assert.equal(reqData.requested_amount, 180000.0);
        assert.equal(reqData.status, 'Submitted');

        // Approve Resource Allocation
        const appRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.approve_resource_allocation', {
            data: {
                request_id: reqData.request_id,
                allocated_amount: 180000.0,
                approver: 'group-ceo-synthetic@example.invalid',
            },
            headers: postHeaders,
        });
        assert.equal(appRes.status(), 200);
        const appData = (await appRes.json()).message;
        assert.equal(appData.status, 'Approved');
        assert.equal(appData.capital_allocated, 180000.0);

        // Strict Invariant Proof (SRS-0555-A01 to A04): Automatic funds transfer between entities is PROHIBITED
        const transRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.attempt_automatic_inter_entity_transfer', {
            data: {
                from_company: company,
                to_company: targetCompany,
                amount: 75000.0,
            },
            headers: postHeaders,
        });
        // Must fail with 417 Expectation Failed / ValidationError
        assert.equal(transRes.status(), 417);

        // 6. Working Calendar & Capacity Conflicts (EXEC-07-001 to 015)
        const calRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.configure_working_calendar', {
            data: {
                company,
                calendar_name: 'Core Operations Calendar',
                working_days: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
                daily_hours: 8.0,
                department: 'Engineering',
            },
            headers: postHeaders,
        });
        assert.equal(calRes.status(), 200);
        const cal = (await calRes.json()).message;
        assert.equal(cal.daily_hours, 8.0);

        const confRes = await admin.request.get(base + '/api/method/aintrix_os.enterprise_governance.check_capacity_conflict', {
            params: {
                calendar_id: cal.calendar_id,
                allocated_hours: 12.0,
            },
            headers,
        });
        assert.equal(confRes.status(), 200);
        const conf = (await confRes.json()).message;
        assert.equal(conf.conflict, true);
        assert.equal(conf.overlap_detected, true);

        // 7. Meeting Actions & Decisions (EXEC-14-005 to 008)
        const actRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_meeting_action', {
            data: {
                company,
                title: 'Review supplier SLA breach report',
                responsible_person: 'workflow-user-alpha@example.invalid',
                meeting_title: 'Executive Ops Sync',
            },
            headers: postHeaders,
        });
        assert.equal(actRes.status(), 200);
        const act = (await actRes.json()).message;
        assert.equal(act.company, company);
        assert.equal(act.status, 'Pending');

        const decRes = await admin.request.post(base + '/api/method/aintrix_os.enterprise_governance.record_meeting_decision', {
            data: {
                company,
                decision_summary: 'Approved enterprise business continuity framework',
                meeting_type: 'Board Meeting',
                attachment_ref: '/private/files/bcp_board_approved.pdf',
            },
            headers: postHeaders,
        });
        assert.equal(decRes.status(), 200);
        const dec = (await decRes.json()).message;
        assert.equal(dec.company, company);
        assert.equal(dec.is_private, true);

        // 8. Enterprise Dashboard & CSV Export (EXEC-07-016, 017, EXEC-14-013, 014)
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.enterprise_governance.get_enterprise_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        const hero = dash.heroFigures || dash.hero_figures;
        assert.ok(hero.pending_compliance);
        assert.ok(hero.overdue_compliance);
        assert.ok(hero.continuity_readiness);
        assert.ok(hero.allocated_capital);
        assert.ok(dash.provenance.contentHash);
        assert.ok(typeof dash.provenance.freshnessSeconds === 'number');

        // CSV Export
        const expRes = await admin.request.get(base + '/api/method/aintrix_os.enterprise_governance.export_enterprise_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(expRes.status(), 200);
        const csvContent = await expRes.text();
        assert.ok(csvContent.includes('Pending Compliance Obligations'));
        assert.ok(csvContent.includes('Continuity Readiness Score'));
        assert.ok(csvContent.includes('Allocated Venture Capital'));

        console.log('PASS: Phase 14 Enterprise Governance Playwright verification.');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error('FAIL:', err);
    process.exit(1);
});
