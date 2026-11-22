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
        const guestDenied = await guest.request.get(base + '/api/method/aintrix_os.strategy_governance.get_strategy_dashboard', {
            params: { company },
        });
        assert.equal(guestDenied.status(), 403);

        const restrictedDenied = await restricted.request.get(base + '/api/method/aintrix_os.strategy_governance.get_strategy_dashboard', {
            params: { company },
        });
        assert.equal(restrictedDenied.status(), 403);

        const guestCreateDenied = await guest.request.post(base + '/api/method/aintrix_os.strategy_governance.create_strategic_goal', {
            data: { company, title: 'Unauthorized Goal' },
            headers: postHeaders,
        });
        assert.equal(guestCreateDenied.status(), 403);

        const restrictedKpiDenied = await restricted.request.post(base + '/api/method/aintrix_os.strategy_governance.define_atomic_kpi', {
            data: { company, name: 'Unauthorized KPI' },
            headers: postHeaders,
        });
        assert.equal(restrictedKpiDenied.status(), 403);

        const restrictedExportDenied = await restricted.request.get(base + '/api/method/aintrix_os.strategy_governance.export_strategy_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(restrictedExportDenied.status(), 403);

        // 3. Goal Hierarchy & 5 Cadence Levels (SRS-0111 to 0127)
        const annualGoalRes = await admin.request.post(base + '/api/method/aintrix_os.strategy_governance.create_strategic_goal', {
            data: {
                company,
                title: 'Playwright Annual Strategic Goal',
                description: 'Full year enterprise milestone',
                cadence: 'Annual',
                responsible_owner: 'admin.strat@example.invalid',
                target_date: '2027-11-20',
                expected_outcome: 'Deliver milestone',
                measurement_criteria: 'Criteria verified',
                budget: 80000.0,
                supporting_team: ['team-a@example.invalid'],
                dependencies: ['DEP-A'],
                risks: ['RISK-A'],
                progress: 50.0,
                evidence: 'DOC-PLAYWRIGHT-01',
            },
            headers: postHeaders,
        });
        assert.equal(annualGoalRes.status(), 200);
        const annualGoal = (await annualGoalRes.json()).message;
        assert.equal(annualGoal.cadence, 'Annual');
        assert.equal(annualGoal.company, company);
        assert.equal(annualGoal.budget, 80000.0);

        // 4. Group Authority Priority Assignment & Operational Translation (SRS-0128, 0129)
        const priorityRes = await admin.request.post(base + '/api/method/aintrix_os.strategy_governance.assign_strategic_priority', {
            data: {
                company,
                venture_ceo: 'ceo.strat@example.invalid',
                priority_title: 'Playwright Top Priority',
                priority_description: 'Priority from Group Authority',
                target_date: '2027-11-20',
                expected_outcome: 'High growth',
                measurement_criteria: 'Growth KPI',
                budget: 100000.0,
            },
            headers: postHeaders,
        });
        assert.equal(priorityRes.status(), 200);
        const priority = (await priorityRes.json()).message;
        assert.equal(priority.cadence, 'Annual');

        const translateRes = await admin.request.post(base + '/api/method/aintrix_os.strategy_governance.translate_to_operational_goals', {
            data: {
                parent_goal_id: priority.goal_id,
                operational_goals: [
                    { title: 'Sub-goal sprint 1', cadence: 'Weekly', budget: 15000.0 },
                ],
                venture_ceo: 'ceo.strat@example.invalid',
            },
            headers: postHeaders,
        });
        assert.equal(translateRes.status(), 200);
        const subgoals = (await translateRes.json()).message;
        assert.equal(subgoals.length, 1);
        assert.equal(subgoals[0].parent_goal, priority.goal_id);

        // 5. Atomic KPI Definition across 4 Categories (SRS-0130 to 0138)
        const kpiCategories = ['Financial', 'Operational', 'Leadership', 'Product Performance'];
        let lastKpiId = null;
        for (const cat of kpiCategories) {
            const kpiRes = await admin.request.post(base + '/api/method/aintrix_os.strategy_governance.define_atomic_kpi', {
                data: {
                    name: `Playwright ${cat} KPI`,
                    category: cat,
                    definition: `Def for ${cat}`,
                    formula: 'A / B',
                    unit: '%',
                    target: 85.0,
                    direction: 'At Least',
                    frequency: 'Monthly',
                    responsible_owner: 'kpi.owner@example.invalid',
                    company,
                },
                headers: postHeaders,
            });
            assert.equal(kpiRes.status(), 200);
            const kpiData = (await kpiRes.json()).message;
            assert.equal(kpiData.category, cat);
            lastKpiId = kpiData.kpi_id;
        }

        // 6. Traceable KPI Observations & Outcome Evaluations (SRS-0139 to 0147)
        const obsRes = await admin.request.post(base + '/api/method/aintrix_os.strategy_governance.record_kpi_observation', {
            data: {
                kpi_id: lastKpiId,
                period_start: '2026-10-01',
                period_end: '2026-10-31',
                actual_value: 92.5,
                evidence_reference: 'EVID-PW-01',
                notes: 'Exceeded target',
            },
            headers: postHeaders,
        });
        assert.equal(obsRes.status(), 200);
        const obs = (await obsRes.json()).message;
        assert.equal(obs.outcome, 'Exceeded');
        assert.equal(obs.actual_value, 92.5);

        // 7. Strategy Dashboard & Hero Figures (EXEC-06-013, 014)
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.strategy_governance.get_strategy_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        assert.equal(dash.company, company);
        assert.ok(dash.hero_figures, 'Hero figures must exist');
        assert.ok(dash.hero_figures.total_strategic_goals, 'total_strategic_goals figure must exist');
        assert.ok(dash.hero_figures.achievement_rate, 'achievement_rate figure must exist');
        assert.ok(dash.provenance, 'provenance badge must exist');
        assert.ok(dash.provenance.contentHash, 'provenance contentHash must exist');

        // 8. Formula-safe CSV Export
        const exportRes = await admin.request.get(base + '/api/method/aintrix_os.strategy_governance.export_strategy_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(exportRes.status(), 200);
        const csvContent = await exportRes.text();
        assert.ok(csvContent.includes('Total Strategic Goals'), 'CSV must contain headers and metrics');
        assert.ok(!csvContent.startsWith('='), 'CSV must be sanitized against formula injection');

        console.log('ALL PLAYWRIGHT STRATEGY & KPI GOVERNANCE CHECKS PASSED!');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error('Playwright strategy test failed:', err);
    process.exit(1);
});
