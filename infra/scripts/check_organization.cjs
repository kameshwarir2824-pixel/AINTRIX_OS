const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const endpoint = '/api/method/aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization.get_directory';
async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await (await browser.newContext()).newPage();
        admin.setDefaultTimeout(45000);
        const restricted = await (await browser.newContext()).newPage();
        const guest = await (await browser.newContext()).newPage();
        for (const [page, usr, file] of [[admin, 'Administrator', 'workflow-admin'],
            [restricted, 'phase2-workflow-restricted@example.invalid', 'restricted']]) {
            const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
            assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
        }
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const identity = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type) + (name ? '/' + encodeURIComponent(name) : '');
        const create = async (type, data) => {
            const response = await admin.request.post(resource(type), { headers, data });
            const payload = await response.json();
            assert.equal(response.status(), 200, payload.exception || type);
            return payload.data;
        };
        const token = String(Date.now());
        console.log('Organization preflight PASS; creating synthetic fixtures');
        const department = await create('Department', { department_name: 'Synthetic team ' + token, company });
        const other = await create('Department', { department_name: 'Synthetic other ' + token, company: 'Workflow Setup Company' });
        const person = {
            first_name: 'Synthetic Manager ' + token, company, department: department.name,
            gender: 'Male', date_of_birth: '1990-01-01', date_of_joining: '2026-01-01', status: 'Active',
        };
        const manager = await create('Employee', person);
        const employee = await create('Employee', { ...person, first_name: 'Synthetic Staff ' + token, reports_to: manager.name });
        const update = (name, data) => admin.request.put(resource('Employee', name), { headers, data });
        assert.equal((await update(employee.name, { department: other.name })).status(), 417);
        assert.equal((await update(manager.name, { reports_to: employee.name })).status(), 417);
        const query = { company, department: department.name };
        const response = await admin.request.get(base + endpoint, { params: query });
        assert.equal(response.status(), 200);
        const directory = (await response.json()).message;
        assert.equal(directory.employees.length, 2);
        assert.equal(directory.employees.find(row => row.name === employee.name).reports_to, manager.name);
        const projects = [];
        for (let index = 0; index < 3; index++) projects.push(await create('Project', {
            project_name: 'Synthetic person project ' + token + '-' + index, company,
        }));
        const allocation = {
            company, employee: employee.name, project: projects[0].name, period_start: '2026-11-18',
            period_end: '2026-11-20', daily_capacity: 8, daily_allocated: 3,
        };
        await admin.evaluate(values => frappe.new_doc('Aintrix Capacity Allocation', values), allocation);
        console.log('Capacity form opened');
        const daily = admin.locator('input[data-fieldname="daily_allocated"]:visible');
        await daily.waitFor();
        await daily.fill('3');
        await daily.blur();
        await admin.waitForFunction(() => cur_frm.doc.capacity_hours === 24 && cur_frm.doc.allocated_hours === 9);
        console.log('Capacity derived values PASS');
        await admin.evaluate(() => cur_frm.save());
        await admin.waitForFunction(() => !cur_frm.is_new());
        console.log('Capacity initial save PASS');
        const first = { name: await admin.evaluate(() => cur_frm.doc.name) };
        await create('Aintrix Capacity Allocation', {
            ...allocation, project: projects[1].name, period_start: '2026-11-19', period_end: '2026-11-21', daily_allocated: 4,
        });
        const conflict = await admin.request.post(resource('Aintrix Capacity Allocation'), {
            headers, data: { ...allocation, project: projects[2].name, daily_allocated: 2 },
        });
        assert.equal(conflict.status(), 417);
        assert.match(JSON.stringify(await conflict.json()), /exceed capacity/);
        for (const changes of [
            { company: 'Workflow Setup Company' }, { daily_capacity: 10 }, { period_end: '2026-11-17' },
        ]) {
            const response = await admin.request.post(resource('Aintrix Capacity Allocation'), {
                headers, data: { ...allocation, project: projects[2].name, ...changes },
            });
            assert.equal(response.status(), 417);
        }
        await create('Aintrix Capacity Allocation', {
            ...allocation, project: projects[2].name, period_start: '2026-11-22', period_end: '2026-11-23',
        });
        const capacityQuery = { ...query, from_date: '2026-11-18', to_date: '2026-11-21' };
        const capacity = (await (await admin.request.get(base + endpoint, { params: capacityQuery })).json()).message;
        const personSummary = capacity.person_capacity.find(row => row.employee === employee.name);
        assert.equal(Number(personSummary.summary.capacity_hours), 32);
        assert.equal(Number(personSummary.summary.allocated_hours), 21);
        assert.equal(Number(personSummary.summary.remaining_hours), 11);
        assert.equal(Number(capacity.department_capacity[department.name].allocated_hours), 21);
        assert.equal(Number(capacity.company_capacity.capacity_hours), 32);
        assert.equal(Number(capacity.company_capacity.allocated_hours), 21);
        assert.equal(capacity.company_capacity.unknown_person_days, 4);
        assert.equal(capacity.company_capacity.complete_coverage, false);
        assert.equal(Number(capacity.project_capacity.find(row => row.project === projects[0].name).allocated_person_hours), 9);
        assert.equal(Number(capacity.project_capacity.find(row => row.project === projects[1].name).allocated_person_hours), 12);
        const exportRoute = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization.export_capacity';
        for (const file_type of ['CSV', 'XLSX']) {
            const exported = await admin.request.get(exportRoute, { params: { ...capacityQuery, file_type } });
            assert.equal(exported.status(), 200);
            const bytes = await exported.body();
            if (file_type === 'CSV') {
                assert.ok(bytes.toString().includes(employee.name));
                assert.ok(bytes.toString().includes(first.name));
                assert.ok(bytes.toString().includes('Unknown days'));
            } else assert.equal(bytes.subarray(0, 2).toString(), 'PK');
        }
        for (const actor of [restricted, guest]) assert.equal((await actor.request.get(exportRoute, { params: capacityQuery })).status(), 403);
        assert.equal((await admin.request.put(resource('Aintrix Capacity Allocation', first.name),
            { headers, data: { daily_allocated: 1 } })).status(), 417);
        assert.equal((await admin.request.get(base + endpoint, { params: { company, department: other.name } })).status(), 403);
        console.log('Capacity API totals and negative checks PASS');
        await admin.goto(base + '/desk/aintrix-organization');
        for (const [field, value] of [['company', company], ['department', department.name]]) {
            await admin.locator('input[data-fieldname="' + field + '"]:visible').fill(value);
            await admin.getByText(value, { exact: true }).filter({ visible: true }).last().click();
        }
        await admin.getByRole('button', { name: 'Show Organization', exact: true }).click();
        for (const [field, value] of [['from_date', capacityQuery.from_date], ['to_date', capacityQuery.to_date]]) {
            const input = admin.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await admin.evaluate(date => frappe.datetime.str_to_user(date), value));
            await input.press('Tab');
        }
        await admin.getByRole('button', { name: 'Show Organization', exact: true }).click();
        await admin.getByText(new RegExp(employee.name + '.*Recorded capacity 32 h.*Allocated 21 h.*Remaining 11 h')).waitFor();
        console.log('Organization period UI PASS');
        await admin.getByText(/Known person-days 4.*Unknown person-days 4/).waitFor();
        await admin.getByRole('button', { name: new RegExp('^Project ' + projects[0].name + '.*Allocated person hours 9') }).waitFor();
        for (const width of [1280, 320]) for (const theme of ['light', 'dark']) {
            await admin.setViewportSize({ width, height: 900 });
            await admin.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const scan = await new AxeBuilder({ page: admin }).include('section[aria-label="Organization and project capacity"]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            assert.deepEqual(scan.violations.map(row => row.id), []);
        }
        const [download] = await Promise.all([
            admin.waitForEvent('download'),
            admin.getByRole('button', { name: 'Export recorded capacity CSV', exact: true }).click(),
        ]);
        assert.equal(await download.failure(), null);
        const staff = admin.getByRole('button', { name: new RegExp('^Synthetic Staff ' + token) });
        await staff.waitFor();
        await admin.setViewportSize({ width: 390, height: 850 });
        await staff.focus();
        assert.ok(await staff.evaluate(element => element === document.activeElement));
        await staff.press('Enter');
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, employee.name);
        console.log('Employee keyboard drill-down PASS');
        for (const actor of [restricted, guest]) {
            for (const route of [resource('Employee'), resource('Employee', employee.name),
                base + endpoint + '?company=' + encodeURIComponent(company)]) {
                assert.equal((await actor.request.get(route)).status(), 403, route);
            }
        }
        await admin.setViewportSize({ width: 1280, height: 900 });
        await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Capacity Allocation', name); }, first.name);
        console.log('Opening correction action');
        await admin.getByRole('button', { name: 'Record Correction', exact: true }).click();
        await admin.waitForFunction(name => cur_frm.is_new() && cur_frm.doc.supersedes === name, first.name);
        await admin.locator('input[data-fieldname="daily_allocated"]:visible').fill('2');
        await admin.locator('textarea[data-fieldname="correction_reason"]:visible').fill('Synthetic browser correction');
        await admin.locator('textarea[data-fieldname="correction_reason"]:visible').blur();
        await admin.waitForFunction(() => cur_frm.doc.correction_reason === 'Synthetic browser correction' && cur_frm.doc.daily_allocated === 2);
        await admin.getByRole('button', { name: 'Save', exact: true }).first().click();
        await admin.waitForFunction(() => !cur_frm.is_new() && Boolean(cur_frm.doc.supersedes));
        const correction = await admin.evaluate(() => ({ name: cur_frm.doc.name, supersedes: cur_frm.doc.supersedes }));
        console.log('Correction form save PASS');
        assert.equal(correction.supersedes, first.name);
        const corrected = (await (await admin.request.get(base + endpoint, { params: capacityQuery })).json()).message;
        assert.equal(Number(corrected.department_capacity[department.name].allocated_hours), 18);
        assert.equal(Number(corrected.company_capacity.allocated_hours), 18);
        assert.equal(Number(corrected.project_capacity.find(row => row.project === projects[0].name).allocated_person_hours), 6);
        assert.ok(!corrected.project_capacity.some(row => row.source_names.includes(first.name)));
        assert.ok(!corrected.project_allocations.some(row => row.name === first.name));
        assert.ok(corrected.allocation_history.some(row => row.name === first.name));
        const calendarValues = { calendar_identifier: 'LAB-CALENDAR-' + token, company, employee: employee.name,
            effective_from: '2026-11-18', effective_to: '2026-11-21', days: [
                { day: '2026-11-18', capacity_hours: 3.5 },
                { day: '2026-11-19', capacity_hours: 0, is_exception: 1, note: 'Synthetic closure' },
                { day: '2026-11-21', capacity_hours: 8 },
            ] };
        const calendar = await create('Aintrix Working Calendar', calendarValues);
        assert.equal((await admin.request.post(resource('Aintrix Working Calendar'), { headers,
            data: { ...calendarValues, employee: null, department: other.name } })).status(), 417);
        const fileName = 'synthetic-calendar-public-' + token + '.txt';
        assert.equal((await admin.request.post(resource('File'), { headers, data: { file_name: fileName,
            is_private: 0, content: 'Synthetic calendar evidence', attached_to_doctype: 'Aintrix Working Calendar', attached_to_name: calendar.name } })).status(), 417);
        const availabilityRoute = base + '/api/method/aintrix_os.calendar_capacity.get_availability';
        const calendarQuery = { company, calendar: calendar.name, from_date: '2026-11-18', to_date: '2026-11-21' };
        const report = (await (await admin.request.get(availabilityRoute, { params: calendarQuery })).json()).message;
        assert.equal((await admin.request.get(availabilityRoute, { params: { ...calendarQuery, company: 'Workflow Setup Company' } })).status(), 403);
        assert.equal(report.known_days, 3);
        assert.equal(report.unknown_days, 1);
        assert.equal(report.conflict_days, 1);
        assert.equal(Number(report.known_capacity_hours), 11.5);
        assert.equal(report.days[2].capacity_hours, null);
        assert.equal(report.days[2].conflict, null);
        assert.equal(Number(report.days[1].capacity_hours), 0);
        assert.equal((await admin.request.put(resource('Aintrix Working Calendar', calendar.name), { headers, data: { notes: 'Forbidden edit' } })).status(), 417);
        assert.ok([403, 417].includes((await admin.request.put(resource('Aintrix Calendar Day', calendar.days[0].name), { headers, data: { capacity_hours: 24 } })).status()));
        const nextCalendar = await create('Aintrix Working Calendar', { ...calendarValues, supersedes: calendar.name,
            days: calendarValues.days.map(row => ({ ...row, capacity_hours: row.day === '2026-11-18' ? 4.5 : row.capacity_hours })) });
        assert.equal(nextCalendar.version_number, 2);
        await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Working Calendar', name); }, calendar.name);
        await admin.getByRole('button', { name: 'Inspect Availability', exact: true }).click();
        await admin.getByRole('button', { name: 'Show Capacity', exact: true }).click();
        await admin.getByText(/3 known days, 1 unknown days, 1 conflict days/).waitFor();
        assert.equal(await admin.locator('.modal:visible table tbody tr').count(), 4);
        await admin.locator('.modal:visible .btn-modal-close').click();
        await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Working Calendar', name); }, nextCalendar.name);
        await admin.getByRole('button', { name: 'Create Calendar Version', exact: true }).click();
        await admin.waitForFunction(name => cur_frm.is_new() && cur_frm.doc.supersedes === name && cur_frm.doc.days.length === 3, nextCalendar.name);
        await admin.locator('textarea[data-fieldname="notes"]:visible').fill('Synthetic browser calendar version');
        await admin.locator('textarea[data-fieldname="notes"]:visible').blur();
        await admin.getByRole('button', { name: 'Save', exact: true }).first().click();
        await admin.waitForFunction(() => !cur_frm.is_new() && cur_frm.doc.version_number === 3);
        await admin.reload();
        await admin.waitForFunction(() => window.cur_frm?.doc.version_number === 3 && cur_frm.doc.days.length === 3);
        for (const file_type of ['CSV', 'XLSX']) {
            const url = base + '/api/method/aintrix_os.calendar_capacity.export_availability?' + new URLSearchParams({ ...calendarQuery, file_type });
            const exported = await admin.request.get(url);
            assert.equal(exported.status(), 200);
            if (file_type === 'CSV') assert.ok((await exported.text()).includes('2026-11-19'));
            else assert.equal((await exported.body()).subarray(0,2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(url)).status(), 403);
        }
        for (const actor of [restricted, guest]) for (const url of [resource('Aintrix Working Calendar', calendar.name),
            resource('Aintrix Working Calendar'), availabilityRoute + '?' + new URLSearchParams(calendarQuery)]) {
            assert.equal((await actor.request.get(url)).status(), 403);
        }

        // Synthetic HR Candidate & Recruitment pipeline
        console.log('Testing Aintrix Candidate Record pipeline');
        const candidateData = {
            candidate_name: 'Synthetic Candidate ' + token,
            company,
            department: department.name,
            hiring_stage: 'Applied',
            offer_status: 'Not Extended',
            onboarding_status: 'Pending',
        };
        const candidate = await create('Aintrix Candidate Record', candidateData);
        assert.ok(candidate.name.startsWith('CAND-'));
        assert.equal(candidate.hiring_stage, 'Applied');

        // Move to Interview stage requires interview records
        const badInterview = await admin.request.put(resource('Aintrix Candidate Record', candidate.name), {
            headers,
            data: { hiring_stage: 'Interview', interview_records: '' },
        });
        assert.equal(badInterview.status(), 417);

        // Update with interview records
        const interviewUpdate = await admin.request.put(resource('Aintrix Candidate Record', candidate.name), {
            headers,
            data: {
                hiring_stage: 'Interview',
                interview_records: 'Strong technical engineering panel; recommended for offer.',
            },
        });
        assert.equal(interviewUpdate.status(), 200);

        // Offer requires compensation
        const badOffer = await admin.request.put(resource('Aintrix Candidate Record', candidate.name), {
            headers,
            data: { offer_status: 'Pending Response', compensation_offered: 0 },
        });
        assert.equal(badOffer.status(), 417);

        // Valid offer and onboarding completion
        const offerUpdate = await admin.request.put(resource('Aintrix Candidate Record', candidate.name), {
            headers,
            data: {
                hiring_stage: 'Offer Extended',
                offer_status: 'Accepted',
                compensation_offered: 135000,
                onboarding_status: 'Completed',
                onboarding_notes: 'Synthetic onboarding completed with full workstation provisioning.',
            },
        });
        assert.equal(offerUpdate.status(), 200);
        const completedCandidate = (await offerUpdate.json()).data;
        assert.equal(completedCandidate.hiring_stage, 'Onboarding Completed');

        // Deletion denial
        const candidateDelete = await admin.request.delete(resource('Aintrix Candidate Record', candidate.name), { headers });
        assert.equal(candidateDelete.status(), 417);

        // Synthetic HR Performance Review
        console.log('Testing Aintrix Performance Review lifecycle');
        const reviewData = {
            employee: employee.name,
            company,
            department: department.name,
            reviewer: 'phase2-workflow-restricted@example.invalid',
            review_period_start: '2026-01-01',
            review_period_end: '2026-12-31',
            performance_rating: '4 - Exceeds Expectations',
            status: 'Draft',
            goals_achieved: 'Completed automated testing and capacity infrastructure.',
            development_plan: 'Expand system reliability engineering skillset.',
        };
        const review = await create('Aintrix Performance Review', reviewData);
        assert.ok(review.name.startsWith('PERF-'));
        assert.equal(review.status, 'Draft');
        assert.equal(review.employee_name, employee.first_name);

        // Finalizing without review_notes is rejected
        const badFinalize = await admin.request.put(resource('Aintrix Performance Review', review.name), {
            headers,
            data: { status: 'Finalized', review_notes: '' },
        });
        assert.equal(badFinalize.status(), 417);

        // Valid finalization
        const finalizeUpdate = await admin.request.put(resource('Aintrix Performance Review', review.name), {
            headers,
            data: {
                status: 'Finalized',
                review_notes: 'Exceeded all synthetic performance metrics for the cycle.',
            },
        });
        assert.equal(finalizeUpdate.status(), 200);

        // Modifying finalized review is rejected
        const postFinalizeUpdate = await admin.request.put(resource('Aintrix Performance Review', review.name), {
            headers,
            data: { goals_achieved: 'Modified goals after finalization' },
        });
        assert.equal(postFinalizeUpdate.status(), 417);

        // Deletion denial
        const reviewDelete = await admin.request.delete(resource('Aintrix Performance Review', review.name), { headers });
        assert.equal(reviewDelete.status(), 417);

        // Role denial on Candidate and Performance Review
        for (const actor of [restricted, guest]) {
            for (const doctype of ['Aintrix Candidate Record', 'Aintrix Performance Review']) {
                assert.equal((await actor.request.get(resource(doctype))).status(), 403);
            }
            assert.equal((await actor.request.get(resource('Aintrix Candidate Record', candidate.name))).status(), 403);
            assert.equal((await actor.request.get(resource('Aintrix Performance Review', review.name))).status(), 403);
        }

        // Desk form navigation and field rendering verification
        await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Candidate Record', name); }, candidate.name);
        await admin.waitForFunction(name => window.cur_frm?.doc?.name === name, candidate.name);
        assert.equal(await admin.evaluate(() => cur_frm.doc.candidate_name), candidate.candidate_name);
        assert.equal(await admin.evaluate(() => cur_frm.doc.hiring_stage), 'Onboarding Completed');
        assert.equal(await admin.evaluate(() => cur_frm.doc.offer_status), 'Accepted');

        await admin.evaluate(name => { frappe.set_route('Form', 'Aintrix Performance Review', name); }, review.name);
        await admin.waitForFunction(name => window.cur_frm?.doc?.name === name, review.name);
        assert.equal(await admin.evaluate(() => cur_frm.doc.status), 'Finalized');
        assert.equal(await admin.evaluate(() => cur_frm.doc.performance_rating), '4 - Exceeds Expectations');
        assert.equal(await admin.evaluate(() => cur_frm.doc.employee_name), employee.first_name);

        console.log('PASS person capacity, append-only correction, versioned calendar, unknown/zero availability, conflicts, candidate pipeline, performance reviews, browser and authorization');
    } finally {
        await browser.close();
    }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
