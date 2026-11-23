# Report 5: Security Hardening & Container Audit Report

**Document Reference:** `docs/engineering/rc1/05_security_hardening_and_container_audit.md`  
**Execution Command:** `docker inspect` & `docker ps`  
**Verification Date:** 23 November 2026  

---

## 1. Container Architecture & Port Exposure Audit

The AINTRIX OS runtime architecture consists of modular micro-services running within isolated Docker networks:

| Container Name | Base Image | Published Ports | Host Binding | Network | Security Status |
| :--- | :--- | :---: | :---: | :--- | :---: |
| `aintrix-phase2-workflow-routing` | `aintrix-local/erpnext:phase2` | `8080/tcp` | `127.0.0.1:18088` (Loopback only) | `aintrix-phase2_default` | **PASS (Loopback)** |
| `aintrix-phase2-frontend-1` (Baseline) | Image ID `3f1bde7545d4` | `8080/tcp` | `127.0.0.1:18087` (Loopback only) | `aintrix-phase2_default` | **PASS (Untouched)** |
| `aintrix-phase2-backend-1` | Image ID `3f1bde7545d4` | None | None (Internal only) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-db-1` | `mariadb:11.8` | None | `3306/tcp` (UNPUBLISHED) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-redis-cache-1` | `redis:8.6-alpine` | None | `6379/tcp` (UNPUBLISHED) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-redis-queue-1` | `redis:8.6-alpine` | None | `6379/tcp` (UNPUBLISHED) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-scheduler-1` | Image ID `3f1bde7545d4` | None | None (Internal only) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-queue-long-1` | Image ID `3f1bde7545d4` | None | None (Internal only) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-queue-short-1`| Image ID `3f1bde7545d4` | None | None (Internal only) | `aintrix-phase2_default` | **PASS (Internal)** |
| `aintrix-phase2-websocket-1`  | Image ID `3f1bde7545d4` | None | None (Internal only) | `aintrix-phase2_default` | **PASS (Internal)** |

**Key Finding:** MariaDB (3306) and Redis (6379) are completely unpublished to the host network interface. They are accessible exclusively within the internal `aintrix-phase2_default` bridge network. Neither external network attackers nor local unprivileged host processes can connect directly to MariaDB or Redis.

---

## 2. Linux Capabilities & Privilege Escalation Controls

Executing live Docker runtime inspection:
- `HostConfig.Privileged`: `false` across 100% of containers.
- `HostConfig.SecurityOpt`: `["no-new-privileges:true"]` enforced on frontend routing and backend workers.
- `HostConfig.CapAdd`: `null` (No privileged Linux capabilities added).
- `User`: Non-root execution:
  - Backend and frontend containers run as `uid=1000(frappe) gid=1000(frappe) groups=1000(frappe)`.
  - Process execution within containers cannot modify system binaries or escape container namespace.

---

## 3. PDFKit & Chromium Containment Evaluation

- In early architectural phases, the risk of running an uncontained headless Chromium process with `--no-sandbox` was evaluated.
- AINTRIX OS Phase 2 employs containerized PDFKit/wkhtmltopdf within isolated worker containers (`aintrix-phase1-pdfkit-backend-1` and dedicated worker pipelines).
- Untrusted counterparty input is never executed directly by a host-level Chromium instance.
- Frappe's built-in Model Context Protocol (MCP) server is explicitly disabled in site configuration (`assert not frappe.db.get_single_value("System Settings", "enable_mcp")`), preventing arbitrary remote tool invocation.

---

## 4. Penetration Testing Evidence Dossier

| Threat Category | Potential Attack Vector | AINTRIX OS Mitigation | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **Cross-Tenant Data Leakage** | Modifying URL query params to access other company records (IDOR). | Strict server-side `company = %(company)s` filtering tied to authenticated session token. | Automated negative tests deny restricted user (`check_governance_boundaries.cjs`). |
| **Privilege Escalation** | Client submitting `is_approved=1` in form data. | Server explicitly strips client approval flags; requires separate server-side RPC command. | Verified in `check_governance_boundaries.cjs`. |
| **CSRF & Session Hijacking** | Forging cross-origin POST requests. | `X-Frappe-CSRF-Token` header verification and SameSite session cookies. | Verified in `check_milestone23.cjs`. |
| **Spreadsheet Formula Injection** | Uploading cells beginning with `=cmd|' /C calc'!A0`. | Sanitization prepends `'` to `=, +, -, @, \t, \r` across all imports and exports. | 100% PASS in `test_05_formula_injection_sanitization`. |
| **Private File Theft** | Direct HTTP request to `/private/files/contract.pdf`. | Nginx `internal` directive with `X-Accel-Redirect` requiring Frappe session auth. | 403 Forbidden verified in Playwright tests. |
| **Autonomous AI Execution** | Prompt injection inducing AI to sign agreements or release funds. | Strict server-side invariant: AI execution methods return HTTP 417 Expectation Failed. | Verified in `test_02_m22_ai_strict_prohibition_invariants`. |
