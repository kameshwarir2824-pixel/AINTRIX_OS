const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const company = 'Workflow Setup Company';

const DASHBOARD_METRIC_KEYS = [
    'opening_balance',
    'cash_position',
    'revenue',
    'collections',
    'expenses',
    'payroll',
    'rent_overhead',
    'debt',
    'repayments',
    'receivables',
    'payables',
    'profit_or_loss',
    'cash_flow',
];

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
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');

        await login(restricted, restrictedUser, 'restricted');
        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const headers = { 'X-Frappe-CSRF-Token': csrf };
        const postHeaders = { 'X-Frappe-CSRF-Token': csrf, 'Content-Type': 'application/json' };

        // 2. Negative Authorization (403 for restricted user and guest)
        const guestDenied = await guest.request.get(base + '/api/method/aintrix_os.finance_governance.get_company_financial_dashboard', {
            params: { company },
        });
        assert.equal(guestDenied.status(), 403);

        const restrictedDenied = await restricted.request.get(base + '/api/method/aintrix_os.finance_governance.get_company_financial_dashboard', {
            params: { company },
        });
        assert.equal(restrictedDenied.status(), 403);

        const guestExportDenied = await guest.request.get(base + '/api/method/aintrix_os.finance_governance.export_financial_dashboard', {
            params: { company },
        });
        assert.equal(guestExportDenied.status(), 403);

        const restrictedTxnDenied = await restricted.request.post(base + '/api/method/aintrix_os.finance_governance.record_financial_transaction', {
            data: {
                company,
                posting_date: '2026-06-20',
                amount: 1000,
                currency: 'INR',
                category: 'Revenue',
                counterparty: 'Test',
                description: 'Test',
                payment_method: 'Cash',
            },
        });
        assert.equal(restrictedTxnDenied.status(), 403);

        // 3. SRS-CLAUSE-0148 to 0161: Independent Financial Dashboard (All 13 Metrics)
        const dashRes = await admin.request.get(base + '/api/method/aintrix_os.finance_governance.get_company_financial_dashboard', {
            params: { company, scope: 'Company' },
        });
        assert.equal(dashRes.status(), 200);
        const dash = (await dashRes.json()).message;
        assert.equal(dash.company, company);
        assert.equal(dash.is_consolidated, false);
        assert.equal(dash.result_status, 'SUCCESS');

        const metrics = dash.metrics;
        assert.ok(metrics, 'Metrics object must exist');
        for (const k of DASHBOARD_METRIC_KEYS) {
            assert.ok(metrics[k], `Metric ${k} must exist`);
            assert.ok(metrics[k].label, `Metric ${k} must have label`);
            assert.ok(metrics[k].currency, `Metric ${k} must have currency`);
            assert.ok(metrics[k].validationState, `Metric ${k} must have validationState`);
            assert.ok(metrics[k].period, `Metric ${k} must have period`);
            // Invariant: missing data is never displayed as 0
            if (metrics[k].value === null) {
                assert.equal(metrics[k].validationState, 'missing');
            }
        }

        // Provenance badge
        assert.ok(dash.provenance, 'Provenance must exist');
        assert.equal(dash.provenance.owner, 'Administrator');
        assert.ok(dash.provenance.source);

        // 4. SRS-CLAUSE-0162 & Case 5: Consolidated Reporting with Entity Drill-Down
        const groupRes = await admin.request.get(base + '/api/method/aintrix_os.finance_governance.get_company_financial_dashboard', {
            params: { scope: 'Group' },
        });
        assert.equal(groupRes.status(), 200);
        const groupDash = (await groupRes.json()).message;
        assert.equal(groupDash.is_consolidated, true);
        assert.equal(groupDash.company, 'Consolidated Group');
        assert.ok(Array.isArray(groupDash.company_breakdown));
        assert.ok(groupDash.company_breakdown.length >= 1, 'Consolidated must have entity details');

        // Check first entity in breakdown
        const firstBreakdown = groupDash.company_breakdown[0];
        assert.ok(firstBreakdown.company);
        assert.ok(firstBreakdown.currency);
        assert.ok(firstBreakdown.metrics);
        for (const k of DASHBOARD_METRIC_KEYS) {
            assert.ok(firstBreakdown.metrics[k]);
        }

        // 5. SRS-CLAUSE-0173 to 0186 & Case 4: Financial Transaction Record
        const rnd = Math.random().toString(36).substring(2, 8);
        const txnRes = await admin.request.post(base + '/api/method/aintrix_os.finance_governance.record_financial_transaction', {
            headers: postHeaders,
            data: {
                company,
                posting_date: '2026-06-20',
                amount: 35000.0,
                currency: 'INR',
                category: 'Revenue',
                counterparty: 'Client Bravo Corp',
                description: `Consulting Engagement ${rnd}`,
                payment_method: 'NEFT/RTGS',
                utr_reference: `UTR${rnd}8899`,
                supporting_evidence: `evidence_${rnd}.pdf`,
                approval_status: 'Approved',
                is_completed: true,
            },
        });
        assert.equal(txnRes.status(), 200);
        const txn = (await txnRes.json()).message;
        assert.ok(txn.transaction_id.startsWith('TXN-'));
        assert.equal(txn.company, company);
        assert.equal(Number(txn.amount), 35000);
        assert.equal(txn.category, 'Revenue');
        assert.equal(txn.payment_method, 'NEFT/RTGS');
        assert.equal(txn.audit_hash.length, 64);

        // Fetch transaction
        const fetchRes = await admin.request.get(base + '/api/method/aintrix_os.finance_governance.get_financial_transaction', {
            params: { transaction_id: txn.transaction_id },
        });
        assert.equal(fetchRes.status(), 200);
        const fetched = (await fetchRes.json()).message;
        assert.equal(fetched.transaction_id, txn.transaction_id);
        assert.equal(fetched.audit_hash, txn.audit_hash);

        // 6. Case 4 & Case 8: Rejections
        // Case 4: Completed without evidence
        const noEvidenceRes = await admin.request.post(base + '/api/method/aintrix_os.finance_governance.record_financial_transaction', {
            headers: postHeaders,
            data: {
                company,
                posting_date: '2026-06-20',
                amount: 1000.0,
                currency: 'INR',
                category: 'Payroll',
                counterparty: 'Staff',
                description: 'Salary',
                payment_method: 'Bank Transfer',
                utr_reference: 'UTR123',
                supporting_evidence: '',
                is_completed: true,
            },
        });
        assert.notEqual(noEvidenceRes.status(), 200, 'Completed transaction without evidence must be rejected (Case 4)');

        // Case 8: Inter-company subsidy without linked agreement
        const subsidyRes = await admin.request.post(base + '/api/method/aintrix_os.finance_governance.record_financial_transaction', {
            headers: postHeaders,
            data: {
                company,
                posting_date: '2026-06-20',
                amount: 50000.0,
                currency: 'INR',
                category: 'Inter-company',
                counterparty: 'Workflow Other Entity',
                description: 'Subsidy transfer',
                payment_method: 'Bank Transfer',
                utr_reference: 'UTR555',
                supporting_evidence: 'evidence.pdf',
                linked_agreement: null,
            },
        });
        assert.notEqual(subsidyRes.status(), 200, 'Cross-entity subsidy without linked agreement must be rejected (Case 8)');

        // 7. Case 9: Traceable Reversals (SRS-CLAUSE-0187-A02, 0647)
        const revRes = await admin.request.post(base + '/api/method/aintrix_os.finance_governance.create_reversal_entry', {
            headers: postHeaders,
            data: {
                transaction_id: txn.transaction_id,
                reason: 'Duplicate billing reversal test',
                authorizer: 'Administrator',
            },
        });
        assert.equal(revRes.status(), 200);
        const rev = (await revRes.json()).message;
        assert.equal(rev.is_reversal, true);
        assert.equal(rev.reversal_of, txn.transaction_id);
        assert.ok(rev.description.includes('REVERSAL'));

        // 8. Trial Balance Reconciliation (SRS-CLAUSE-0170, EXEC-04-022, EXEC-04-038)
        const tbRes = await admin.request.get(base + '/api/method/aintrix_os.finance_governance.get_trial_balance_reconciliation', {
            params: { company, from_date: '2026-01-01', to_date: '2026-12-31' },
        });
        assert.equal(tbRes.status(), 200);
        const tb = (await tbRes.json()).message;
        assert.equal(tb.company, company);
        assert.ok(tb.total_debit !== undefined);
        assert.ok(tb.total_credit !== undefined);
        assert.ok(tb.balanced !== undefined);

        // 9. Formula-Safe CSV Export (SRS-CLAUSE-0165, Case 24, EXEC-04-029)
        const expRes = await admin.request.get(base + '/api/method/aintrix_os.finance_governance.export_financial_dashboard', {
            params: { company, file_type: 'CSV' },
        });
        assert.equal(expRes.status(), 200);
        const csvText = await expRes.text();
        assert.ok(csvText.includes('Metric,Value,Currency'));
        // Verify formula injection protection
        for (const line of csvText.split('\n')) {
            for (const cell of line.split(',')) {
                const trimmed = cell.trim().replace(/^"|"$/g, '');
                if (trimmed) {
                    assert.ok(!trimmed.startsWith('=') && !trimmed.startsWith('+') && !trimmed.startsWith('-') && !trimmed.startsWith('@') || trimmed.startsWith("'"),
                        `Cell "${trimmed}" must be formula-sanitized`);
                }
            }
        }

        console.log('PASS check_finance_governance.cjs');
    } finally {
        await browser.close();
    }
}

check().catch(err => {
    console.error(err);
    process.exit(1);
});
