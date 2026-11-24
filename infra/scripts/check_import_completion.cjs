const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const base = 'http://127.0.0.1:18088';
const company = 'Workflow Test Venture';
const root = base + '/api/method/';
const args = { company, from_date: '2026-11-01', to_date: '2026-11-30' };

function python(script, value) {
    const result = spawnSync('python', ['-c', script], { input: JSON.stringify(value), encoding: 'utf8', timeout: 30000, maxBuffer: 8 * 1024 * 1024 });
    assert.equal(result.status, 0, result.stderr); return result.stdout.trim();
}

(async () => {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const context = await browser.newContext({ reducedMotion: 'reduce' });
        const page = await context.newPage();
        const password = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'workflow-admin'), 'utf8').trim();
        assert.equal((await page.request.post(root + 'login', { form: { usr: 'Administrator', pwd: password } })).status(), 200);
        await page.goto(base + '/desk/aintrix-accounting'); await page.waitForFunction(() => window.frappe?.boot);
        const identity = await page.request.get(root + 'aintrix_os.lab_reporting.environment_identity');
        assert.equal(identity.status(), 200); assert.equal((await identity.json()).message.baseline_distinct, true);
        const headers = { 'X-Frappe-CSRF-Token': await page.evaluate(() => frappe.csrf_token) };
        const configuration = await page.request.get(root + 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.inspect_company', { params: { company } });
        assert.equal(configuration.status(), 200);
        const checks = (await configuration.json()).message.checks;
        const account = checks.find(row => row.label === 'Default expense account').value;
        const center = checks.find(row => row.label === 'Default Cost Center').value;
        assert.ok(account && center);
        const stamp = Date.now(); const reference = '=1+' + stamp;
        const columns = ['reference', 'company', 'posting_date', 'account', 'cost_center', 'currency', 'debit', 'credit'];
        const values = [reference, company, '2026-11-21', account, center, 'INR', '100.10', '0'];
        const csv = columns.join(',') + '\n' + values.map(value => '"' + value.replaceAll('"', '""') + '"').join(',') + '\n';
        const xlsx = Buffer.from(python("import json,sys,io,base64; from openpyxl import Workbook; d=json.load(sys.stdin); w=Workbook(); w.active.append(d['headers']); w.active.append(d['values']); [(setattr(c,'data_type','s')) for c in w.active[2]]; b=io.BytesIO(); w.save(b); print(base64.b64encode(b.getvalue()).decode())", { headers: columns, values: values.map((value, index) => index === 6 ? '100.1000' : value) }), 'base64');
        const uploads = [];
        for (const [suffix, bytes, status] of [['csv', Buffer.from(csv), 'VALIDATED_ONLY'], ['xlsx', xlsx, 'VALIDATED_ONLY'], ['bad.csv', Buffer.from('wrong,headers\n1,2\n'), 'REJECTED_SOURCE']]) {
            const upload = await page.request.post(root + 'upload_file', { headers, multipart: { file: { name: 'completion-' + stamp + '.' + suffix, mimeType: suffix === 'xlsx' ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' : 'text/csv', buffer: bytes }, is_private: '1', doctype: 'Company', docname: company } });
            assert.equal(upload.status(), 200, await upload.text()); const file = (await upload.json()).message;
            const params = { ...args, source_file: file.name };
            const preview = await page.request.post(root + 'aintrix_os.financial_import.preview', { headers, form: params });
            assert.equal(preview.status(), 200); const validation = (await preview.json()).message;
            assert.equal(validation.status, status); assert.equal(validation.posted, false);
            if (status === 'REJECTED_SOURCE') { assert.equal(validation.row_count, null); assert.ok(validation.source_errors.length); }
            const stage = await page.request.post(root + 'aintrix_os.financial_import.stage', { headers, form: params });
            assert.equal(stage.status(), 200, await stage.text()); const saved = (await stage.json()).message;
            assert.equal(saved.status, status); uploads.push({ ...file, import_name: saved.name, validation });
        }
        const reportResponse = await page.request.get(root + 'aintrix_os.financial_duplicates.get_candidates', { params: args });
        assert.equal(reportResponse.status(), 200, await reportResponse.text());
        const report = (await reportResponse.json()).message;
        const candidate = report.candidates.find(row => row.reference === reference);
        assert.ok(candidate); assert.equal(candidate.occurrences.length, 2);
        assert.equal(report.records_merged, false); assert.equal(report.duplicate_policy_applied, false);
        for (const file_type of ['CSV', 'XLSX']) {
            const result = await page.request.get(root + 'aintrix_os.financial_duplicates.export_candidates', { params: { ...args, file_type } });
            assert.equal(result.status(), 200); const content = await result.body();
            if (file_type === 'CSV') assert.ok(content.toString().includes("'" + reference));
            else assert.equal(python("import json,sys,base64,io; from openpyxl import load_workbook; d=json.load(sys.stdin); w=load_workbook(io.BytesIO(base64.b64decode(d['content'])),data_only=False); cells=[c for row in w.active for c in row if isinstance(c.value,str) and d['reference'] in c.value]; assert cells and all(c.data_type!='f' and c.value.startswith(chr(39)) for c in cells); print('safe')", { content: content.toString('base64'), reference }), 'safe');
            const error = await page.request.post(root + 'aintrix_os.financial_import.export_errors', { headers, form: { ...args, source_file: uploads[2].name, file_type } });
            assert.equal(error.status(), 200);
        }
        await page.locator('input[data-fieldname="company"]:visible').fill(company);
        await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        for (const field of ['from_date', 'to_date']) {
            const input = page.locator('input[data-fieldname="' + field + '"]:visible');
            await input.fill(await page.evaluate(value => frappe.datetime.str_to_user(value), args[field])); await input.press('Tab');
        }
        await page.getByRole('button', { name: 'Sources', exact: true }).click();
        await page.getByText('Review Cross-file Duplicates', { exact: true }).last().click();
        await page.getByText(/potential duplicate groups from.*Review required; no merge or posting/).waitFor();
        await page.getByText(reference, { exact: false }).first().waitFor();
        for (const width of [1280, 320]) for (const theme of ['light', 'dark']) {
            await page.setViewportSize({ width, height: 900 }); await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            const scan = await new AxeBuilder({ page }).include('section[aria-label="Native GL inspection"]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
            assert.deepEqual(scan.violations.map(row => row.id), []);
        }
        await page.setViewportSize({ width: 1280, height: 900 });
        await page.getByRole('button', { name: 'Sources', exact: true }).click();
        await page.getByText('Validate Financial Source', { exact: true }).last().click();
        const dialog = page.getByRole('dialog').filter({ visible: true });
        await dialog.locator('input[data-fieldname="source_file"]').fill(uploads[2].name);
        await dialog.locator('input[data-fieldname="source_file"]').press('Tab');
        await dialog.getByRole('button', { name: 'Validate Only', exact: true }).click();
        await dialog.getByText(/REJECTED_SOURCE: the file could not be parsed/).waitFor();
        await dialog.getByRole('button', { name: 'Retain Validation Evidence', exact: true }).click();
        await dialog.getByRole('link', { name: /REJECTED_SOURCE evidence retained/ }).waitFor();
        assert.equal(await dialog.getByRole('button', { name: 'Compare Source with Native GL', exact: true }).isDisabled(), true);
        const direct = base + '/api/resource/Aintrix%20Financial%20Import/' + uploads[2].import_name;
        assert.equal((await page.request.put(direct, { headers, data: { status: 'VALIDATED_ONLY' } })).status(), 403);
        const retained = (await (await page.request.get(direct)).json()).data;
        assert.equal((await page.request.delete(base + '/api/resource/File/' + retained.source_file, { headers })).status(), 417);
        const other = await page.request.get(root + 'aintrix_os.financial_duplicates.get_candidates', { params: { ...args, company: 'Workflow Setup Company' } });
        assert.equal(other.status(), 200); assert.ok(!(await other.json()).message.candidates.some(row => row.reference === reference));
        for (const user of ['Guest', 'phase2-workflow-restricted@example.invalid']) {
            const denied = await browser.newContext(); const actor = await denied.newPage();
            if (user !== 'Guest') { const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'restricted'), 'utf8').trim(); assert.equal((await actor.request.post(root + 'login', { form: { usr: user, pwd } })).status(), 200); }
            for (const method of ['get_candidates', 'export_candidates']) assert.equal((await actor.request.get(root + 'aintrix_os.financial_duplicates.' + method, { params: args })).status(), 403);
            assert.equal((await actor.request.get(direct)).status(), 403);
            assert.equal((await actor.request.get(base + uploads[2].file_url)).status(), 403); await denied.close();
        }
        console.log('PASS persisted CSV/XLSX normalized candidates, immutable rejected-source history, actual Desk review/drill-down controls, formula-safe CSV/XLSX exports, 4 scoped scans, Company isolation and denied users; synthetic evidence retained');
    } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
