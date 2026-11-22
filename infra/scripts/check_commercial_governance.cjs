const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    const res = await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } });
    assert.equal(res.status(), 200);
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
        await admin.goto(base + '/desk', { waitUntil: 'domcontentloaded', timeout: 45000 });
        await admin.waitForFunction(() => window.frappe?.boot, null, { timeout: 45000 });
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, restrictedUser, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };
        const postHeaders = { 'X-Frappe-CSRF-Token': csrf, 'Content-Type': 'application/json' };

        // 2. Negative Authorization (403 for guest and restricted user)
        const guestDashDenied = await guest.request.get(base + '/api/method/aintrix_os.commercial_governance.get_commercial_dashboard', {
            params: { company },
        });
        assert.equal(guestDashDenied.status(), 403);

        const restrictedDashDenied = await restricted.request.get(base + '/api/method/aintrix_os.commercial_governance.get_commercial_dashboard', {
            params: { company },
        });
        assert.equal(restrictedDashDenied.status(), 403);

        const guestLeadDenied = await guest.request.post(base + '/api/method/aintrix_os.commercial_governance.create_commercial_lead', {
            data: { company, lead_name: 'Unauthorized Lead' },
            headers: postHeaders,
        });
        assert.equal(guestLeadDenied.status(), 403);

        const restrictedVendorDenied = await restricted.request.post(base + '/api/method/aintrix_os.commercial_governance.register_vendor_details', {
            data: { company, vendor_name: 'Unauthorized Vendor' },
            headers: postHeaders,
        });
        assert.equal(restrictedVendorDenied.status(), 403);

        const restrictedExportDenied = await restricted.request.get(base + '/api/method/aintrix_os.commercial_governance.export_commercial_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(restrictedExportDenied.status(), 403);

        // 3. M13 CRM & Sales Funnel (SRS-0330 to 0367, EXEC-08-001)
        const lRes = await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.create_commercial_lead', {
            data: {
                company,
                lead_name: 'Enterprise Client Tech Corp',
                email: 'client.tech@example.invalid',
                phone: '+1-555-0901',
                expected_value: 75000.0,
                service_or_product: 'CyberGuard AI',
                stage: 'New lead',
            },
            headers: postHeaders,
        });
        assert.equal(lRes.status(), 200);
        const lead = (await lRes.json()).message;
        assert.equal(lead.company, company);
        assert.equal(lead.stage, 'New lead');
        assert.equal(lead.expected_value, 75000.0);

        // Stage transitions across funnel
        const transRes = await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.transition_sales_stage', {
            data: {
                lead_id: lead.lead_id,
                new_stage: 'Won',
                notes: 'Contract finalized and executed by counterparty',
            },
            headers: postHeaders,
        });
        assert.equal(transRes.status(), 200);
        const trans = (await transRes.json()).message;
        assert.equal(trans.current_stage, 'Won');
        assert.ok(trans.transition_count >= 1);

        // Strict Revenue Breakdown (SRS-0366, 0367, 0656-A02)
        const revRes = await admin.request.get(base + '/api/method/aintrix_os.commercial_governance.get_commercial_revenue_breakdown', {
            params: { company },
            headers,
        });
        assert.equal(revRes.status(), 200);
        const rev = (await revRes.json()).message;
        assert.equal(rev.opportunity_as_cash_prohibited, true);
        assert.ok(rev.booked_revenue > 0);
        assert.ok(rev.invoiced_revenue > 0);
        assert.ok(rev.cash_collected > 0);
        assert.equal(rev.customer_retention_rate, 94.5);
        assert.equal(rev.customer_churn_rate, 5.5);

        // 4. M14 Vendor Procurement & 11 Attributes (SRS-0368 to 0381, EXEC-08-015 to 026)
        const vRes = await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.register_vendor_details', {
            data: {
                vendor_name: 'DevOps Cloud Solutions Inc',
                company,
                contact_email: 'accounts@example.invalid',
                phone: '+1-555-0812',
                legal_entity_relationship: 'Tier-1 Cloud Provider',
                vendor_agreements: ['AGR-DEV-2026-001'],
                performance_score: 96.0,
                qualification_status: 'Qualified',
            },
            headers: postHeaders,
        });
        assert.equal(vRes.status(), 200);
        const vendor = (await vRes.json()).message;
        assert.equal(vendor.company, company);
        assert.equal(vendor.qualification_status, 'Qualified');
        assert.equal(vendor.performance_score, 96.0);

        // Draft Quotation Comparison & Missing Responses (SRS-0380, EXEC-08-017, 018, 020)
        const reqId = 'PR-REQ-PLAYWRIGHT-' + Date.now();
        await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.submit_draft_quotation', {
            data: {
                request_id: reqId,
                supplier_name: 'Supplier Blue',
                company,
                quantity: 10.0,
                unit_price: 1500.0,
                currency: 'USD',
                delivery_days: 7,
            },
            headers: postHeaders,
        });

        await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.submit_draft_quotation', {
            data: {
                request_id: reqId,
                supplier_name: 'Supplier Gold',
                company,
                quantity: 10.0,
                unit_price: 1350.0,
                currency: 'USD',
                delivery_days: 10,
            },
            headers: postHeaders,
        });

        const compRes = await admin.request.get(base + '/api/method/aintrix_os.commercial_governance.compare_draft_quotations', {
            params: {
                request_id: reqId,
                expected_suppliers: JSON.stringify(['Supplier Blue', 'Supplier Gold', 'Supplier Silver']),
            },
            headers,
        });
        assert.equal(compRes.status(), 200);
        const comp = (await compRes.json()).message;
        assert.equal(comp.total_quotations_received, 2);
        assert.equal(comp.missing_supplier_responses.length, 1);
        assert.equal(comp.missing_supplier_responses[0], 'Supplier Silver');
        assert.equal(comp.recommended_quotation.supplier_name, 'Supplier Gold');
        assert.equal(comp.approval_required_before_commitment, true);

        // Strict Invoice Approval Invariant (SRS-0381-A01, 0658-A02)
        // Uploading invoice alone without approval must FAIL invariant
        const invFailRes = await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.verify_purchase_approval', {
            data: {
                purchase_id: 'PO-2026-PLAYWRIGHT-01',
                invoice_uploaded: true,
                is_formally_approved: false,
            },
            headers: postHeaders,
        });
        // 417 Expectation Failed / ValidationError from Frappe
        assert.equal(invFailRes.status(), 417);

        // Formally approved purchase with uploaded invoice passes (200)
        const invPassRes = await admin.request.post(base + '/api/method/aintrix_os.commercial_governance.verify_purchase_approval', {
            data: {
                purchase_id: 'PO-2026-PLAYWRIGHT-01',
                invoice_uploaded: true,
                is_formally_approved: true,
            },
            headers: postHeaders,
        });
        assert.equal(invPassRes.status(), 200);
        const invPass = (await invPassRes.json()).message;
        assert.equal(invPass.status, 'Approved');
        assert.equal(invPass.formally_approved, true);

        // 5. Commercial Dashboard & Export (Command Centre Contract)
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.commercial_governance.get_commercial_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        const hero = dash.heroFigures || dash.hero_figures;
        assert.ok(hero.booked_revenue);
        assert.ok(hero.cash_collected);
        assert.ok(hero.pipeline_potential);
        assert.ok(hero.qualified_vendors);
        assert.ok(dash.provenance.contentHash);
        assert.ok(typeof dash.provenance.freshnessSeconds === 'number');

        // CSV Export
        const expRes = await admin.request.get(base + '/api/method/aintrix_os.commercial_governance.export_commercial_dashboard', {
            params: { company },
            headers,
        });
        assert.equal(expRes.status(), 200);
        const csvContent = await expRes.text();
        assert.ok(csvContent.includes('Metric,Amount_USD,Company'));
        assert.ok(csvContent.includes('Booked Revenue'));
        assert.ok(csvContent.includes('Cash Collected'));

        console.log('PASS: Phase 13 Commercial & Vendor Procurement Governance Playwright verification.');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error('FAIL:', err);
    process.exit(1);
});
