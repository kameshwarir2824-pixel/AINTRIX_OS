const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const owner = 'phase2-workflow-restricted@example.invalid';
const pipeline = '/api/method/aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.get_pipeline';

async function login(page, usr, secret) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, secret), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function run() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await (await browser.newContext()).newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        const identity = await admin.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
        await login(restricted, owner, 'restricted');
        const headers = { 'X-Frappe-CSRF-Token': await admin.evaluate(() => frappe.csrf_token) };
        const resource = (type, name) => base + '/api/resource/' + encodeURIComponent(type)
            + (name ? '/' + encodeURIComponent(name) : '');
        const create = async (type, data) => {
            const response = await admin.request.post(resource(type), { headers, data });
            const payload = await response.json();
            assert.equal(response.status(), 200, type + ' ' + (payload.exception || ''));
            return payload.data;
        };
        const token = String(Date.now());
        const lead = await create('Lead', {
            company, first_name: 'Synthetic prospect ' + token, email_id: 'lead-' + token + '@example.invalid',
        });
        await admin.evaluate(name => frappe.set_route('Form', 'Lead', name), lead.name);
        const leadStatus = admin.locator('select[data-fieldname="status"]:visible');
        await leadStatus.selectOption('Interested');
        await admin.waitForFunction(() => cur_frm.doc.status === 'Interested');
        await admin.evaluate(() => cur_frm.save());
        const qualified = await admin.request.get(resource('Lead', lead.name));
        assert.equal((await qualified.json()).data.status, 'Interested');
        const eventDate = await admin.evaluate(() => frappe.datetime.get_today());
        const historyArgs = { company, from_date: eventDate, to_date: eventDate };
        const qualificationURL = base + '/api/method/aintrix_os.crm_audit.get_history?' + new URLSearchParams(historyArgs);
        const qualification = (await (await admin.request.get(qualificationURL)).json()).message;
        assert.equal(qualification.prospective_tracking_enabled, true);
        assert.equal(qualification.historical_completeness_established, false);
        assert.ok(qualification.rows.some(row => row.lead === lead.name && row.field === 'status' && row.current === 'Interested'));
        for (const file_type of ['CSV', 'XLSX']) {
            const url = base + '/api/method/aintrix_os.crm_audit.export_history?' + new URLSearchParams({ ...historyArgs, file_type });
            const response = await admin.request.get(url);
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') assert.ok((await response.text()).includes(lead.name));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) {
                assert.equal((await actor.request.get(url)).status(), 403);
                assert.equal((await actor.request.get(qualificationURL)).status(), 403);
            }
        }

        await admin.evaluate(() => frappe.model.open_mapped_doc({
            method: 'erpnext.crm.doctype.lead.lead.make_opportunity', frm: cur_frm,
        }));
        await admin.waitForFunction(name => window.cur_frm?.doctype === 'Opportunity' && cur_frm.doc.party_name === name, lead.name);
        await admin.evaluate(company => cur_frm.set_value({
            company, sales_stage: 'Qualification', opportunity_amount: 1000, probability: 40, currency: 'INR',
        }), company);
        await admin.evaluate(() => cur_frm.save());
        await admin.waitForFunction(() => !cur_frm.is_new());
        const opportunity = await admin.evaluate(() => cur_frm.doc.name);
        const update = data => admin.request.put(resource('Opportunity', opportunity), { headers, data });
        assert.equal((await update({ probability: 120 })).status(), 417);
        assert.equal((await update({ company: 'Workflow Setup Company' })).status(), 417);
        assert.equal((await update({ probability: 55 })).status(), 200);
        assert.equal((await update({ expected_closing: '2090-02-15' })).status(), 200);
        const query = '?company=' + encodeURIComponent(company);
        const summary = await admin.request.get(base + pipeline + query);
        assert.equal(summary.status(), 200);
        const pipelineData = (await summary.json()).message;
        const { count, rows } = pipelineData;
        assert.ok(pipelineData.forecasts.some(row => row.closing_month === '2090-02' && row.currency === 'INR' && Number(row.weighted_estimate) >= 550));
        assert.ok(count >= 1);
        assert.equal(Number(rows.find(row => row.name === opportunity).weighted_estimate), 550);
        await admin.goto(base + '/desk/aintrix-crm');
        const companyField = admin.locator('input[data-fieldname="company"]:visible');
        await companyField.fill(company);
        await admin.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        const link = admin.locator('.aurora-table a[href="/desk/opportunity/' + opportunity + '"]');
        await link.waitFor();
        for (const field of ['from_date', 'to_date']) {
            const input = admin.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await admin.evaluate(date => frappe.datetime.str_to_user(date), eventDate));
            await input.blur();
        }
        await admin.getByRole('button', { name: 'Reports', exact: true }).click();
        await admin.getByText('Qualification History', { exact: true }).last().click();
        await admin.getByText(/Earlier qualification history is incomplete/).waitFor();
        await admin.locator('.modal:visible').getByRole('link', { name: lead.name, exact: true }).first().waitFor();
        assert.deepEqual((await new AxeBuilder({ page: admin }).include('.modal .aintrix-registry-actions')
            .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()).violations.map(row => row.id), []);
        await admin.keyboard.press('Tab');
        assert.ok(await admin.evaluate(() => !!document.activeElement.closest('.modal')));
        await admin.keyboard.press('Escape');
        await link.waitFor();
        await link.press('Enter');
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, opportunity);
        await admin.getByRole('button', { name: 'Schedule Synthetic Follow-up', exact: true }).click();
        const followUpInput = admin.locator('.modal:visible input[data-fieldname="due_date"]');
        const displayDate = await admin.evaluate(() => frappe.datetime.str_to_user('2090-01-01'));
        await followUpInput.fill(displayDate);
        await followUpInput.press('Tab');
        await admin.getByRole('button', { name: 'Save Follow-up', exact: true }).click();
        await admin.waitForFunction(name => window.cur_frm?.doctype === 'ToDo' &&
            cur_frm.doc.reference_name === name, opportunity);
        const todoName = await admin.evaluate(() => cur_frm.doc.name);
        const followUp = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.record_follow_up';
        const replay = await admin.request.post(followUp, { headers, data: { opportunity, due_date: '2090-01-01' } });
        assert.equal(replay.status(), 200);
        assert.equal((await replay.json()).message, todoName);
        const updatedPipeline = await admin.request.get(base + pipeline + query);
        assert.equal((await updatedPipeline.json()).message.rows.find(row => row.name === opportunity).next_follow_up, '2090-01-01');
        assert.equal((await admin.request.put(resource('ToDo', todoName), { headers, data: { status: 'Closed' } })).status(), 200);
        const closedPipeline = (await (await admin.request.get(base + pipeline + query)).json()).message;
        assert.ok(closedPipeline.follow_up_counts.completed >= 1);
        assert.ok(closedPipeline.linked_leads >= 1);
        assert.equal(closedPipeline.follow_ups.find(row => row.name === todoName).status, 'Closed');
        assert.ok(closedPipeline.stages.some(row => row.currency === 'INR' && row.stage === 'Qualification'));
        assert.equal((await admin.request.get(base + pipeline + query + '&from_date=2090-01-01')).status(), 417);
        const noPeriod = await admin.request.get(base + pipeline + query + '&from_date=2100-01-01&to_date=2100-01-02');
        assert.equal((await noPeriod.json()).message.count, 0);

        const vendor = await create('Supplier', {
            supplier_name: 'Synthetic vendor ' + token, supplier_group: 'Services', supplier_type: 'Company',
        });
        const item = await create('Item', {
            item_code: 'LAB-ITEM-' + token, item_name: 'Synthetic supply', item_group: 'Consumable',
            stock_uom: 'Nos', is_stock_item: 0, is_purchase_item: 1,
        });
        const request = await create('Material Request', {
            company, material_request_type: 'Purchase',
            items: [{ item_code: item.name, qty: 2, schedule_date: '2090-01-01' }],
        });
        assert.equal(request.docstatus, 0);
        const submit = await admin.request.put(resource('Material Request', request.name), { headers, data: { docstatus: 1 } });
        assert.equal(submit.status(), 403);
        const vendorData = {
            company, supplier: vendor.name, purchase_request: request.name, review_owner: owner, notes: 'Synthetic review',
        };
        const review = await create('Aintrix Vendor Review', vendorData);
        assert.equal((await admin.request.post(resource('Aintrix Vendor Review'), {
            headers, data: { ...vendorData, company: 'Workflow Setup Company' },
        })).status(), 417);
        assert.equal((await admin.request.post(resource('Aintrix Vendor Review'), { headers, data: vendorData })).status(), 417);
        const emptyComparison = await admin.request.get(base + '/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.compare_request', {
            params: { company, request_name: request.name },
        });
        assert.equal(emptyComparison.status(), 200);
        const missing = (await emptyComparison.json()).message;
        assert.deepEqual(missing.missing_responses, [vendor.name]);
        assert.deepEqual(missing.unquoted_items, [item.name]);
        const quoteLine = {
            item_code: item.name, uom: request.items[0].uom, conversion_factor: 1, qty: 2, rate: 42,
            material_request: request.name, material_request_item: request.items[0].name,
        };
        const quoteData = {
            company, supplier: vendor.name, currency: 'INR', conversion_rate: 1,
            items: [quoteLine],
        };
        const quote = await create('Supplier Quotation', quoteData);
        const differentQty = await create('Supplier Quotation', { ...quoteData, items: [{ ...quoteLine, qty: 1 }] });
        const quoteSubmit = await admin.request.put(resource('Supplier Quotation', quote.name), {
            headers, data: { docstatus: 1 },
        });
        assert.equal(quoteSubmit.status(), 403);
        const compare = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.compare_request?' +
            new URLSearchParams({ company, request_name: request.name });
        const comparison = await admin.request.get(compare);
        assert.equal(comparison.status(), 200);
        const quoteRows = (await comparison.json()).message.rows;
        assert.equal(quoteRows.find(row => row.parent === quote.name).comparable, true);
        assert.equal(quoteRows.find(row => row.parent === quote.name).net_amount, 84);
        assert.equal(quoteRows.find(row => row.parent === differentQty.name).comparable, false);
        const vendorResponse = (await (await admin.request.get(compare)).json()).message;
        assert.deepEqual(vendorResponse.missing_responses, []);
        assert.deepEqual(vendorResponse.unquoted_items, []);
        assert.ok(vendorResponse.vendor_reviews.some(row => row.name === review.name));
        for (const [method, args, expected] of [
            ['aintrix_crm.aintrix_crm.export_pipeline', { company }, opportunity],
            ['aintrix_procurement.aintrix_procurement.export_comparison', { company, request_name: request.name }, quote.name],
        ]) {
            for (const file_type of ['CSV', 'XLSX']) {
                const route = base + '/api/method/aintrix_os.aintrix_os.page.' + method + '?' + new URLSearchParams({ ...args, file_type });
                const response = await admin.request.get(route);
                assert.equal(response.status(), 200, await response.text());
                if (file_type === 'CSV') assert.ok((await response.text()).includes(expected));
                else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
                for (const actor of [restricted, guest]) assert.equal((await actor.request.get(route)).status(), 403);
            }
        }
        await admin.goto(base + '/desk/aintrix-procurement');
        await admin.locator('input[data-fieldname="company"]:visible').fill(company);
        await admin.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        await admin.locator('input[data-fieldname="request_name"]:visible').fill(request.name);
        await admin.getByText(request.name, { exact: true }).filter({ visible: true }).last().click();
        await admin.getByRole('button', { name: 'Compare Quotes', exact: true }).click();
        await admin.getByRole('button', { name: /Comparable scope/ }).click();
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, quote.name);
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(compare)).status(), 403);
        }
        await admin.evaluate(name => frappe.set_route('Form', 'Aintrix Vendor Review', name), review.name);
        const reviewStatus = admin.locator('select[data-fieldname="review_status"]:visible');
        await reviewStatus.selectOption('Reviewed');
        await admin.waitForFunction(() => cur_frm.doc.review_status === 'Reviewed');
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        assert.equal(await reviewStatus.inputValue(), 'Reviewed');
        await admin.locator('.timeline-item').filter({ hasText: 'Reviewed' }).first().waitFor();
        const history = (await (await admin.request.get(compare)).json()).message.vendor_reviews.find(row => row.name === review.name);
        assert.ok(history.audit_events.some(event => event.changes.some(change => change[0] === 'review_status'
            && change[1] === 'Pending' && change[2] === 'Reviewed')));
        for (const file_type of ['CSV', 'XLSX']) {
            const url = base + '/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.export_review_history?'
                + new URLSearchParams({ company, request_name: request.name, file_type });
            const response = await admin.request.get(url);
            assert.equal(response.status(), 200);
            if (file_type === 'CSV') assert.ok((await response.text()).includes(review.name));
            else assert.equal((await response.body()).subarray(0, 2).toString(), 'PK');
            for (const actor of [restricted, guest]) assert.equal((await actor.request.get(url)).status(), 403);
        }
        await admin.goto(base + '/desk/aintrix-procurement');
        for (const [field, value] of [['company', company], ['request_name', request.name]]) {
            await admin.locator('input[data-fieldname="' + field + '"]:visible').fill(value);
            await admin.getByText(value, { exact: true }).filter({ visible: true }).last().click();
        }
        await admin.getByRole('button', { name: 'Compare Quotes', exact: true }).click();
        await admin.getByText(/Recorded review events:/).waitFor();
        await admin.getByRole('link', { name: new RegExp(review.name) }).click();
        await admin.waitForFunction(name => window.cur_frm?.doc.name === name, review.name);

        for (const [type, name] of [['Opportunity', opportunity], ['Aintrix Vendor Review', review.name]]) {
            const csv = base + '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
                doctype: type, fields: '["name"]', filters: JSON.stringify({ name }), file_format_type: 'CSV',
            });
            const search = base + '/api/method/frappe.desk.search.search_link?' + new URLSearchParams({ doctype: type, txt: name });
            const queued = csv + '&export_in_background=1';
            assert.match(await (await admin.request.get(csv)).text(), new RegExp(name));
            for (const actor of [restricted, guest]) {
                for (const route of [resource(type, name), resource(type), csv, queued, base + pipeline + query]) {
                    assert.equal((await actor.request.get(route)).status(), 403, route);
                }
                const lookup = await actor.request.get(search);
                assert.ok(lookup.status() === 403 || (lookup.ok() && !(await lookup.text()).includes(name)));
            }
        }
        console.log('PASS native Lead conversion, weighted pipeline, vendor review, purchase draft guard and access denial');
    } finally {
        await browser.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
