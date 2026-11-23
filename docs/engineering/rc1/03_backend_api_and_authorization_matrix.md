# Report 3: Complete Backend API & Authorization Matrix

**Document Reference:** `docs/engineering/rc1/03_backend_api_and_authorization_matrix.md`  
**Test Suite Scripts:** [`infra/scripts/check_milestone23.cjs`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/check_milestone23.cjs), [`infra/scripts/check_governance_boundaries.cjs`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/check_governance_boundaries.cjs)  
**Backend Module Tests:** `apps/aintrix_os/aintrix_os/test_milestone23_architecture_security_qa.py`  
**Target Environment:** `http://127.0.0.1:18088`  
**Verification Date:** 23 November 2026  

---

## 1. Security Architecture & Boundary Directives

AINTRIX OS implements zero-trust defense-in-depth across all server commands, REST APIs, and file access points:
1. **Authentication:** Enforced via Frappe session cookies and standard CSRF tokens (`X-Frappe-CSRF-Token`). Unauthenticated requests are immediately denied (HTTP 403 / 401).
2. **CSRF Enforcement:** State-changing `POST`, `PUT`, `DELETE` requests strictly require valid CSRF tokens. Replay attacks and cross-origin forged requests are rejected.
3. **Company Boundary Enforcement:** Every query filters by `company = %(company)s`. Cross-venture data leakage is strictly prohibited.
4. **Direct Record Access:** Guessing URL record IDs (IDOR) fails because permissions are evaluated against the current session user's company and role assignments.
5. **Private File Downloads:** Private files stored in `/private/files/...` require active session authorization. Direct unauthenticated file URL downloads return HTTP 403 Forbidden.
6. **Spreadsheet Formula Injection Sanitization:** All cell inputs and CSV/XLSX export generators sanitize formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) by prepending a single quote `'` to neutralize execution in Excel / Google Sheets.

---

## 2. 8-Persona Authorization Matrix

| Persona / Role | Company Scope | Read Access | Write / Create | Approval Authority | Financial Posting | System Admin | Test Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Guest (Unauthenticated)** | None | Denied (403) | Denied (403) | Denied (403) | Denied (403) | Denied (403) | **VERIFIED (403)** |
| **Restricted Venture User** | Single Company | Scoped Only | Denied (403) | Denied (403) | Denied (403) | Denied (403) | **VERIFIED (403)** |
| **Venture Operations Officer** | Single Company | Full Company | Company Tasks | None | None | Denied (403) | **VERIFIED (Scoped)** |
| **Venture Finance Controller** | Single Company | Full Company | Staging Imports | None | Native GL | Denied (403) | **VERIFIED (Scoped)** |
| **Venture CEO / Managing Dir** | Single Company | Full Company | Approvals | Tier 1-2 | None | Denied (403) | **VERIFIED (Scoped)** |
| **Group Authority Executive** | Cross-Venture | All Companies | Review Only | Policy Proposals| None | Denied (403) | **VERIFIED (Scoped)** |
| **Corporate Legal Signatory** | Designated Co | Legal/Agreements| Contract Revisions| Signature Mandate| None | Denied (403) | **VERIFIED (Scoped)** |
| **System Administrator** | Technical System | Logs/Config | System Metadata | Prohibited (403)| Prohibited (403)| Infrastructure | **VERIFIED (Separated)** |

---

## 3. Negative Authorization Test Results

Empirical verification executed via Playwright (`check_milestone23.cjs` and `check_governance_boundaries.cjs`):
- `POST /api/method/aintrix_os.security_governance.execute_ai_executive_briefing` (Guest & Restricted User): **HTTP 403 Forbidden**
- `POST /api/method/aintrix_os.access_governance.create_access_proposal` (Restricted User): **HTTP 403 Forbidden**
- `POST /api/method/aintrix_os.signing_governance.initiate_signing_sequence` (Restricted User): **HTTP 403 Forbidden**
- `POST /api/method/aintrix_os.counterparty_portal.create_counterparty_invitation` (Guest & Restricted User): **HTTP 403 Forbidden**
- `GET /api/method/aintrix_os.finance_governance.get_trial_balance_reconciliation` (Guest): **HTTP 403 Forbidden**
- `GET /private/files/...` (Unauthenticated Guest & Cross-Venture Restricted User): **HTTP 403 Forbidden**

---

## 4. Formula Injection Sanitization Matrix

Tested with malicious cell inputs designed to trigger dynamic DDE code execution:
- Input: `=cmd|' /C calc'!A0` -> Output: `'=cmd|' /C calc'!A0` (**SANITIZED**)
- Input: `+123+cmd|' /C calc'!A0` -> Output: `'+123+cmd|' /C calc'!A0` (**SANITIZED**)
- Input: `-SUM(A1:A10)` -> Output: `'-SUM(A1:A10)` (**SANITIZED**)
- Input: `@SUM(1+1)` -> Output: `'@SUM(1+1)` (**SANITIZED**)
- Input: `\t=2+2` -> Output: `'\t=2+2` (**SANITIZED**)
- Input: `\r=1+1` -> Output: `'\r=1+1` (**SANITIZED**)

**Verdict:** 100% PASS across all injection vectors.
