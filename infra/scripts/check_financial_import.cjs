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
        const csv = 'reference,company,posting_date,account,cost_center,currency,debit,credit\n'
            + 'row-1,' + company + ',2026-11-21,missing,missing,INR,100.10,0\n'
            + 'row-1,' + company + ',2026-11-21,missing,missing,USD,NaN,0\n';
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
        await page.getByRole('button', { name: 'Validate Financial Source', exact: true }).click();
        const dialog = page.getByRole('dialog').filter({ visible: true });
        const link = dialog.locator('input[data-fieldname="source_file"]');
        await link.fill(file.name);
        await link.press('Tab');
        await dialog.getByRole('button', { name: 'Validate Only', exact: true }).click();
        await dialog.getByText(/INVALID: 0 valid rows; 2 invalid rows/).waitFor();
        await dialog.evaluate(element => element.setAttribute('data-aintrix-import-dialog', 'true'));
        for (const width of [1280, 320]) for (const theme of ['light', 'dark']) {
            await page.setViewportSize({ width, height: 900 });
            await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const scan = await new AxeBuilder({ page }).include('[data-aintrix-import-dialog]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            if (scan.violations.length) console.log(JSON.stringify(scan.violations.map(row => ({ id: row.id, nodes: row.nodes.map(node => node.html) }))));
            assert.deepEqual(scan.violations.map(row => ({ id: row.id, targets: row.nodes.map(node => node.target) })), []);
            assert.equal(await dialog.evaluate(element => element.scrollWidth > element.clientWidth + 1), false);
        }
        await dialog.getByRole('button', { name: 'Validate Only', exact: true }).focus();
        for (let index = 0; index < 16; index++) {
            await page.keyboard.press('Tab');
            assert.equal(await page.evaluate(() => Boolean(document.activeElement.closest('.modal'))), true);
        }
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        for (const user of ['Guest', 'phase2-workflow-restricted@example.invalid']) {
            const context = await browser.newContext();
            const denied = await context.newPage();
            if (user !== 'Guest') {
                const password = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'restricted'), 'utf8').trim();
                assert.equal((await denied.request.post(base + '/api/method/login', { form: { usr: user, pwd: password } })).status(), 200);
                await denied.goto(base + '/desk');
            }
            const token = await denied.evaluate(() => window.frappe?.csrf_token || '');
            for (const method of ['preview', 'export_errors']) {
                const response = await denied.request.post(endpoint(method), { headers: { 'X-Frappe-CSRF-Token': token }, form: args });
                assert.ok([403, 401].includes(response.status()), user + ' ' + method + ': ' + response.status());
            }
            assert.equal((await denied.request.get(endpoint('template'), { params: { company } })).status(), 403);
            assert.equal((await denied.request.get(base + file.file_url)).status(), 403);
            await context.close();
        }
        console.log('PASS exact SHA256, preview errors, CSV/XLSX exports/templates, Desk workflow, 4 dialog Axe/reflow scans, Tab/Escape, Guest/restricted API/download denial');
    } finally {
        if (page && headers) for (const file of files) {
            const response = await page.request.delete(base + '/api/resource/File/' + file, { headers });
            assert.equal(response.status(), 202, 'Remove synthetic browser source');
        }
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
