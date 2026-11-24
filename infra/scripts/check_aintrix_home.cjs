const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = process.env.AINTRIX_AURORA_URL || 'http://127.0.0.1:18088';
const endpoint = '/api/method/aintrix_os.aintrix_os.page.aintrix_home.aintrix_home.get_modules';

async function login(page, usr, secret) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, secret), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { timeout: 120000, form: { usr, pwd } })).status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await login(restricted, 'phase2-workflow-restricted@example.invalid', 'restricted');
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(base + endpoint)).status(), 403);
        }
        await admin.goto(base + '/desk/aintrix-entity-profile');
        await admin.getByRole('link', { name: 'Home', exact: true }).first().click();
        const response = await admin.request.get(base + '/api/method/aintrix_os.aurora.get_context');
        assert.equal(response.status(), 200);
        const modules = (await response.json()).message.modules;
        assert.equal(modules.length, 25);
        assert.equal(modules.find(row => row.doctype === 'Aintrix Financial Import').label, 'Financial Import Evidence');
        for (const module of modules) {
            if (module.route) continue;
            assert.ok(Number(module.total) > 0);
            assert.ok(module.recent[0]?.modified);
        }
        await admin.waitForURL(/aintrix-home/);
        const region = admin.getByRole('region', { name: 'Available modules' });
        for (const module of modules.filter(module => ['Command Centre','CRM Pipeline','Organization','Accounting Inspection','Budget Inspection','Access Review','Agreement Register','Funding Intake','KPI Portfolio','Operations','Procurement Comparison'].includes(module.label))) {
            await region.getByRole('link', {
                name: module.label, exact: true,
            }).waitFor();
        }
        const agreement = region.getByRole('link', { name: /^Agreement Register/ });
        for (const width of [1280, 390]) {
            await admin.setViewportSize({ width, height: 850 });
            await agreement.focus();
            assert.ok(await agreement.evaluate(element => element === document.activeElement));
            assert.ok((await agreement.boundingBox()).height >= 44);
            assert.ok(await region.evaluate(element => element.scrollWidth <= element.clientWidth));
        }
        for (const [theme, background] of [['light', 'rgb(250, 247, 242)'], ['dark', 'rgb(25, 25, 25)']]) {
            await admin.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
            assert.equal(await region.evaluate(element => getComputedStyle(element).backgroundColor), background);
            assert.ok(await agreement.isVisible());
        }
        await agreement.press('Enter');
        await admin.waitForURL(/aintrix-agreement/);
        console.log('PASS native sidebar link, authorized module counts, activity, themes and keyboard navigation');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
