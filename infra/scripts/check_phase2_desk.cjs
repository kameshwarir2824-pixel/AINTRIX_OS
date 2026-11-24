const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18087';
const secrets = process.env.AINTRIX_PHASE2_SECRET_DIR;
const registry = '/api/resource/Aintrix%20Entity%20Profile';
const detail = '/desk/aintrix-entity-profile/DMA';

async function login(page, user, secret) {
    const response = await page.request.post(base + '/api/method/login', {
        form: { usr: user, pwd: fs.readFileSync(path.join(secrets, secret), 'utf8').trim() },
    });
    assert.equal(response.status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        admin.setDefaultNavigationTimeout(60000);
        admin.setDefaultTimeout(60000);
        const errors = [];
        admin.on('pageerror', error => errors.push(error.message));
        await login(admin, 'Administrator', 'admin');
        for (const [route, expected] of [
            ['/desk/aintrix-entity-profile', 'List View'],
            [detail, 'Registration Reference'],
            ['/desk/company/view/tree', 'Demo Group'],
        ]) {
            await admin.goto(base + route);
            await admin.getByText(expected, { exact: true }).first().waitFor();
            assert.doesNotMatch(admin.url(), /setup-wizard/);
            console.log('PASS Administrator Desk', route);
        }
        await admin.goto(base + '/desk/setup/company/Demo%20Venture%20Alpha');
        await admin.getByRole('button', { name: 'Entity Profile', exact: true }).click({ timeout: 20000 });
        await admin.getByText('DMA', { exact: true }).filter({ visible: true }).first().waitFor({ timeout: 20000 });
        assert.match(admin.url(), /aintrix-entity-profile/);
        console.log('PASS Company-to-registry navigation');
        await admin.getByRole('link', { name: 'Aintrix Entity Profile', exact: true }).first().click();
        await admin.getByText('List View', { exact: true }).first().waitFor();
        const inactiveFilter = admin.locator('input[data-fieldname="inactive"]:visible');
        const alphaRow = admin.getByText('Demo Venture Alpha', { exact: true }).filter({ visible: true }).first();
        await alphaRow.waitFor();
        await inactiveFilter.check();
        await alphaRow.waitFor({ state: 'hidden', timeout: 8000 });
        await inactiveFilter.uncheck();
        await alphaRow.waitFor({ timeout: 8000 });
        const idFilter = admin.locator('input[data-fieldname="name"]:visible');
        await idFilter.fill('DMA');
        await idFilter.press('Enter');
        await alphaRow.waitFor({ timeout: 8000 });
        await idFilter.fill('');
        await idFilter.press('Enter');
        console.log('PASS AINTRIX sidebar shortcut, registry ID search and inactive filter toggle');

        await admin.goto(base + detail);
        const profileCsrf = await admin.evaluate(() => frappe.csrf_token);
        const profileApi = base + registry;
        const requestOptions = data => ({ headers: { 'X-Frappe-CSRF-Token': profileCsrf }, data });
        const invalid = await admin.request.post(profileApi, requestOptions({
            company: 'Demo Venture Alpha', entity_code: 'bad code',
        }));
        assert.ok([400, 417].includes(invalid.status()));
        assert.match(JSON.stringify(await invalid.json()), /Entity code must be/);
        for (const data of [{ company: 'Demo Venture Beta' }, { entity_code: 'DZZ' }]) {
            const denied = await admin.request.put(profileApi + '/DMA', requestOptions(data));
            assert.ok([400, 417].includes(denied.status()));
            assert.match(JSON.stringify(await denied.json()), /immutable after creation/);
        }
        const unchanged = (await (await admin.request.get(profileApi + '/DMA')).json()).data;
        assert.equal(unchanged.company, 'Demo Venture Alpha');
        assert.equal(unchanged.entity_code, 'DMA');
        console.log('PASS invalid code and immutable identifiers rejected by the server');
        const history = admin.locator('.timeline-item').filter({ hasText: 'Synthetic recovery sample' });
        await history.first().waitFor({ timeout: 8000 });
        console.log('PASS existing registry change visible in Desk timeline');

        const hierarchyButton =admin.getByRole('button', { name: 'Company Hierarchy', exact: true });
        await hierarchyButton.waitFor();
        await admin.getByRole('button', { name: 'Linked Company', exact: true }).click();
        await admin.getByRole('button', { name: 'Entity Profile', exact: true }).waitFor();
        assert.match(admin.url(), /company\/Demo%20Venture%20Alpha/);
        console.log('PASS registry-to-Company navigation');

        await admin.goto(base + detail);
        await hierarchyButton.waitFor();
        for (const width of [1280, 390]) {
            await admin.setViewportSize({ width, height: 900 });
            const labelVisible = await admin.getByText('Registration Reference', { exact: true }).isVisible();
            const styles = await admin.getByText('Company Hierarchy', { exact: true }).first().evaluate(label => {
                const button = label.closest('button') || label;
                const computed = getComputedStyle(button);
                return {
                    color: computed.color,
                    background: computed.backgroundColor,
                    auroraAccent: computed.getPropertyValue('--accent-button').trim(),
                    visible: button.getBoundingClientRect().width > 0,
                };
            });
            assert.ok(styles.visible && labelVisible);
            assert.equal(styles.background, 'rgb(216, 150, 93)');
            assert.equal(styles.color, 'rgb(26, 26, 26)');
            assert.equal(styles.auroraAccent.toLowerCase(), '#d8965d');
            assert.ok((await hierarchyButton.boundingBox()).height >= 44);
            console.log('Registry button computed styles', width, { ...styles, labelVisible });
            await admin.screenshot({ path: path.join(secrets, 'phase2-profile-' + width + '.png') });
        }
        await hierarchyButton.click();
        await admin.getByText('Company Tree', { exact: true }).first().waitFor();
        console.log('PASS mobile hierarchy action');

        await admin.setViewportSize({ width: 1280, height: 900 });
        await admin.goto(base + detail);
        await hierarchyButton.waitFor();
        const actionTheme = await hierarchyButton.evaluate(button => {
            const root = document.documentElement;
            const previous = root.getAttribute('data-theme');
            const panel = button.closest('.aintrix-registry-actions');
            const tokens = ['--bg-primary', '--bg-dark', '--text-primary', '--text-secondary',
                '--text-light', '--accent-button', '--border-dark', '--border-light'];
            const measured = {};
            try {
                for (const mode of ['light', 'dark']) {
                    root.dataset.theme = mode;
                    const styles = getComputedStyle(panel);
                    measured[mode] = {
                        surface: styles.backgroundColor,
                        text: styles.color,
                        tokens: tokens.map(token => styles.getPropertyValue(token).trim().toLowerCase()),
                    };
                }
            } finally {
                if (previous === null) root.removeAttribute('data-theme');
                else root.dataset.theme = previous;
            }
            return measured;
        });
        const palette = ['#f4eee5', '#0d0d0d', '#1a1a1a', '#666666', '#ffffff', '#d8965d', '#333333', '#d1c9bf'];
        assert.deepEqual(actionTheme.light, { surface: 'rgb(244, 238, 229)', text: 'rgb(26, 26, 26)', tokens: palette });
        assert.deepEqual(actionTheme.dark, { surface: 'rgb(13, 13, 13)', text: 'rgb(255, 255, 255)', tokens: palette });
        console.log('PASS scoped AURORA palette in light and dark');
        await hierarchyButton.focus();
        assert.ok(await hierarchyButton.evaluate(button => document.activeElement === button));
        await admin.keyboard.press('Enter');
        await admin.getByText('Company Tree', { exact: true }).first().waitFor();
        console.log('PASS keyboard activation of Company Hierarchy');
        assert.deepEqual(errors, []);
        assert.equal((await admin.request.get(base + registry + '/DMA')).status(), 200);

        const guest = await browser.newPage();
        const restricted = await browser.newPage();
        await login(restricted, 'phase2-browser-restricted@example.invalid', 'restricted');
        for (const route of [registry, registry + '/DMA', '/api/resource/Company/Demo%20Venture%20Alpha']) {
            assert.equal((await restricted.request.get(base + route)).status(), 403);
            console.log('PASS restricted REST denial', route);
        }
        const fileQuery = new URLSearchParams({
            fields: JSON.stringify(['name', 'file_url']),
            filters: JSON.stringify({
                attached_to_doctype: 'Aintrix Entity Profile',
                attached_to_name: 'DMA',
            }),
        });
        const fileMetadata = await admin.request.get(base + '/api/resource/File?' + fileQuery);
        assert.equal(fileMetadata.status(), 200);
        const [{ name: fileId, file_url: asset }] = (await fileMetadata.json()).data;
        assert.match(asset, /^\/private\/files\//);
        const fileRecord = '/api/resource/File/' + encodeURIComponent(fileId);
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const refused = await admin.request.put(base + fileRecord, {
            headers: { 'X-Frappe-CSRF-Token': csrf },
            data: { is_private: 0 },
        });
        assert.ok([400, 417].includes(refused.status()));
        assert.match(JSON.stringify(await refused.json()), /must be private/);
        for (const actor of [restricted, guest]) {
            assert.ok([401, 403].includes((await actor.request.get(base + fileRecord)).status()));
        }
        console.log('PASS private File cannot be published and direct metadata stays restricted');
        const privateFile = await admin.request.get(base + asset);
        assert.equal(privateFile.status(), 200);
        assert.match(await privateFile.text(), /synthetic Phase 2 recovery evidence/);
        assert.equal((await restricted.request.get(base + asset)).status(), 403);

        assert.equal((await guest.request.get(base + asset)).status(), 403);
        console.log('PASS private attachment access for Administrator and denial for Guest and restricted user');

        for (const [doctype, txt, expected] of [
            ['Aintrix Entity Profile', 'DMA', 'DMA'],
            ['Company', 'Demo Venture Alpha', 'Demo Venture Alpha'],
        ]) {
            const route = '/api/method/frappe.desk.search.search_link?' + new URLSearchParams({ doctype, txt });
            const allowed = await admin.request.get(base + route);
            assert.equal(allowed.status(), 200);
            assert.ok((await allowed.json()).message.some(row => row.value === expected));
            for (const actor of [restricted, guest]) {
                const denied = await actor.request.get(base + route);
                assert.ok([401, 403].includes(denied.status()) ||
                    (denied.ok() && (await denied.json()).message.length === 0));
            }
            console.log('PASS autocomplete boundary', doctype);
        }
        const report = '/api/method/frappe.desk.reportview.get?' + new URLSearchParams({
            doctype: 'Aintrix Entity Profile', fields: JSON.stringify(['name']), page_length: '10',
        });
        const reportResult = await admin.request.get(base + report);
        assert.equal(reportResult.status(), 200);
        assert.ok(JSON.stringify((await reportResult.json()).message).includes('DMA'));
        for (const actor of [restricted, guest]) {
            assert.ok([401, 403].includes((await actor.request.get(base + report)).status()));
        }
        console.log('PASS native report view boundary');
        for (const format of ['CSV', 'Excel']) {
            const route = '/api/method/frappe.desk.reportview.export_query?' + new URLSearchParams({
                doctype: 'Aintrix Entity Profile', fields: JSON.stringify(['name']),
                file_format_type: format,
            });
            const allowed = await admin.request.get(base + route);
            assert.equal(allowed.status(), 200);
            const content = await allowed.body();
            assert.ok(format === 'CSV' ? content.toString().includes('DMA') : content.subarray(0, 2).toString() === 'PK');
            for (const actor of [restricted, guest]) {
                assert.ok([401, 403].includes((await actor.request.get(base + route)).status()));
            }
            console.log('PASS native report export', format);
        }

        for (const actor of [restricted, guest]) {
            const metadata = await actor.request.get(base + '/api/resource/File?' + fileQuery);
            assert.ok([401, 403].includes(metadata.status()) ||
                (metadata.ok() && (await metadata.json()).data.length === 0));
        }
        console.log('PASS restricted profile attachment metadata denial');
        for (const format of ['CSV', 'Excel']) {
            const route = '/api/method/frappe.core.doctype.data_export.exporter.export_data?' + new URLSearchParams({
                doctype: 'Aintrix Entity Profile',
                select_columns: JSON.stringify({ 'Aintrix Entity Profile': ['name', 'entity_code'] }),
                filters: JSON.stringify([['name', '=', 'DMA']]),
                with_data: '1',
                file_type: format,
            });
            const allowed = await admin.request.get(base + route);
            assert.equal(allowed.status(), 200);
            const content = await allowed.body();
            if (format === 'CSV') {
                assert.match(content.toString(), /DMA/);
                assert.doesNotMatch(content.toString(), /DMB|DMG/);
            } else {
                assert.equal(content.subarray(0, 2).toString(), 'PK');
            }
            for (const actor of [restricted, guest]) {
                assert.ok([401, 403].includes((await actor.request.get(base + route)).status()));
            }
            console.log('PASS Data Export tool API', format);
        }

        const pdf ='/api/method/frappe.utils.print_format.download_pdf?' + new URLSearchParams({
            doctype: 'Aintrix Entity Profile', name: 'DMA', no_letterhead: '1', pdf_generator: 'wkhtmltopdf',
        });
        const rendered = await admin.request.get(base + pdf);


        for (const actor of [restricted, guest]) {
            assert.ok([401, 403].includes((await actor.request.get(base + pdf)).status()));
        }
        console.log('PASS PDF permission denial');




        await restricted.goto(base + detail);
        await restricted.waitForLoadState('networkidle');
        assert.equal(await restricted.getByText('Registration Reference', { exact: true }).count(), 0);
        console.log('PASS restricted direct route did not render profile fields');
        assert.equal(rendered.status(), 200, 'Administrator must receive a rendered PDF');
        assert.equal((await rendered.body()).subarray(0, 5).toString(), '%PDF-');
        console.log('PASS Administrator PDF rendering');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error.message);
    process.exitCode = 1;
});
























