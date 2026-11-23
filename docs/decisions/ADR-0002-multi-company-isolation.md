# ADR-0002 — Multi-Entity Company Architecture, Company Isolation & Group Authority

**Status:** PENDING AUTHORIZED OWNER SIGN-OFF (STRICT PRODUCTION RELEASE BLOCKER)  
**Date:** 23 November 2026  
**Decision Authority:** Authorized Business Owner & Legal Compliance Officer  
**Technical Authors:** AINTRIX Architecture & DevSecOps Engineering  
**Scope:** Architecture, Security, Data Isolation, Group Authority & Multi-Tenant Compliance  

---

## 1. Context and Decision Required

AINTRIX OS orchestrates governance, financial oversight, contracts, executive reporting, and operations across multiple distinct legal entities, joint ventures, and operating companies. 

Under **SRS v1.2** (pp. 2–3, 20) and **Master Architecture V2** (pp. 8, 11–12), the enterprise requires:
1. Strict data isolation between autonomous ventures: operating venture personnel must only access data belonging to their authorized entity.
2. Distinct Group Authority business roles (Group Executive, Investment Committee, Board) who maintain cross-venture visibility for consolidated reporting, strategy alignment, and funding oversight.
3. Complete separation between privileged technical system administrators (`Administrator`, DevOps, DBAs) and business executives. Technical administrators must have no un-audited operational authority, and business executives must have no access to underlying database credentials, OS shells, or encryption keys.

**The Decision Required from the Business Owner:**  
Does the enterprise formally approve the **Shared Frappe/ERPNext Multi-Company Site Architecture with Software-Enforced Cryptographic Boundary Filtering**, or does regulatory, contractual, or jurisdictional data-residency mandate **Physically Separate Database Instances per Venture**?

---

## 2. Current Development/Synthetic Implementation

In the verified development implementation (Commit `819516c`, site `aintrix-phase2-workflow.localhost`):
- A single multi-tenant Frappe site hosts multiple companies (`Workflow Test Venture`, `Beta Health Solutions`, `Gamma Logistics`).
- All server-side commands, SQL queries, export pipelines, file access controllers, and background workers enforce explicit company filtering:
  - `aintrix_os.access_governance` validates session user identity against `Aintrix Entity Profile` and active user permissions.
  - Queries explicitly filter by `company = %(company)s` and validate company lineage against statutory entity trees.
  - Private files (`/private/files/...`) verify user document permissions before streaming bytes; unpermitted cross-venture downloads return HTTP 403.
  - Export utilities (CSV, XLSX, PDF) strip unauthorized records and enforce CSV cell sanitization (`=`, `+`, `-`, `@`, `\t`, `\r`) against spreadsheet formula injection.
  - Group Authority is represented as explicit business permission sets, strictly audited in `Aintrix Summary Audit` and `Aintrix Access Proposal`.
  - Negative authorization is verified by automated test suites (`test_cross_module_regression_16_workflows.py`, `check_governance_boundaries.cjs`, `check_milestone23.cjs`).

---

## 3. Available Architectural Options & Trade-offs

| Criterion | Option A: Shared Multi-Company Site (Current Implementation) | Option B: Physically Separate Database Sites per Venture | Option C: Hybrid Database-Level Row Security (PostgreSQL RLS) |
| :--- | :--- | :--- | :--- |
| **Data Isolation Mechanism** | Software boundary checks in Python controllers, Frappe Permission Engine, and explicit SQL WHERE clauses. | Physical database separation (`_db_venture1`, `_db_venture2`); OS and network boundary isolation. | Database engine enforces Row-Level Security policies at the database driver level. |
| **Cross-Venture Reporting** | Native, real-time, sub-second aggregation across ventures for Group Command Centre and consolidation. | Requires complex cross-database ETL, distributed queues, or data warehouse pipelines with replication lag. | Moderately complex; requires custom connection pooling and session context injection per query. |
| **Inter-Company Transactions** | Seamless native paired entries (inter-company funding, shared services, allocation) with immediate balance reconciliation. | Requires distributed two-phase commits or asynchronous API webhooks with eventual consistency risks. | Supported within single database, but requires complex multi-schema grant management. |
| **Blast Radius & Vulnerability** | If application-level authorization fails or SQL injection occurs, cross-tenant exposure is technically possible. | Minimal cross-venture blast radius; compromise of one venture cannot leak another venture's database. | Engine-level defense-in-depth protects against basic application SQL filtering omissions. |
| **Infrastructure Overhead** | Low: 1 MariaDB container, 1 Redis cluster, 1 Gunicorn worker pool serving all ventures. | High: N databases, N Redis queues, N web workers, scaling linear with venture count. | Moderate: 1 PostgreSQL instance with multiple role schemas and connection pooler. |
| **Compliance & Data Residency** | Requires proof of logical separation (SOC 2 Type II logical tenancy audit). Does not satisfy strict sovereign residency. | Satisfies strict sovereign data residency (e.g. EU GDPR vs US vs India local database hosting). | Satisfies logical separation; may require partitioning by tablespace. |

---

## 4. Security and Isolation Consequences

1. **Logical vs Physical Segregation:** Option A relies on zero-defect software engineering in all API endpoints, custom reports, and file handlers. A developer omitting a `company` filter in a custom query could expose cross-venture records.
2. **Database Administrator Exposure:** Under Option A, anyone with root credentials to `aintrix-phase2-db-1` can read all ventures. Therefore, production requires rigorous KMS encryption at rest, MariaDB data masking, and strict privileged access management (PAM).
3. **Privilege Creep:** Group Executive roles must remain strictly read-only or proposal-only with respect to individual venture transactional operations. They must not execute payments or sign contracts on behalf of autonomous venture boards without explicit, recorded power of attorney.

---

## 5. Recommended Option and Rationale

**Recommendation:** **Option A (Shared Multi-Company Architecture with Defense-in-Depth Software Boundaries)** for the current release stage, with the following mandatory safeguards:
- **Rationale:** Option A perfectly mirrors the enterprise requirement for instantaneous Group Command Centre visibility, inter-company funding governance, and centralized executive oversight without the massive operational complexity and reconciliation failures inherent in distributed multi-database synchronization.
- **Mandatory Production Safeguards:**
  1. Enforce automated negative authorization test suites in every CI/CD deployment pipeline.
  2. Implement database table-level query auditing for all cross-venture reads.
  3. Formalize Group Authority rights so that group roles cannot bypass venture signatory thresholds.

---

## 6. Required Acceptance Evidence for Production Sign-off

Before the Business Owner signs this ADR for Production:
1. **Third-Party Penetration Test:** Clean penetration test report from an accredited independent security firm verifying zero tenant leakage across 100% of REST APIs, RPC endpoints, and file downloads.
2. **Automated Negative Test Matrix:** CI verification logs proving 403 Forbidden responses across all venture-restricted personas attempting cross-venture mutations or reads.
3. **Legal Counsel Attestation:** Written opinion from corporate legal counsel confirming that logical software separation satisfies the operating agreements and investor covenants of all active ventures.

---

## 7. Production Release Gate Verdict

**PRODUCTION READINESS: STRICT NO-GO.**  
Until this ADR is formally executed by the authorized business owner and verified by independent third-party penetration testing, AINTRIX OS remains restricted to authorized synthetic development environments.
