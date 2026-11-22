const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const owner = 'phase2-workflow-restricted@example.invalid';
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

        // 1. Authentication
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, owner, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };

        // 2. Create Agreement and Revision Fixture
        const agrDraft = {
            title: 'Signing Browser Test Agreement ' + Date.now(),
            category: 'Corporate',
            agreement_type: 'Service',
            company,
            responsible_owner: owner,
            counterparty: 'Signing Counterparty Corp',
            effective_date: '2026-11-22',
            expiry_date: '2027-11-22',
            retention_classification: 'Permanent Statutory',
            agreement_status: 'Draft',
            review_status: 'Reviewed',
        };
        const agrRes = await admin.request.post(base + '/api/resource/Aintrix%20Agreement', { headers, data: agrDraft });
        assert.equal(agrRes.status(), 200);
        const agreement = (await agrRes.json()).data;

        // Upload private file
        const fileUpload = await admin.request.post(base + '/api/method/upload_file', {
            headers,
            multipart: {
                doctype: 'Aintrix Agreement',
                docname: agreement.name,
                is_private: '1',
                file: {
                    name: agreement.name + '-doc.txt',
                    mimeType: 'text/plain',
                    buffer: Buffer.from('Signing workflow test payload ' + agreement.name),
                },
            },
        });
        assert.equal(fileUpload.status(), 200);
        const uploadedFile = (await fileUpload.json()).message;

        // Create revision
        const revRes = await admin.request.post(base + '/api/resource/Aintrix%20Agreement%20Revision', {
            headers,
            data: {
                agreement: agreement.name,
                document_file: uploadedFile.name,
                reason: 'Initial signing draft for browser test',
            },
        });
        assert.equal(revRes.status(), 200);
        const revision = (await revRes.json()).data;

        // 3. Stage 1: Generate signing package (SRS-CLAUSE-0274-A01, 0292-A01)
        const pkgRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.generate_signing_package',
            {
                headers,
                data: {
                    agreement_name: agreement.name,
                    modality: 'Electronic',
                },
            }
        );
        assert.equal(pkgRes.status(), 200);
        const pkg = (await pkgRes.json()).message;
        assert.equal(pkg.agreement_id, agreement.name);
        assert.equal(pkg.document_version, 1);
        assert.equal(pkg.document_hash, revision.integrity_sha256);

        // 4. Stage 4: Initiate signing sequence (SRS-CLAUSE-0278-A01)
        const seqRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.initiate_signing_sequence',
            {
                headers,
                data: {
                    agreement_name: agreement.name,
                    signatories: JSON.stringify([
                        { role: 'Venture CEO', identity: 'signer-one@example.invalid' },
                        { role: 'Counterparty Rep', identity: 'signer-two@example.invalid' },
                    ]),
                    modality: 'Electronic',
                },
            }
        );
        assert.equal(seqRes.status(), 200);
        const seqData = (await seqRes.json()).message;
        assert.equal(seqData.total_signatories, 2);
        const req1 = seqData.requests[0].request_name;
        const req2 = seqData.requests[1].request_name;

        // 5. Stage 5: Provider dispatch & Sequence enforcement (0279-A01, 0278-A01)
        const dispRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.dispatch_to_signing_provider',
            { headers, data: { request_name_val: req1 } }
        );
        assert.equal(dispRes.status(), 200);

        // Sequence check: Completing req2 before req1 must fail
        const badCompRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.execute_signature_completion',
            { headers, data: { request_name_val: req2 } }
        );
        assert.equal(badCompRes.status(), 417);

        // Complete req1
        const comp1Res = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.execute_signature_completion',
            { headers, data: { request_name_val: req1 } }
        );
        assert.equal(comp1Res.status(), 200);
        assert.equal((await comp1Res.json()).message.status, 'Mock Completed');

        // Complete req2
        await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.dispatch_to_signing_provider',
            { headers, data: { request_name_val: req2 } }
        );
        const comp2Res = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.execute_signature_completion',
            { headers, data: { request_name_val: req2 } }
        );
        assert.equal(comp2Res.status(), 200);

        // 6. Stage 7: Store final executed document (0281-A01, 0291-A01)
        const storeRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.store_final_executed_document',
            { headers, data: { agreement_name: agreement.name } }
        );
        assert.equal(storeRes.status(), 200);
        const storedDoc = (await storeRes.json()).message;
        assert.equal(storedDoc.status, 'stored');
        assert.equal(storedDoc.is_private, true);

        // 7. Stage 8: Audit evidence & 8 mandatory attributes (0282-A01, 0284-0291, 0653-A01/A02)
        const evidenceRes = await admin.request.get(
            base + '/api/method/aintrix_os.signing_governance.assemble_signing_audit_evidence?agreement_name=' + agreement.name
        );
        assert.equal(evidenceRes.status(), 200);
        const evidence = (await evidenceRes.json()).message;
        assert.equal(evidence.mandatory_fields_verified, true);
        assert.equal(evidence.is_retained, true);
        assert.ok(evidence.evidence_sha256.length === 64);

        // 8. Stage 9: Distribution to parties (0283-A01)
        const distRes = await admin.request.post(
            base + '/api/method/aintrix_os.signing_governance.distribute_executed_agreement',
            {
                headers,
                data: {
                    agreement_name: agreement.name,
                    recipients: JSON.stringify(['signer-one@example.invalid', 'signer-two@example.invalid']),
                },
            }
        );
        assert.equal(distRes.status(), 200);
        const dist = (await distRes.json()).message;
        assert.equal(dist.total_recipients, 2);

        // 9. Negative authorization (403 for guest and restricted users)
        const guestAudit = await guest.request.get(
            base + '/api/method/aintrix_os.signing_governance.generate_signing_audit_report'
        );
        assert.equal(guestAudit.status(), 403);

        const restrictedPackage = await restricted.request.post(
            base + '/api/method/aintrix_os.signing_governance.generate_signing_package',
            { data: { agreement_name: agreement.name } }
        );
        assert.equal(restrictedPackage.status(), 403);

        console.log('PASS: Digital Signatures and Signing Workflows verified across all 9 stages and 8 mandatory audit fields.');
        process.exit(0);
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exitCode = 1;
});
