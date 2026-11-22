const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Test Venture';
const counterparty = 'Acme Global Solutions LLC';
const signerEmail = 'representative@example.invalid';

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
        const userCheck = await admin.request.get(base + '/api/method/frappe.auth.get_logged_user');
        assert.equal(userCheck.status(), 200);
        assert.equal((await userCheck.json()).message, 'Administrator');

        await login(restricted, restrictedUser, 'restricted');
        const restCheck = await restricted.request.get(base + '/api/method/frappe.auth.get_logged_user');
        assert.equal(restCheck.status(), 200);
        assert.equal((await restCheck.json()).message, restrictedUser);

        const postHeaders = { 'Content-Type': 'application/json' };

        // Ensure an agreement with revisions exists to test portal on
        const revRes = await admin.request.get(base + '/api/resource/Aintrix Agreement Revision?limit=1');
        const revData = await revRes.json();
        assert.ok(revData.data && revData.data.length > 0, 'No Aintrix Agreement Revision found');
        const revDocRes = await admin.request.get(base + '/api/resource/Aintrix Agreement Revision/' + encodeURIComponent(revData.data[0].name));
        const agrName = (await revDocRes.json()).data.agreement;
        assert.ok(agrName, 'Agreement name must exist on revision');

        const agrDocRes = await admin.request.get(base + '/api/resource/Aintrix Agreement/' + encodeURIComponent(agrName));
        const agrDoc = (await agrDocRes.json()).data;
        if (agrDoc.agreement_status !== 'Draft' && agrDoc.agreement_status !== 'Pending Signatures') {
            await admin.request.put(base + '/api/resource/Aintrix Agreement/' + encodeURIComponent(agrName), {
                headers: { 'Content-Type': 'application/json' },
                data: { agreement_status: 'Draft' }
            });
        }

        // 2. Negative Authorization (403 for guest and restricted user creating invitations)
        const guestInvDenied = await guest.request.post(base + '/api/method/aintrix_os.counterparty_portal.create_counterparty_invitation', {
            data: { agreement_name: agrName, counterparty_signer_email: signerEmail },
        });
        assert.equal(guestInvDenied.status(), 403, 'Guest must be denied invitation creation');

        const restrictedInvDenied = await restricted.request.post(base + '/api/method/aintrix_os.counterparty_portal.create_counterparty_invitation', {
            data: { agreement_name: agrName, counterparty_signer_email: signerEmail },
        });
        assert.equal(restrictedInvDenied.status(), 403, 'Restricted user must be denied invitation creation');

        // 3. Admin creates counterparty invitation (V2-P33-B06, B20)
        const createRes = await admin.request.post(base + '/api/method/aintrix_os.counterparty_portal.create_counterparty_invitation', {
            headers: postHeaders,
            data: {
                agreement_name: agrName,
                counterparty_signer_email: signerEmail,
                counterparty_signer_name: 'Alex Rivera',
                expiry_hours: 48,
            },
        });
        if (createRes.status() !== 200) {
            console.error('createRes error:', await createRes.text());
        }
        assert.equal(createRes.status(), 200);
        const inv = (await createRes.json()).message;
        assert.ok(inv.token, 'Token must be present in creation result');
        assert.ok(inv.portal_link, 'Portal link must be present');
        assert.equal(inv.minimal_invite_email.contains_sensitive_financials, false, 'Invite email must not contain sensitive financials');

        const token = inv.token;

        // 4. Guest Counterparty Portal Session (V2-P33-B04, B07, B08, B16, B17, B18)
        // External visitor has NO ERP membership and cannot access Desk or internal finance
        const sessRes = await guest.request.get(base + '/api/method/aintrix_os.counterparty_portal.get_counterparty_portal_session', {
            params: { token },
        });
        assert.equal(sessRes.status(), 200);
        const session = (await sessRes.json()).message;

        assert.equal(session.status, 'Active');
        assert.ok(session.legal_state);
        assert.equal(session.safety_and_disclaimer.no_erp_membership, true);
        assert.equal(session.safety_and_disclaimer.approval_is_not_execution, true);
        assert.ok(session.agreement.material_terms.length >= 4);
        assert.equal(session.provider.name, 'Aintrix Mock ESP (Synthetic Lab Adapter)');
        assert.ok(session.signer.signing_on_behalf_of);

        // 5. Secure Document Download with Anti-CDN No-Cache Headers (V2-P33-B08, B21, B22)
        const dlRes = await guest.request.get(base + '/api/method/aintrix_os.counterparty_portal.download_counterparty_document', {
            params: { token },
        });
        if (dlRes.status() !== 200) {
            console.error('dlRes error:', await dlRes.text());
        }
        assert.equal(dlRes.status(), 200);
        const dlData = await dlRes.json();
        assert.equal(dlData.message.status, 'success');
        assert.equal(dlData.message.cache_control, 'private, no-store, no-cache, must-revalidate');
        assert.equal(dlData.message.is_private, true);
        assert.ok(dlData.message.content_length > 0);

        // 6. Simulated Outage & Failure Handling (V2-P33-B13-A02, B13-A04)
        const outageRes = await guest.request.post(base + '/api/method/aintrix_os.counterparty_portal.submit_counterparty_signature', {
            headers: { 'Content-Type': 'application/json' },
            data: {
                token,
                explicit_consent: true,
                simulate_provider_outage: true,
            },
        });
        assert.equal(outageRes.status(), 200);
        const outageData = (await outageRes.json()).message;
        assert.equal(outageData.executed, false, 'Never mark executed on timeout');
        assert.equal(outageData.error_code, 'PROVIDER_TIMEOUT');
        assert.ok(outageData.retry_path);
        assert.equal(outageData.support_contact, 'legal-support@example.invalid');

        // 7. Successful Mock Signature Execution (V2-P33-B09, B10, B11, B12)
        const execRes = await guest.request.post(base + '/api/method/aintrix_os.counterparty_portal.submit_counterparty_signature', {
            headers: { 'Content-Type': 'application/json' },
            data: {
                token,
                explicit_consent: true,
                signatory_full_name: 'Alex Rivera',
                designation: 'Managing Director',
            },
        });
        assert.equal(execRes.status(), 200);
        const execData = (await execRes.json()).message;
        assert.equal(execData.status, 'Success');
        assert.equal(execData.executed, true);
        assert.equal(execData.legal_state, 'Executed');
        assert.ok(execData.receipt.receipt_hash);
        assert.equal(execData.receipt.signer_name, 'Alex Rivera');
        assert.equal(execData.receipt.designation, 'Managing Director');

        // 8. Receipt Verification & Audit Evidence (V2-P33-B12-A01 to A06)
        const receiptRes = await guest.request.get(base + '/api/method/aintrix_os.counterparty_portal.get_counterparty_execution_receipt', {
            params: { token },
        });
        assert.equal(receiptRes.status(), 200);
        const receiptData = (await receiptRes.json()).message;
        assert.equal(receiptData.status, 'Executed');
        assert.equal(receiptData.download_receipt_available, true);
        assert.equal(receiptData.receipt.receipt_hash, execData.receipt.receipt_hash);
        assert.ok(receiptData.audit_trail.length >= 2, 'Audit trail must record access and execution events');

        console.log('PASS: Phase 8 External Counterparty Signing Portal Playwright verification.');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error('FAIL:', err);
    process.exit(1);
});
