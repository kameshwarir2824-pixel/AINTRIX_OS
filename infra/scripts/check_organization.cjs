const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const endpoint = '/api/method/aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization.get_directory';
async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        for (const [page, usr, file] of [[admin, 'Administrator', 'workflow-admin'],
            [restricted, 'phase2-workflow-restricted@example.invalid', 'restricted']]) {
            const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
            assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
        }
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type) + (name ? '/' + encodeURIComponent(name) : '');
        const create = async (type, data) => {
            const response = await admin.request.post(resource(type), { headers, data });
            const payload = await response.json();
            assert.equal(response.status(), 200, payload.exception || type);
            return payload.data;
        };
        const token = String(Date.now());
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
        assert.equal((await admin.request.get(base + endpoint, { params: { company, department: other.name } })).status(), 403);
        await admin.goto(base + '/desk/aintrix-organization');
        for (const [field, value] of [['company', company], ['department', department.name]]) {
            await admin.locator('input[data-fieldname="' + field + '"]:visible').fill(value);
            await admin.getByText(value, { exact: true }).filter({ visible: true }).last().click();
        }
        await admin.getByRole('button', { name: 'Show Organization', exact: true }).click();
        const staff = admin.getByRole('button', { name: new RegExp('^Synthetic Staff ' + token) });
        await staff.waitFor();
        await admin.setViewportSize({ width: 390, height: 850 });
        await staff.focus();
        assert.ok(await staff.evaluate(element => element === document.activeElement));
        await staff.press('Enter');
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, employee.name);
        for (const actor of [restricted, guest]) {
            for (const route of [resource('Employee'), resource('Employee', employee.name),
                base + endpoint + '?company=' + encodeURIComponent(company)]) {
                assert.equal((await actor.request.get(route)).status(), 403, route);
            }
        }
        console.log('PASS native Employee/Department scope, manager cycle denial, directory, mobile drill-down and authorization');
    } finally {
        await browser.close();
    }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
