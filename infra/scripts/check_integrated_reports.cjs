const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const owner = 'phase2-workflow-restricted@example.invalid';
const command = 'aintrix_command.aintrix_command.get_summary';
const budget = 'aintrix_budget_inspection.aintrix_budget_inspection.compare';
const kpi = 'aintrix_kpi_portfolio.aintrix_kpi_portfolio.get_portfolio';
const operations = 'aintrix_operations.aintrix_operations.get_operations';
const access = 'aintrix_access_review.aintrix_access_review.get_review';
const search = 'aintrix_search.aintrix_search.lookup';
const api = method => base + '/api/method/aintrix_os.aintrix_os.page.' + method;

async function login(page, usr, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function selectCompany(page) {
    await page.locator('input[data-fieldname="company"]:visible').fill(company);
    await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
}

async function setDates(page, from, to) {
    for (const [field, value] of [['from_date', from], ['to_date', to]]) {
        const locator = page.locator('input[data-fieldname="' + field + '"]:visible');
        const display = await page.evaluate(date => frappe.datetime.str_to_user(date), value);
        await locator.fill(display);
        await locator.press('Tab');
    }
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
        const identityResponse = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identityResponse.status(), 200);
        const identity = (await identityResponse.json()).message;
        assert.equal(identity.role, 'disposable-synthetic');
        assert.equal(identity.baseline_distinct, true);
        await login(restricted, owner, 'restricted');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const create = async (type, data, expected = 200) => {
            const response = await admin.request.post(base + '/api/resource/' + encodeURIComponent(type), { headers, data });
            const result = await response.json();
            assert.equal(response.status(), expected, result.exception || type);
            return result.data;
        };
        const query = async (method, params) => {
            const response = await admin.request.get(api(method), { params });
            const result = await response.json();
            assert.equal(response.status(), 200, result.exception || method);
            return result.message;
        };
        const all = await query(command, { scope: 'Group' });
        assert.equal(all.scope, 'Group');
        const groupProfiles = all.panels.find(panel => panel.doctype === 'Aintrix Entity Profile');
        assert.equal(groupProfiles.count, 2);
        const dated = await query(command, { company, from_date: '1900-01-01', to_date: '1900-01-02' });
        assert.ok(dated.panels.every(panel => panel.count === 0));
        const badRange = await admin.request.get(api(command), { params: { company, from_date: '2027-01-02', to_date: '2027-01-01' } });
        assert.equal(badRange.status(), 417);
        await admin.goto(base + '/desk/aintrix-command');
        await admin.locator('select[data-fieldname="scope"]:visible').selectOption('Group');
        await admin.getByRole('button', { name: 'Entity profiles (2)', exact: true }).waitFor();
        await setDates(admin, '1900-01-01', '1900-01-02');
        await admin.getByRole('button', { name: 'Entity profiles (0)', exact: true }).waitFor();

        const estimates = { company, from_date: '2090-01-01', to_date: '2101-12-31' };
        const comparisons = await query(budget, estimates);
        assert.ok(comparisons.some(row => row.version_number > 1));
        assert.ok(comparisons.every(row => row.expense_entries === 0 && row.expense_actual === null
            && row.diagnostic_actual_variance === null));
        await admin.goto(base + '/desk/aintrix-budget-inspection');
        await selectCompany(admin);
        await setDates(admin, estimates.from_date, estimates.to_date);
        await admin.getByRole('button', { name: 'Compare', exact: true }).click();
        await admin.getByText('NO ACTUAL DATA', { exact: true }).first().waitFor();
        const glParams = { company, from_date: '2026-01-01', to_date: '2026-12-31' };
        const glMethod = 'aintrix_accounting.aintrix_accounting.get_ledger';
        const gl = await query(glMethod, glParams);
        assert.deepEqual(gl.rows, []);
        assert.equal(gl.net, null);
        await admin.goto(base + '/desk/aintrix-accounting');
        await selectCompany(admin);
        await setDates(admin, glParams.from_date, glParams.to_date);
        await admin.getByRole('button', { name: 'Inspect GL', exact: true }).click();
        await admin.getByText('NO NATIVE GL DATA in the selected period.', { exact: true }).waitFor();
        await admin.getByRole('button', { name: 'Reports', exact: true }).click();
        await admin.getByText('Reconciliation Diagnostics', { exact: true }).last().click();
        await admin.getByText('NO NATIVE GL DATA; reconciliation is not established.', { exact: true }).waitFor();
        const reconciliationMethod = 'aintrix_accounting.aintrix_accounting.get_reconciliation';
        const referenceDiagnostics = await query(reconciliationMethod, glParams);
        assert.equal(referenceDiagnostics.period_balanced, null);
        assert.equal(referenceDiagnostics.bank_reconciled, null);
        for (const file_type of ['CSV', 'XLSX']) {
            const url = api('aintrix_accounting.aintrix_accounting.export_reconciliation') + '?' + new URLSearchParams({ ...glParams, file_type });
            const diagnosticExport = await admin.request.get(url);
            assert.equal(diagnosticExport.status(), 200);
            if (file_type === 'CSV') assert.ok((await diagnosticExport.text()).includes('Reference checks'));
            else assert.equal((await diagnosticExport.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(url)).status(), 403);
                assert.equal((await actor.request.get(api(reconciliationMethod), { params: glParams })).status(), 403);
            }
        }
        await setDates(admin, '2026-11-17', '2026-11-18');
        const trialBalanceResult = admin.waitForResponse(response => response.url().includes('frappe.desk.query_report.run'));
        await admin.getByRole('button', { name: 'Reports', exact: true }).click();
        await admin.getByText('Native Trial Balance', { exact: true }).last().click();
        await admin.waitForURL(/query-report\/Trial%20Balance|query-report\/Trial Balance/);
        await admin.waitForFunction(() => window.frappe?.query_report?.report_name === 'Trial Balance');
        const nativeReport = await trialBalanceResult;
        assert.equal(nativeReport.status(), 200);
        assert.ok(Array.isArray((await nativeReport.json()).message.result));
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(base + '/api/method/frappe.desk.query_report.run', { params: {
                report_name: 'Trial Balance', filters: JSON.stringify({ company, fiscal_year: '2026-2027', from_date: '2026-11-17', to_date: '2026-11-18' }),
            } })).status(), 403);
        }
        for (const actor of [restricted, guest]) assert.equal((await actor.request.get(api(glMethod), { params: glParams })).status(), 403);
        for (const file_type of ['CSV', 'XLSX']) {
            const route = api('aintrix_accounting.aintrix_accounting.export_ledger') + '?' + new URLSearchParams({ ...glParams, file_type });
            const response = await admin.request.get(route);
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') assert.ok((await response.text()).includes('Company currency'));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(route)).status(), 403);
        }

        const goal = await create('Aintrix Strategic Goal', {
            company, title: 'Synthetic latency KPI ' + Date.now(), goal_owner: owner, metric: 'Latency',
            measurement_unit: 'ms', target_direction: 'At Most', target: 10, actual: 7,
            start_date: '2026-11-17', end_date: '2026-12-01',
        });
        const observation = {
            company, goal: goal.name, unit: 'ms', period_start: '2026-11-20', period_end: '2026-11-23',
            measured_on: '2026-11-23', actual: 12, evidence_reference: 'Synthetic fixture',
        };
        await create('Aintrix Goal Measurement', { ...observation, unit: 'seconds' }, 417);
        const original = await create('Aintrix Goal Measurement', observation);
        const previous = await create('Aintrix Goal Measurement', {
            ...observation, period_start: '2026-11-17', period_end: '2026-11-19',
            measured_on: '2026-11-19', actual: 15,
        });
        const correction = await create('Aintrix Goal Measurement', {
            ...observation, actual: 7, supersedes: original.name, notes: 'Corrected synthetic reading',
        });
        const periods = { company, from_date: '2026-11-17', to_date: '2026-12-01' };
        const portfolio = await query(kpi, periods);
        const item = portfolio.find(row => row.name === goal.name);
        assert.equal(item.current.name, correction.name);
        assert.equal(item.previous.name, previous.name);
        assert.equal(item.outcome, 'Met');
        assert.deepEqual(item.trend.map(row => row.actual), [15, 7]);
        const child = await create('Aintrix Strategic Goal', {
            company, title: 'Synthetic child ' + Date.now(), goal_owner: owner, metric: 'Latency',
            parent_goal: goal.name, measurement_unit: 'ms', target_direction: 'At Most', target: 10, actual: 0,
            start_date: '2026-11-17', end_date: '2026-12-01',
        });
        await create('Aintrix Goal Measurement', { ...observation, goal: child.name, actual: 3 });
        const aggregate = await query(kpi, { ...periods, aggregation: 'Synthetic Sum' });
        assert.equal(Number(aggregate.find(row => row.name === goal.name).aggregate.actual), 3);
        assert.equal((await query(kpi, periods)).find(row => row.name === goal.name).aggregate.available, false);
        for (const file_type of ['CSV', 'XLSX']) {
            const route = api('aintrix_kpi_portfolio.aintrix_kpi_portfolio.export_portfolio') + '?' + new URLSearchParams({ ...periods, file_type });
            const response = await admin.request.get(route);
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') {
                const text = await response.text();
                assert.ok(text.includes(correction.name));
                assert.ok(!text.includes(original.name));
            } else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(route)).status(), 403);
        }
        await admin.goto(base + '/desk/aintrix-kpi-portfolio');
        await selectCompany(admin);
        await setDates(admin, periods.from_date, periods.to_date);
        await admin.getByRole('button', { name: 'Compare', exact: true }).click();
        const goalCard = admin.locator('article').filter({ hasText: goal.title });
        await goalCard.getByText(/Actual 7 ms.*Target 10.*Met/).waitFor();
        await admin.locator('select[data-fieldname="aggregation"]:visible').selectOption('Synthetic Sum');
        await admin.getByRole('button', { name: 'Compare', exact: true }).click();
        await goalCard.getByText(/Synthetic child sum: 3 ms/).waitFor();
        const trend = goalCard.getByRole('img');
        assert.match(await trend.getAttribute('aria-label'), /2026-11-19: 15 ms; 2026-11-23: 7 ms/);
        assert.equal(await trend.locator('polyline').getAttribute('points'), '10,10 290,90');
        await goalCard.getByRole('button', { name: 'Corrected Original' }).click();
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, original.name);

        const project = await create('Project', { project_name: 'Synthetic task overview ' + Date.now(), company });
        const task = await create('Task', {
            subject: 'Synthetic overdue Task ' + Date.now(), company, project: project.name,
            exp_end_date: '2000-01-01', status: 'Open',
        });
        await create('ToDo', {
            description: 'Synthetic assignment', allocated_to: 'Administrator',
            reference_type: 'Task', reference_name: task.name, status: 'Open',
        });
        await create('Aintrix Operations Issue', {
            company, title: 'Synthetic linked blocker', kind: 'Blocker', task: task.name, responsible_owner: owner,
            review_date: '2026-12-01', description: 'Fixture blocker',
        });
        const overview = await query(operations, { company });
        assert.ok(overview.tasks.find(row => row.name === task.name).overdue);
        assert.ok(overview.issues.some(row => row.task === task.name));
        assert.equal(overview.projects.find(row => row.name === project.name).overdue, 1);
        const assigned = await query(operations, { company, assignee: 'Administrator' });
        assert.deepEqual(assigned.tasks.find(row => row.name === task.name).assignees, ['Administrator']);
        await admin.goto(base + '/desk/aintrix-operations');
        await selectCompany(admin);
        await admin.getByRole('button', { name: 'Show Operations', exact: true }).click();
        await admin.getByRole('button', { name: new RegExp(task.subject) }).click();
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, task.name);
        const taskRoute = base + '/api/resource/Task/' + encodeURIComponent(task.name);
        assert.equal((await admin.request.put(taskRoute, { headers, data: { status: 'Invalid fixture status' } })).status(), 417);
        assert.equal((await admin.request.put(taskRoute, { headers, data: { status: 'Completed' } })).status(), 200);
        const completed = (await query(operations, { company })).tasks.find(row => row.name === task.name);
        assert.equal(completed.status, 'Completed');
        assert.equal(completed.overdue, false);
        const finishedProject = (await query(operations, { company })).projects.find(row => row.name === project.name);
        assert.equal(finishedProject.completed, 1);
        assert.equal(finishedProject.completion_percent, 100);
        const linkedIssue = (await query(operations, { company })).issues.find(row => row.task === task.name);
        assert.equal(linkedIssue.mitigation_status, 'Completed');
        const mitigationTask = await create('Task', { subject: 'Synthetic mitigation ' + Date.now(), company,
            project: project.name, exp_start_date: '2026-11-20', exp_end_date: '2026-12-01' });
        const risk = await create('Aintrix Operations Issue', { company, title: 'Synthetic mitigation lifecycle ' + Date.now(),
            kind: 'Risk', task: mitigationTask.name, responsible_owner: owner, review_date: '2026-12-01',
            description: 'Synthetic browser risk', likelihood: 'Low', impact: 'Medium', mitigation: 'Run synthetic Task' });
        await admin.evaluate(name => frappe.set_route('Form', 'Aintrix Operations Issue', name), risk.name);
        await admin.waitForFunction(name => cur_frm.doc.name === name, risk.name);
        for (const [action, reason, expected] of [['Complete', 'Synthetic browser completion evidence', 'Resolved'],
            ['Reopen', 'Synthetic browser recurrence', 'Monitoring']]) {
            await admin.getByRole('button', { name: action + ' Mitigation', exact: true }).click();
            await admin.locator('.modal:visible textarea[data-fieldname="reason"]').fill(reason);
            await admin.getByRole('button', { name: 'Save Transition', exact: true }).click();
            await admin.waitForFunction(status => cur_frm.doc.status === status, expected);
        }
        await admin.reload();
        await admin.waitForFunction(() => window.cur_frm?.doc.status === 'Monitoring');
        assert.ok((await admin.evaluate(() => cur_frm.doc.resolution_notes)).includes('Synthetic browser completion evidence'));
        await admin.locator('.timeline-item').filter({ hasText: 'Resolved' }).first().waitFor();
        const transitionRoute = base + '/api/method/aintrix_os.mitigation.transition';
        const modified = await admin.evaluate(() => String(cur_frm.doc.modified));
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity')).status(), 403);
            assert.equal((await actor.request.post(transitionRoute, { data: { issue: risk.name, action: 'Start', expected_modified: modified } })).status(), 403);
        }
        assert.equal((await admin.request.post(transitionRoute, { headers, data: { issue: risk.name, action: 'Unsupported', expected_modified: modified } })).status(), 417);

        // Own the expiry fixture instead of depending on a previous scheduler test run.
        const expiredFixture = await create('Aintrix Access Proposal', { company, principal: owner,
            purpose: 'Synthetic expired report fixture ' + Date.now(), valid_from: '2000-01-01', valid_until: '2000-01-02' });
        const expired = await query(access, { company, state: 'Expired' });
        assert.ok(expired.counts.Expired > 0);
        assert.ok(expired.rows.some(row => row.name === expiredFixture.name));
        assert.ok(expired.rows.every(row => row.state === 'Expired' && row.age_days >= 0));
        // Execution/idempotency is exercised separately by check_proposal_expiry.py.
        assert.equal(expired.evaluator.frequency, 'Daily Long');
        const proposal = await create('Aintrix Access Proposal', { company, principal: owner,
            purpose: 'Synthetic report history ' + Date.now(), valid_from: '2026-01-01', valid_until: '2090-01-01' });
        const proposalRoute = base + '/api/resource/Aintrix%20Access%20Proposal/' + encodeURIComponent(proposal.name);
        const permissionsRoute = base + '/api/resource/User%20Permission?' + new URLSearchParams({
            fields: '["name","user","allow","for_value","modified"]', limit_page_length: '0', order_by: 'name asc',
        });
        const permissionSnapshot = await admin.request.get(permissionsRoute);
        assert.equal(permissionSnapshot.status(), 200);
        const beforePermissions = (await permissionSnapshot.json()).data;
        assert.equal((await admin.request.put(proposalRoute, { headers, data: { review_status: 'Reviewed' } })).status(), 200);
        assert.deepEqual((await (await admin.request.get(permissionsRoute)).json()).data, beforePermissions);
        const searched = await query(access, { company, text: proposal.name, principal: owner });
        assert.equal(searched.rows.length, 1);
        assert.ok(searched.rows[0].audit_events.some(event => event.actor === 'Administrator' && event.changes.some(change => change[0] === 'review_status')));
        assert.deepEqual((await query(access, { company: 'Workflow Setup Company', text: proposal.name })).rows, []);
        for (const [method, params, expected] of [
            ['aintrix_access_review.aintrix_access_review.export_review', { company, text: proposal.name }, proposal.name],
            ['aintrix_operations.aintrix_operations.export_operations', { company }, risk.name],
            ['aintrix_budget_inspection.aintrix_budget_inspection.export_comparison', estimates, comparisons[0].name],
        ]) for (const file_type of ['CSV', 'XLSX']) {
            const route = api(method) + '?' + new URLSearchParams({ ...params, file_type });
            const response = await admin.request.get(route);
            assert.equal(response.status(), 200, method);
            if (file_type === 'CSV') assert.ok((await response.text()).includes(expected));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(route)).status(), 403);
        }
        await admin.goto(base + '/desk/aintrix-access-review');
        await selectCompany(admin);
        await admin.locator('select[data-fieldname="state"]:visible').selectOption('Expired');
        await admin.getByRole('button', { name: 'Show Access Review', exact: true }).click();
        await admin.getByText(/Expiry evaluator last ran/).waitFor();
        await admin.getByRole('button', { name: new RegExp('^' + expired.rows[0].name) }).click();
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, expired.rows[0].name);

        const found = await query(search, { company, module: 'Goals', text: goal.title });
        assert.equal(found[0].rows[0].name, goal.name);
        assert.deepEqual(await query(search, { company: 'Workflow Setup Company', module: 'Goals', text: goal.title }), []);
        await admin.goto(base + '/desk/aintrix-search');
        await admin.setViewportSize({ width: 390, height: 850 });
        await selectCompany(admin);
        await admin.locator('select[data-fieldname="module"]:visible').selectOption('Goals');
        await admin.locator('input[data-fieldname="text"]:visible').fill(goal.title);
        const result = admin.getByRole('button', { name: goal.title, exact: true });
        await result.waitFor();
        await result.focus();
        assert.ok(await result.evaluate(element => element === document.activeElement));
        assert.notEqual(await result.evaluate(element => getComputedStyle(element).outlineStyle), 'none');
        await result.press('Enter');
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, goal.name);

        for (const actor of [restricted, guest]) {
            for (const [method, params] of [[command, { scope: 'Group' }], [budget, estimates], [kpi, periods],
                [operations, { company }], [access, { company }], [search, { company, text: goal.title }]]) {
                assert.equal((await actor.request.get(api(method), { params })).status(), 403, method);
            }
        }
        console.log('PASS Group/date filters, missing actuals, KPI corrections, Task operations, access review, mobile search and denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
