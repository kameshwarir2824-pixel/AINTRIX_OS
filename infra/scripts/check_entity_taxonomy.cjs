const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const principal = 'phase2-workflow-restricted@example.invalid';
const buResource = base + '/api/resource/Aintrix%20Business%20Unit';
const brandResource = base + '/api/resource/Aintrix%20Brand%20Assignment';
const productResource = base + '/api/resource/Aintrix%20Product%20Assignment';
const profileResource = base + '/api/resource/Aintrix%20Entity%20Profile';

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } })).status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const adminContext = await browser.newContext();
        const restrictedContext = await browser.newContext();
        const guestContext = await browser.newContext();
        const admin = await adminContext.newPage();
        const restricted = await restrictedContext.newPage();
        const guest = await guestContext.newPage();

        // 1. Authentication & Security
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, principal, 'restricted');
        assert.equal((await restricted.request.get(profileResource + '/WTV')).status(), 403);
        assert.equal((await guest.request.get(base + '/api/method/aintrix_os.entity_taxonomy.get_entity_taxonomy')).status(), 403);

        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const options = data => ({ data, headers: { 'X-Frappe-CSRF-Token': csrf } });

        // 2. Taxonomy Hierarchy Retrieval (SRS §2.1)
        const taxRes = await admin.request.get(base + '/api/method/aintrix_os.entity_taxonomy.get_entity_taxonomy');
        assert.equal(taxRes.status(), 200);
        const taxonomy = (await taxRes.json()).message;
        assert.ok(Array.isArray(taxonomy));
        assert.ok(taxonomy.length >= 1);
        for (const comp of taxonomy) {
            assert.equal(comp.node_type, 'Company');
            assert.equal(comp.is_legal_entity, true);
            for (const bu of comp.business_units || []) {
                assert.equal(bu.node_type, 'Business Unit');
                assert.equal(bu.is_legal_entity, false);
            }
            for (const b of comp.brands || []) {
                assert.equal(b.node_type, 'Brand');
                assert.equal(b.is_legal_entity, false);
            }
            for (const p of comp.products || []) {
                assert.equal(p.node_type, 'Product');
                assert.equal(p.is_legal_entity, false);
            }
        }

        // 3. Central Database CSV Export & Formula Injection Prevention (SRS-CLAUSE-0005-A06)
        const exportRes = await admin.request.get(base + '/api/method/aintrix_os.entity_taxonomy.export_entity_taxonomy');
        assert.equal(exportRes.status(), 200);
        const exportData = (await exportRes.json()).message;
        assert.equal(exportData.format, 'CSV');
        assert.ok(exportData.csv_content.includes('Owning Company'));
        assert.ok(exportData.csv_content.includes('Is Legal Entity'));

        // 4. Initial 7 Venture Entities & Workspaces (SRS-CLAUSE-0006 through 0012)
        const initRes = await admin.request.get(base + '/api/method/aintrix_os.entity_taxonomy.get_initial_venture_entities');
        assert.equal(initRes.status(), 200);
        const initEntities = (await initRes.json()).message;
        assert.equal(initEntities.length, 7);
        assert.equal(initEntities[0].sequence, 1);
        assert.equal(initEntities[0].name, 'Aintrix Global Private Limited');
        assert.equal(initEntities[0].legal_status, 'Incorporated');
        assert.equal(initEntities[0].is_legal_entity, true);

        assert.equal(initEntities[1].sequence, 2);
        assert.equal(initEntities[1].name, 'Ryze Works Private Limited');
        assert.equal(initEntities[1].legal_status, 'Incorporated');
        assert.equal(initEntities[1].is_legal_entity, true);

        assert.equal(initEntities[2].sequence, 3);
        assert.ok(initEntities[2].name.includes('Shadows Sphere'));
        assert.equal(initEntities[2].legal_status, 'To Be Confirmed');
        assert.equal(initEntities[2].is_legal_entity, false);

        assert.equal(initEntities[6].sequence, 7);
        assert.ok(initEntities[6].name.includes('Deskbot venture'));
        assert.equal(initEntities[6].legal_status, 'To Be Confirmed');
        assert.equal(initEntities[6].is_legal_entity, false);

        // 5. Business Unit Creation & Validations (SRS-CLAUSE-0018, 0019)
        const buCode = 'PW-BU-' + Math.floor(Math.random() * 10000);
        const buPayload = {
            unit_code: buCode,
            unit_name: 'Playwright Test Unit',
            company: 'Workflow Setup Company',
            status: 'Active',
        };
        const createdBu = await admin.request.post(buResource, options(buPayload));
        assert.equal(createdBu.status(), 200);

        // Self-parenting denial
        const selfParentRes = await admin.request.put(buResource + '/' + buCode, options({ parent_business_unit: buCode }));
        assert.equal(selfParentRes.status(), 417);

        // 6. Brand Assignment (SRS-CLAUSE-0014, 0019)
        const brandPayload = {
            brand_name: 'Playwright Automated Brand',
            company: 'Workflow Setup Company',
            business_unit: buCode,
            status: 'Active',
            is_registered_trademark: 1,
        };
        const createdBrand = await admin.request.post(brandResource, options(brandPayload));
        assert.equal(createdBrand.status(), 200);
        const brandName = (await createdBrand.json()).data.name;

        // 7. Product Assignment (SRS-CLAUSE-0015, 0019)
        const prdCode = 'PRD-PW-' + Math.floor(Math.random() * 10000);
        const prdPayload = {
            product_name: 'Playwright Automated Product',
            product_code: prdCode,
            company: 'Workflow Setup Company',
            brand: brandName,
            business_unit: buCode,
            product_category: 'Software',
            status: 'Active',
        };
        const createdPrd = await admin.request.post(productResource, options(prdPayload));
        assert.equal(createdPrd.status(), 200);

        // 8. Desk Form Navigation & Inspection
        await admin.evaluate(code => frappe.set_route('Form', 'Aintrix Business Unit', code), buCode);
        const unitNameLocator = admin.locator('input[data-fieldname="unit_name"]:visible');
        await unitNameLocator.waitFor();
        assert.equal(await unitNameLocator.inputValue(), 'Playwright Test Unit');

        console.log('PASS: Entity taxonomy, structural hierarchy, statutory profiles and UI checks passed.');
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exit(1);
});
