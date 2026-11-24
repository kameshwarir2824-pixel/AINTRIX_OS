const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const endpoint = method => base + '/api/method/aintrix_os.financial_import.' + method;

(async () => {
    const browser = await chromium.launch({ channel: 'chrome' });
    const files = [];
    let page;
    let headers;
    try {
        const adminContext = await browser.newContext({ reducedMotion: 'reduce' });
        page = await adminContext.newPage();
        const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'workflow-admin'), 'utf8').trim();
        assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: 'Administrator', pwd } })).status(), 200);
        await page.goto(base + '/desk/aintrix-accounting');
        await page.waitForFunction(() => window.frappe?.boot);
        const identity = await page.request.get(base + '/api/method/aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message.baseline_distinct, true);
        headers = { 'X-Frappe-CSRF-Token': await page.evaluate(() => frappe.csrf_token) };
        const name = 'synthetic-import-browser-' + Date.now() + '.csv';
        const reference = 'row-' + Date.now();
        const csv = 'reference,company,posting_date,account,cost_center,currency,debit,credit\n'
            + reference + ',' + company + ',2026-11-21,missing,missing,INR,100.10,0\n'
            + reference + ',' + company + ',2026-11-21,missing,missing,USD,NaN,0\n';
        const upload = await page.request.post(base + '/api/method/upload_file', {
            headers, multipart: { file: { name, mimeType: 'text/csv', buffer: Buffer.from(csv) },
                is_private: '1', doctype: 'Company', docname: company },
        });
        assert.equal(upload.status(), 200, await upload.text());
        const file = (await upload.json()).message;
        files.push(file.name);
        const args = { company, source_file: file.name, from_date: '2026-11-01', to_date: '2026-11-30' };
        const result = await page.request.post(endpoint('preview'), { headers, form: args });
        assert.equal(result.status(), 200, await result.text());
        const preview = (await result.json()).message;
        assert.equal(preview.status, 'INVALID');
        assert.equal(preview.invalid_row_count, 2);
        assert.equal(preview.posted, false);
        assert.match(preview.source_sha256, /^[a-f0-9]{64}$/);
        const crypto = require('node:crypto');
        assert.equal(preview.source_sha256, crypto.createHash('sha256').update(csv).digest('hex'));
        const compared = await page.request.post(endpoint('compare_ledger'), { headers, form: args });
        assert.equal(compared.status(), 200);
        const diagnostics = (await compared.json()).message;
        assert.equal(diagnostics.reconciliation_established, false);
        assert.equal(diagnostics.counts.INVALID_SOURCE, 2);
        for (const file_type of ['CSV', 'XLSX']) {
            const errors = await page.request.post(endpoint('export_errors'), { headers, form: { ...args, file_type } });
            assert.equal(errors.status(), 200, await errors.text());
            const content = await errors.body();
            assert.ok(content.length > 100);
            if (file_type === 'CSV') assert.match(content.toString(), /duplicate in source/);
            else assert.equal(content.subarray(0, 2).toString(), 'PK');
            const template = await page.request.get(endpoint('template'), { params: { company, file_type } });
            assert.equal(template.status(), 200);
        }
        const source = page.locator('input[data-fieldname="company"]:visible');
        await source.fill(company);
        await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        for (const [field, value] of [['from_date', args.from_date], ['to_date', args.to_date]]) {
            const input = page.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await page.evaluate(date => frappe.datetime.str_to_user(date), value));
            await input.press('Tab');
        }
        await page.getByRole('button', { name: 'Sources', exact: true }).click();
        await page.getByText('Validate Financial Source', { exact: true }).last().click();
        const dialog = page.getByRole('dialog').filter({ visible: true });
        const link = dialog.locator('input[data-fieldname="source_file"]');
        await link.fill(file.name);
        await link.press('Tab');
        await dialog.getByRole('button', { name: 'Validate Only', exact: true }).click();
        await dialog.getByText(/INVALID: 0 valid rows; 2 invalid rows/).waitFor();
        await dialog.getByRole('button', { name: 'Compare Source with Native GL', exact: true }).click();
        await dialog.getByText(/Exact field diagnostics; reconciliation is not established/).waitFor();
        const concurrent = await Promise.all([0, 1].map(() => page.request.post(endpoint('stage'), { headers, form: args })));
        for (const response of concurrent) if (response.status() !== 200) console.log(JSON.stringify({ stage_status: response.status(), detail: (await response.text()).slice(0, 1000) }));
        assert.ok(concurrent.every(response => response.status() === 200));
        const stages = await Promise.all(concurrent.map(async response => (await response.json()).message));
        assert.equal(stages[0].name, stages[1].name);
        assert.equal(stages.filter(row => !row.reused).length, 1, 'Fresh concurrent fixture must create exactly one record');
        assert.ok(stages.some(row => row.reused));
        assert.ok(stages.every(row => row.posted === false));
        const csrfDenied = await page.request.post(endpoint('stage'), { form: args });
        assert.ok([400, 403].includes(csrfDenied.status()), 'Missing CSRF token must be denied');
        assert.equal((await page.request.post(endpoint('stage'), { headers, form: { ...args, company: 'Workflow Setup Company' } })).status(), 403);
        const stageRoute = base + '/api/resource/Aintrix%20Financial%20Import/' + stages[0].name;
        const saved = (await (await page.request.get(stageRoute)).json()).data;
        if (saved.source_file === file.name) files.splice(files.indexOf(file.name), 1); // intentionally retained immutable source
        assert.equal(saved.source_sha256, preview.source_sha256);
        assert.equal(saved.owner, 'Administrator');
        assert.equal(JSON.parse(saved.validation_snapshot).posted, false);
        assert.equal((await page.request.put(stageRoute, { headers, data: { status: 'VALIDATED_ONLY' } })).status(), 403);
        assert.equal((await page.request.delete(stageRoute, { headers })).status(), 417);
        const sourceRoute = base + '/api/resource/File/' + saved.source_file;
        assert.equal((await page.request.put(sourceRoute, { headers, data: { is_private: 0 } })).status(), 417);
        assert.equal((await page.request.delete(sourceRoute, { headers })).status(), 417);
        const history = await page.request.get(endpoint('get_history'), { params: { company, from_date: args.from_date, to_date: args.to_date } });
        assert.equal(history.status(), 200);
        assert.equal((await history.json()).message.filter(row => row.name === saved.name).length, 1);
        const allHistory = await page.request.get(endpoint('get_history'), { params: { company, from_date: '1900-01-01', to_date: '2199-12-31' } });
        const summary = await page.request.get(base + '/api/method/aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary', { params: { company } });
        assert.equal(summary.status(), 200);
        assert.equal((await summary.json()).message.panels.find(row => row.doctype === 'Aintrix Financial Import').count, (await allHistory.json()).message.length);
        for (const file_type of ['CSV', 'XLSX']) assert.equal((await page.request.get(endpoint('export_history'), { params: { company, from_date: args.from_date, to_date: args.to_date, file_type } })).status(), 200);
        await dialog.getByRole('button', { name: 'Retain Validation Evidence', exact: true }).click();
        await dialog.getByRole('link', { name: /INVALID evidence retained; not approved or posted/ }).waitFor();
        await dialog.evaluate(element => element.setAttribute('data-aintrix-import-dialog', 'true'));
        for (const width of [1280, 320]) for (const theme of ['light', 'dark']) {
            await page.setViewportSize({ width, height: 900 });
            await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const scan = await new AxeBuilder({ page }).include('[data-aintrix-import-dialog]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            if (scan.violations.length) console.log(JSON.stringify(scan.violations.map(row => ({ id: row.id, nodes: row.nodes.map(node => ({ html: node.html, reason: node.failureSummary })) }))));
            assert.deepEqual(scan.violations.map(row => ({ id: row.id, targets: row.nodes.map(node => node.target) })), []);
            assert.equal(await dialog.evaluate(element => element.scrollWidth > element.clientWidth + 1), false);
        }
        await dialog.getByRole('button', { name: 'Validate Only', exact: true }).focus();
        for (const key of ['Tab', 'Shift+Tab']) for (let index = 0; index < 16; index++) {
            await page.keyboard.press(key);
            assert.equal(await page.evaluate(() => Boolean(document.activeElement.closest('.modal'))), true);
        }
        await page.setViewportSize({ width: 1280, height: 900 });
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        await page.setViewportSize({ width: 1280, height: 900 });
        await page.getByRole('button', { name: 'Sources', exact: true }).click();
        await page.getByText('Import Validation History', { exact: true }).last().click();
        await page.getByText(/retained validation records. No financial posting is established/).waitFor();
        await page.locator('a[href="/desk/aintrix-financial-import/' + saved.name + '"]').first().click();
        await page.waitForFunction(name => window.cur_frm?.doctype === 'Aintrix Financial Import' && cur_frm.doc.name === name, saved.name);
        assert.equal(await page.evaluate(() => cur_frm.doc.status), 'INVALID');
        for (const user of ['Guest', 'phase2-workflow-restricted@example.invalid']) {
            const context = await browser.newContext();
            const denied = await context.newPage();
            if (user !== 'Guest') {
                const password = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'restricted'), 'utf8').trim();
                assert.equal((await denied.request.post(base + '/api/method/login', { form: { usr: user, pwd: password } })).status(), 200);
                await denied.goto(base + '/desk');
            }
            const token = await denied.evaluate(() => window.frappe?.csrf_token || '');
            for (const method of ['preview', 'export_errors', 'compare_ledger', 'stage']) {
                const response = await denied.request.post(endpoint(method), { headers: { 'X-Frappe-CSRF-Token': token }, form: args });
                assert.ok([403, 401].includes(response.status()), user + ' ' + method + ': ' + response.status());
            }
            assert.equal((await denied.request.get(endpoint('template'), { params: { company } })).status(), 403);
            for (const method of ['get_history', 'export_history']) assert.equal((await denied.request.get(endpoint(method), { params: { company, from_date: args.from_date, to_date: args.to_date } })).status(), 403);
            assert.equal((await denied.request.get(stageRoute)).status(), 403);
            assert.equal((await denied.request.get(base + file.file_url)).status(), 403);
            await context.close();
        }
        console.log('PASS SHA256, preview/GL diagnostics, concurrent idempotent staging, immutable private source/history, CSV/XLSX exports/templates, Desk workflow, 4 dialog Axe/reflow scans, Tab/Escape, Guest/restricted denial');
    } finally {
        if (page && headers) for (const file of files) {
            const response = await page.request.delete(base + '/api/resource/File/' + file, { headers });
            if (response.status() !== 202) {
                const retained = await page.request.get(base + '/api/resource/Aintrix%20Financial%20Import', {
                    params: { filters: JSON.stringify({ source_file: file }), fields: '["name"]' },
                });
                assert.equal(retained.status(), 200);
                assert.ok((await retained.json()).data.length > 0, 'Unexpected failure removing an unreferenced browser source');
            }
        }
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
