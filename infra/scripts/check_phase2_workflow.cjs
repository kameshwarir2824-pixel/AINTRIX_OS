const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const origin = 'http://127.0.0.1:18088';
const site = 'aintrix-phase2-workflow.localhost';
const company = 'Workflow Test Venture';
const code = 'WTV';
const profile = 'Aintrix Entity Profile';

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const page = await browser.newPage();
        await page.goto(origin + '/login');
        assert.equal(new URL(page.url()).origin, origin);
        const login = await page.request.post(origin + '/api/method/login', {
            form: {
                usr: 'Administrator',
                pwd: fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'workflow-admin'), 'utf8').trim(),
            },
        });
        assert.equal(login.status(), 200);
        await page.goto(origin + '/desk');
        await page.waitForFunction(() => window.frappe?.boot);
        assert.equal(await page.evaluate(() => frappe.boot.sitename), site);
        const records = await page.request.get(origin + '/api/resource/Aintrix%20Entity%20Profile');
        assert.equal(records.status(), 200);
        assert.deepEqual((await records.json()).data, []);
        console.log('PASS disposable Desk site identity and empty registry');

        const field = name => page.locator(`input[data-fieldname="${name}"]:visible`).last();
        const fill = async (name, value) => {
            await field(name).fill(value);
            await field(name).blur();
            await page.waitForFunction(([key, expected]) => cur_frm.doc[key] === expected, [name, value]);
        };
        const save = () => page.evaluate(() => cur_frm.save().catch(() => null));
        const existing = await page.request.get(origin + '/api/resource/Company/' + encodeURIComponent(company));
        if (existing.status() === 404) {
            await page.goto(origin + '/desk/company');
            await page.evaluate(() => frappe.new_doc('Company'));
            await fill('company_name', company);
            await fill('abbr', code);
            await page.evaluate(() => cur_frm.set_value({ default_currency: 'INR', country: 'India' }));
            await save();
            await page.waitForFunction(name => window.cur_frm?.doc.name === name && !cur_frm.is_new(), company);
            console.log('PASS synthetic Company saved through Desk');
        } else {
            assert.equal(existing.status(), 200);
            assert.equal((await existing.json()).data.abbr, code);
            console.log('PASS verified synthetic Company from the previous Desk attempt');
        }

        await page.evaluate(type => frappe.new_doc(type), profile);
        await field('company').fill(company);
        await page.getByText(company, { exact: true }).filter({ visible: true }).last().click();
        await page.waitForFunction(name => cur_frm.doc.company === name, company);
        await fill('entity_code', 'bad code');
        await save();
        await page.getByText(/Entity code must be 2/).filter({ visible: true }).last().waitFor();
        await page.keyboard.press('Escape');
        await fill('entity_code', code);
        await fill('registered_name', 'Workflow Test Original');
        await save();
        await page.waitForFunction(name => window.cur_frm?.doc.name === name && !cur_frm.is_new(), code);
        const detail = page.url();
        await page.goto(detail);
        assert.equal(await field('registered_name').inputValue(), 'Workflow Test Original');
        await fill('registered_name', 'Workflow Test Updated');
        await save();
        await page.waitForFunction(() => window.cur_frm && !cur_frm.is_dirty());
        await page.goto(detail);
        assert.equal(await field('registered_name').inputValue(), 'Workflow Test Updated');
        await page.locator('.timeline-item').filter({ hasText: 'Workflow Test Original' })
            .filter({ hasText: 'Workflow Test Updated' }).first().waitFor();
        const csrf = await page.evaluate(() => frappe.csrf_token);
        const endpoint = origin + '/api/resource/Aintrix%20Entity%20Profile/' + code;
        for (const data of [{ company: 'Workflow Setup Company' }, { entity_code: 'WTV2' }]) {
            const response = await page.request.put(endpoint, {
                headers: { 'X-Frappe-CSRF-Token': csrf }, data,
            });
            assert.ok([400, 417].includes(response.status()));
            assert.match(JSON.stringify(await response.json()), /immutable after creation/);
        }
        const stored = (await (await page.request.get(endpoint)).json()).data;
        assert.equal(stored.company, company);
        assert.equal(stored.entity_code, code);
        console.log('PASS Company and profile creation, validation, edit, reopen, history and immutability');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
