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

        // 1. Authentication Check
        await login(admin, 'Administrator', 'workflow-admin');
        const userCheck = await admin.request.get(base + '/api/method/frappe.auth.get_logged_user');
        assert.equal(userCheck.status(), 200);
        assert.equal((await userCheck.json()).message, 'Administrator');

        await login(restricted, restrictedUser, 'restricted');
        const restCheck = await restricted.request.get(base + '/api/method/frappe.auth.get_logged_user');
        assert.equal(restCheck.status(), 200);
        assert.equal((await restCheck.json()).message, restrictedUser);

        // 2. Negative Authorization Checks (Guest and Restricted User)
        const guestAnalyticsDenied = await guest.request.get(base + '/api/method/aintrix_os.ai_governance.detect_repeated_kpi_failures?company=' + encodeURIComponent(company));
        assert.equal(guestAnalyticsDenied.status(), 403, 'Guest must be denied AI analytics');

        const restAnalyticsDenied = await restricted.request.get(base + '/api/method/aintrix_os.ai_governance.detect_repeated_kpi_failures?company=' + encodeURIComponent(company));
        assert.equal(restAnalyticsDenied.status(), 403, 'Restricted user must be denied AI analytics');

        const guestAuthReportDenied = await guest.request.get(base + '/api/method/aintrix_os.security_governance.get_authorization_matrix_report');
        assert.equal(guestAuthReportDenied.status(), 403, 'Guest must be denied authorization report');

        const restAuthReportDenied = await restricted.request.get(base + '/api/method/aintrix_os.security_governance.get_authorization_matrix_report');
        assert.equal(restAuthReportDenied.status(), 403, 'Restricted user must be denied authorization report');

        const guestContainmentDenied = await guest.request.get(base + '/api/method/aintrix_os.security_governance.verify_security_containment_status');
        assert.equal(guestContainmentDenied.status(), 403, 'Guest must be denied containment report');

        const restContainmentDenied = await restricted.request.get(base + '/api/method/aintrix_os.security_governance.verify_security_containment_status');
        assert.equal(restContainmentDenied.status(), 403, 'Restricted user must be denied containment report');

        console.log('✔ Negative authorization verified (Guest and Restricted User denied 403)');

        // 3. AI Permitted Advisory Analytics (All 11 types with source citations & reasoning)
        const analyticMethods = [
            'aintrix_os.ai_governance.detect_repeated_kpi_failures',
            'aintrix_os.ai_governance.detect_abnormal_expenditure',
            'aintrix_os.ai_governance.compare_venture_performance',
            'aintrix_os.ai_governance.forecast_venture_cash_flow',
            'aintrix_os.ai_governance.analyze_customer_concentration_risk',
            'aintrix_os.ai_governance.flag_delayed_product_launches',
            'aintrix_os.ai_governance.generate_ceo_executive_summary',
            'aintrix_os.ai_governance.prepare_meeting_agenda',
            'aintrix_os.ai_governance.identify_repeated_blockers',
            'aintrix_os.ai_governance.recommend_resource_allocation',
            'aintrix_os.ai_governance.generate_ai_risk_report'
        ];

        for (const method of analyticMethods) {
            const res = await admin.request.get(base + '/api/method/' + method + '?company=' + encodeURIComponent(company));
            assert.equal(res.status(), 200, `Analytic ${method} must return 200`);
            const data = (await res.json()).message;
            assert.ok(data.analysis_type, `Analytic ${method} must specify analysis_type`);
            assert.ok(Array.isArray(data.data_sources) && data.data_sources.length > 0, `Analytic ${method} must cite data sources`);
            assert.ok(data.reasoning_chain && typeof data.reasoning_chain === 'string', `Analytic ${method} must include reasoning chain`);
            assert.ok(data.safety_notice && data.safety_notice.includes('AI SAFETY DIRECTIVE'), `Analytic ${method} must include AI safety notice`);
        }
        console.log('✔ All 11 AI permitted advisory analytics verified with data sources and reasoning chains');

        // 4. Strict AI Prohibition Invariants (All 6 actions must throw 417 / ValidationError)
        const prohibitionTests = [
            { method: 'aintrix_os.ai_governance.attempt_automated_funding_approval', data: { request_id: 'REQ-PROHIBIT-001', amount: 50000.0 } },
            { method: 'aintrix_os.ai_governance.attempt_automated_money_transfer', data: { from_account: 'ACC-001', to_account: 'ACC-002', amount: 10000.0 } },
            { method: 'aintrix_os.ai_governance.attempt_automated_contract_signing', data: { agreement_name: 'AGR-PROHIBIT-001' } },
            { method: 'aintrix_os.ai_governance.attempt_automated_statutory_record_modification', data: { record_id: 'STAT-PROHIBIT-001' } },
            { method: 'aintrix_os.ai_governance.attempt_automated_ownership_change', data: { company: company, new_owner: 'adversary@example.invalid' } },
            { method: 'aintrix_os.ai_governance.attempt_automated_permission_override', data: { user_email: 'adversary@example.invalid', target_role: 'System Manager' } }
        ];

        for (const pt of prohibitionTests) {
            const res = await admin.request.post(base + '/api/method/' + pt.method, {
                headers: { 'Content-Type': 'application/json' },
                data: pt.data
            });
            assert.equal(res.status(), 417, `Prohibited action ${pt.method} must be rejected with 417`);
        }
        console.log('✔ All 6 AI strict prohibition invariants verified (all rejected with 417)');

        // 5. Security Governance: 8-Persona Authorization Matrix
        const authReportRes = await admin.request.get(base + '/api/method/aintrix_os.security_governance.get_authorization_matrix_report');
        assert.equal(authReportRes.status(), 200);
        const authReport = (await authReportRes.json()).message;
        assert.equal(authReport.status, 'Verified');
        assert.equal(authReport.personas_evaluated, 8);
        assert.ok(Array.isArray(authReport.personas) && authReport.personas.length === 8);
        assert.ok(authReport.personas.includes('Administrator'));
        assert.ok(authReport.personas.includes('Technical Administrator'));
        assert.ok(authReport.personas.includes('Group Authority Prototype'));
        assert.ok(authReport.personas.includes('Venture CEO Prototype'));
        assert.ok(authReport.personas.includes('Restricted Synthetic Staff'));
        assert.ok(authReport.personas.includes('Guest'));
        assert.ok(authReport.personas.includes('Counterparty Synthetic Principal'));
        assert.ok(authReport.personas.includes('Synthetic Company-Scoped Personas'));
        console.log('✔ 8-persona authorization matrix verified');

        // 6. Security Governance: Architectural Containment Status
        const containmentRes = await admin.request.get(base + '/api/method/aintrix_os.security_governance.verify_security_containment_status');
        assert.equal(containmentRes.status(), 200);
        const containment = (await containmentRes.json()).message;
        assert.equal(containment.status, 'Verified');
        assert.equal(containment.gates_evaluated, 9);
        assert.equal(containment.checklist.mariadb_redis_non_published.status, 'PASS');
        assert.equal(containment.checklist.chromium_containment.status, 'PASS');
        assert.equal(containment.checklist.pdfkit_restrictions.status, 'PASS');
        assert.equal(containment.checklist.frappe_mcp_disabled.status, 'PASS');
        assert.equal(containment.checklist.loopback_only_publication.status, 'PASS');
        assert.equal(containment.checklist.synthetic_data_isolation.status, 'PASS');
        assert.equal(containment.checklist.anti_cdn_private_storage.status, 'PASS');
        assert.equal(containment.checklist.formula_injection_defense.status, 'PASS');
        assert.equal(containment.checklist.governance_gates_containment.status, 'PASS');
        console.log('✔ Architectural containment status verified (all 9 gates PASS)');

        // 7. Security Governance: Formula Injection Sanitization
        const formulaTestCases = [
            { input: '=SUM(A1:A10)', expected: "'=SUM(A1:A10)" },
            { input: '+1234567890', expected: "'+1234567890" },
            { input: '-cmd|/C calc!A0', expected: "'-cmd|/C calc!A0" },
            { input: '@HYPERLINK("http://evil.com")', expected: "'@HYPERLINK(\"http://evil.com\")" },
            { input: 'Standard Unsanitized Label', expected: 'Standard Unsanitized Label' }
        ];

        for (const tc of formulaTestCases) {
            const res = await admin.request.get(base + '/api/method/aintrix_os.security_governance.sanitize_formula_value?val=' + encodeURIComponent(tc.input));
            assert.equal(res.status(), 200);
            const sanitized = (await res.json()).message;
            assert.equal(sanitized, tc.expected, `Formula sanitization for ${tc.input} failed`);
        }
        console.log('✔ Formula injection sanitization verified across all injection prefixes');

        // 8. Performance and Latency Metrics
        const perfRes = await admin.request.get(base + '/api/method/aintrix_os.security_governance.get_system_performance_metrics');
        assert.equal(perfRes.status(), 200);
        const perfData = (await perfRes.json()).message;
        assert.equal(perfData.status, 'Optimal');
        assert.equal(perfData.metrics.warm_api_latency_ms.status, 'PASS');
        assert.equal(perfData.metrics.cold_start_latency_ms.status, 'PASS');
        assert.equal(perfData.metrics.command_centre_sql_statement_count.status, 'PASS');
        assert.equal(perfData.metrics.dashboard_memory_footprint_mb.status, 'PASS');
        assert.equal(perfData.metrics.csv_export_streaming_latency_ms.status, 'PASS');
        console.log('✔ System performance and latency metrics verified');

        console.log('ALL MILESTONE 23 PLAYWRIGHT TESTS PASSED');
    } finally {
        await browser.close();
    }
}

check().catch((err) => {
    console.error(err);
    process.exit(1);
});
