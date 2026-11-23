# Report 11: Independent Auditor Handoff Dossier

**Document Reference:** `docs/engineering/rc1/11_independent_auditor_handoff_dossier.md`  
**Governing Category:** Category G (8 Locked Assertions requiring Independent Review & Verification)  
**Target Audience:** Independent DevSecOps Auditors, Third-Party Penetration Testers & SOC 2 Assessors  
**Verification Date:** 23 November 2026  

---

## 1. Overview & Category G Assertions

Category G encompasses **8 locked assertions** that by definition cannot be certified by the implementing engineering agent:
1. `SRS-CLAUSE-0591-A01`: User acceptance testing (UAT).
2. `SRS-CLAUSE-0592-A01`: Group Authority and selected venture CEOs test before launch.
3. `V2-P22-B10-A01`: Staging environment testing with representative transaction volumes.
4. `V2-P22-B10-A02`: Staging environment permission verification across real personas.
5. `V2-P22-B10-A03`: Staging environment performance profiling under real network latency.
6. `V2-P22-B10-A04`: Formal human UAT execution and sign-off.
7. `V2-P25-B10-A01`: Consolidation reporting verification (venture details remain separated).
8. `V2-P25-B10-A02`: Inter-company elimination professionally validated by independent chartered accountants.

This dossier provides independent auditors with the complete architectural blueprint, threat model, API inventory, data flows, and verification instructions necessary to conduct an authoritative audit.

---

## 2. System Architecture & Component Inventory

```
[ User Browser / Portal Guest ]
              │ (HTTP / HTTPS)
              ▼
[ Nginx Reverse Proxy Container ] (Port 18088 / 8080)
  - Security Headers (HSTS, CSP, X-Frame-Options)
  - Anti-CDN no-cache rules for private documents
              │ (Reverse Proxy)
              ▼
[ Gunicorn / Frappe Python Backend Workers ]
  - Python 3.14 virtualenv
  - Aintrix OS Custom Governance Controllers
  - Native ERPNext v16 Accounting Engine
              │ (Internal Docker Bridge Network)
      ┌───────┴───────┐
      ▼               ▼
[ MariaDB 11.8 ]  [ Redis 8.6 ]
(Non-published)   (Cache & Background Queue)
```

- **Repository Root:** `C:\Users\ashok\OneDrive\Desktop\AINTRIX_OS`
- **Application App Directory:** `apps/aintrix_os/aintrix_os`
- **Database Engine:** MariaDB 11.8 (Internal port 3306)
- **Cache & Message Broker:** Redis 8.6 Alpine (Internal port 6379)
- **Container Runtime:** Docker Desktop Engine on Windows Host

---

## 3. Data Flow & Security Boundary Map

1. **Venture Ingress & Scoping:**
   - Client sends authenticated request with `sid` cookie.
   - Frappe session resolves caller User.
   - AINTRIX hooks inspect caller's `Aintrix Entity Profile` and active role permissions.
   - If caller's assigned company does not match the requested resource `company`, request is rejected with HTTP 403 Forbidden.
2. **Document & File Security:**
   - Raw contract files and financial workbooks are stored in `/home/frappe/frappe-bench/sites/<site>/private/files/`.
   - Nginx protects this location with `internal;` location blocks. Direct access returns HTTP 404/403.
   - Files are served exclusively through `frappe.handler.download_file` via `X-Accel-Redirect` after verifying document permission.
3. **AI Model Boundary:**
   - AI endpoints are strictly read-only and analytical (`execute_ai_executive_briefing`).
   - Operational mutation invariants reject execution with HTTP 417 Expectation Failed.

---

## 4. Instructions for Independent Verification

Independent auditors can reproduce 100% of the engineering evidence using the following commands:
1. **Frontend QA & Accessibility:**
   ```powershell
   $env:AINTRIX_PHASE2_SECRET_DIR = "$env:LOCALAPPDATA\AINTRIX\phase2"
   $env:NODE_PATH = "$env:LOCALAPPDATA\AINTRIX\phase2\browser-tools\node_modules"
   node infra/scripts/check_all_frontend_pages_qa.cjs
   node infra/scripts/check_aurora_accessibility.cjs
   ```
2. **Backend Regression & Security QA:**
   ```powershell
   docker exec -w /home/frappe/frappe-bench aintrix-phase2-backend-1 bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_cross_module_regression_16_workflows
   docker exec -w /home/frappe/frappe-bench aintrix-phase2-backend-1 bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_milestone23_architecture_security_qa
   node infra/scripts/check_milestone23.cjs
   node infra/scripts/check_governance_boundaries.cjs
   ```
3. **Disaster Recovery Validation:**
   ```powershell
   docker exec -w /home/frappe/frappe-bench/sites aintrix-phase2-backend-1 /home/frappe/frappe-bench/env/bin/python check_expanded_recovery.py
   ```
4. **End-to-End HTTP Performance Profiling:**
   ```powershell
   python infra/scripts/benchmark_end_to_end_http.py
   ```

---

## 5. Known Limitations & Auditor Disclosures

1. **Synthetic Lab Adapter for Signing:** eMudhra and DocuSign external APIs are simulated via `Aintrix Mock ESP` (Category F).
2. **Local Loopback Ports:** In this local evaluation environment, HTTP endpoints listen on loopback (`127.0.0.1:18088` and `127.0.0.1:18087`). Production deployment requires external TLS termination (Cloudflare / AWS ALB) with hardened WAF rules.
3. **Synthetic User Data:** User identities (`@example.invalid`) and transaction vouchers are synthetic fixtures to protect privacy.
