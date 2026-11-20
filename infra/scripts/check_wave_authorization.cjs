const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { request } = require('playwright');

const baseURL = 'http://127.0.0.1:18088';
const types = [
    'Aintrix Working Calendar',
    'Employee',
    'Lead', 'Opportunity', 'Supplier', 'Supplier Quotation', 'Material Request', 'Aintrix Vendor Review',
    'Aintrix Compliance Obligation', 'Aintrix Compliance Reminder', 'Aintrix Meeting Record', 'Aintrix Capacity Allocation',
    'Aintrix Continuity Record', 'Aintrix Mock Signature', 'Aintrix Funding Request', 'Aintrix Summary Audit',
];

async function login(actor, usr, filename) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, filename), 'utf8').trim();
    assert.equal((await actor.post('/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function check() {
    const [admin, restricted, guest] = await Promise.all(
        Array.from({ length: 3 }, () => request.newContext({ baseURL })),
    );
    try {
        await login(admin, 'Administrator', 'workflow-admin');
        await login(restricted, 'phase2-workflow-restricted@example.invalid', 'restricted');
        for (const doctype of types) {
            const resource = '/api/resource/' + encodeURIComponent(doctype);
            const records = await admin.get(resource, { params: { limit_page_length: '1' } });
            assert.equal(records.status(), 200, doctype);
            const { name } = (await records.json()).data[0];
            const row = resource + '/' + encodeURIComponent(name);
            const search = '/api/method/frappe.desk.search.search_link?' + new URLSearchParams({ doctype, txt: name });
            const csv = '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
                doctype, fields: '["name"]', filters: JSON.stringify({ name }), file_format_type: 'CSV',
            });
            for (const actor of [restricted, guest]) {
                for (const route of [resource, row, csv, csv + '&export_in_background=1']) {
                    assert.equal((await actor.get(route)).status(), 403, doctype + ' ' + route);
                }
                const result = await actor.get(search);
                assert.ok(result.status() === 403 || (result.ok() && !(await result.text()).includes(name)), doctype);
            }
        }
        console.log('PASS Guest and restricted denial for list, detail, search and sync/queued exports across %s types', types.length);
    } finally {
        await Promise.all([admin.dispose(), restricted.dispose(), guest.dispose()]);
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
