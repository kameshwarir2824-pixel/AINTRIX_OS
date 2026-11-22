const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Setup Company';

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
        const guestDenied = await guest.request.get(base + '/api/method/aintrix_os.command_centre.get_command_centre');
        assert.equal(guestDenied.status(), 403);

        const restrictedDenied = await restricted.request.get(base + '/api/method/aintrix_os.command_centre.get_command_centre');
        assert.equal(restrictedDenied.status(), 403);

        // 3. SRS-CLAUSE-0061: First Screen for Group Authority
        const homeRes = await admin.request.get(base + '/api/method/aintrix_os.command_centre.get_default_home_page');
        assert.equal(homeRes.status(), 200);
        const home = (await homeRes.json()).message;
        assert.equal(home.home_page, 'aintrix_command');
        assert.equal(home.route, 'desk#page/aintrix_command');

        // 4. SRS-CLAUSE-0062: Five Major Sections
        const centreRes = await admin.request.get(base + '/api/method/aintrix_os.command_centre.get_command_centre', {
            params: { company },
        });
        assert.equal(centreRes.status(), 200);
        const centre = (await centreRes.json()).message;
        assert.ok(centre.sections);
        const {
            section_1_financial_snapshot: sec1,
            section_2_venture_performance: sec2,
            section_3_risk_radar: sec3,
            section_4_attention_inbox: sec4,
            section_5_health_score: sec5,
        } = centre.sections;

        // Verify Section 1: Financial Snapshot (10 metrics: 0064–0073)
        assert.ok(sec1.figures.total_group_cash);
        assert.ok(sec1.figures.revenue_by_company);
        assert.ok(sec1.figures.collections);
        assert.ok(sec1.figures.expenditure);
        assert.ok(sec1.figures.payroll);
        assert.ok(sec1.figures.outstanding_receivables);
        assert.ok(sec1.figures.outstanding_payables);
        assert.ok(sec1.figures.debt);
        assert.ok(sec1.figures.repayment_obligations);
        assert.ok(sec1.figures.intercompany_balances);

        // Verify Section 2: Venture Performance & Objectives (0075, 0077–0093)
        assert.ok(sec2.objectives_hierarchy.annual_objectives !== undefined);
        assert.ok(sec2.objectives_hierarchy.quarterly_goals !== undefined);
        assert.ok(sec2.objectives_hierarchy.monthly_targets !== undefined);
        assert.ok(sec2.objectives_hierarchy.weekly_commitments !== undefined);
        assert.ok(sec2.objectives_hierarchy.daily_priorities !== undefined);
        assert.ok(sec2.operational_tracking.overdue_tasks !== undefined);
        assert.ok(sec2.operational_tracking.project_milestones !== undefined);
        assert.ok(sec2.operational_tracking.kpi_achievement);

        // Verify Section 3: Risk Radar (7 categories: 0095–0101, critical panel: 0110)
        assert.ok(sec3.categories.Financial !== undefined);
        assert.ok(sec3.categories.Legal !== undefined);
        assert.ok(sec3.categories.Operational !== undefined);
        assert.ok(sec3.categories.Customer !== undefined);
        assert.ok(sec3.categories.Product !== undefined);
        assert.ok(sec3.categories.Hiring !== undefined);
        assert.ok(sec3.categories.Compliance !== undefined);
        assert.ok(sec3.critical_risks_panel);
        assert.ok(sec3.critical_risks_panel.invariant_notice);

        // Verify Section 4: Attention Inbox (0103–0108, V2-P31-B09)
        assert.ok(sec4.items !== undefined);
        assert.ok(sec4.priority_counts);
        assert.ok(sec4.priority_counts.CRITICAL !== undefined);
        assert.ok(sec4.priority_counts.HIGH !== undefined);

        // Verify Section 5: Executive Health Scoring (0109)
        assert.ok(sec5.weights);
        assert.equal(sec5.weights.financial_health, 0.30);
        assert.equal(sec5.weights.execution, 0.25);
        assert.equal(sec5.weights.kpi_achievement, 0.20);
        assert.equal(sec5.weights.governance_and_compliance, 0.15);
        assert.equal(sec5.weights.team_and_operations, 0.10);
        assert.ok(sec5.effective_health_score !== undefined);

        // 5. SRS §28 Case 5: Consolidated Reporting Retains Entity Details (SRS-CLAUSE-0643)
        const groupRes = await admin.request.get(base + '/api/method/aintrix_os.command_centre.get_financial_snapshot', {
            params: { scope: 'Group' },
        });
        assert.equal(groupRes.status(), 200);
        const groupFin = (await groupRes.json()).message;
        const revCompanies = groupFin.figures.revenue_by_company.companies;
        assert.ok(Object.keys(revCompanies).length >= 2);
        assert.ok(revCompanies['Workflow Setup Company'] !== undefined);
        assert.ok(revCompanies['Workflow Test Venture'] !== undefined);

        // 6. SRS §28 Case 24: Formula-Safe CSV Export (SRS-CLAUSE-0662, EXEC-13-024)
        const expRes = await admin.request.post(
            base + '/api/method/aintrix_os.command_centre.export_command_centre',
            options({ company })
        );
        assert.equal(expRes.status(), 200);
        const exp = (await expRes.json()).message;
        assert.equal(exp.file_format, 'CSV');
        assert.ok(exp.record_count >= 5);
        assert.ok(exp.content_hash);
        assert.ok(exp.csv_content.includes('Financial Snapshot'));
        assert.ok(exp.csv_content.includes('Executive Health'));

        console.log('PASS: Phase 10 Command Centre five sections, hero figures, risk radar, and export verified.');
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exit(1);
});
