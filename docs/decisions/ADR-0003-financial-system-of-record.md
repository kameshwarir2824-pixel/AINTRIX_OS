# ADR-0003 — Financial System of Record, Accounting Policies & Statutory Consolidation

**Status:** PENDING AUTHORIZED OWNER & CFO SIGN-OFF (STRICT PRODUCTION RELEASE BLOCKER)  
**Date:** 23 November 2026  
**Decision Authority:** Chief Financial Officer & Authorized Business Owner  
**Technical Authors:** AINTRIX Finance & Core Systems Engineering  
**Scope:** General Ledger, Chart of Accounts, Bank Reconciliation, Inter-Company Funding & Statutory Reporting  

---

## 1. Context and Decision Required

Under **SRS v1.2** (pp. 7–8, 20) and **Master Architecture V2** (pp. 11–12, 15, 23), AINTRIX OS must manage accounting, budgets, funding workflows, and statutory reporting across multiple operating ventures.

A core conflict exists between early documentation and the modern implementation:
- **SRS v1.2 (Section 4)** references a custom Node/PostgreSQL schema with controlled Excel import/export as the primary ledger repository.
- **Master Architecture V2 (Sections 3, 5)** mandates adopting native **ERPNext General Ledger (GL)** on MariaDB as the single immutable financial system of record, treating external spreadsheets as unposted staging records subject to mandatory validation and review.

**The Decision Required from the CFO and Business Owner:**  
Does the enterprise formally approve:
1. Designating **ERPNext General Ledger on MariaDB** as the sole authoritative System of Record for all statutory financial postings?
2. Mandating that all spreadsheet imports (`Aintrix Financial Import`) are strictly staging records requiring explicit accounting review before posting?
3. The standardization of chart of accounts, currency translation, inter-company paired GL entries, and locked period reconciliations?

---

## 2. Current Development/Synthetic Implementation

In the verified development implementation (Commit `819516c`):
- Native ERPNext accounting ledgers (`GL Entry`, `Journal Entry`, `Payment Entry`, `Sales Invoice`, `Purchase Invoice`) serve as the single financial source of truth.
- Custom governance layers (`aintrix_os.finance_governance`, `aintrix_os.budget_governance`) wrap native ledgers:
  - `Aintrix Financial Import`: Stores raw source files in encrypted private storage, validates balances, computes SHA-256 integrity hashes, and creates audit records before posting.
  - Cash projections and runway models dynamically query native GL balances and committed purchase orders rather than cached spreadsheet formulas.
  - Inter-company funding requests (`Aintrix Funding Request`) enforce distinct review, legal authority checks, and explicit disbursement verification before creating paired journal entries.
  - Trial balance reconciliation (`aintrix_os.finance_governance.get_trial_balance_reconciliation`) performs real-time balance sheet vs P&L cross-checks, proving mathematical zero-sum ledger integrity.
  - All financial mutation endpoints are guarded against automated AI execution (AI advisors are restricted to read-only explanations with source GL citations).

---

## 3. Available Architectural Options & Trade-offs

| Criterion | Option A: Native ERPNext GL (Current Implementation) | Option B: Custom Dedicated PostgreSQL Ledger Service | Option C: External ERP Integration (SAP / NetSuite API) |
| :--- | :--- | :--- | :--- |
| **System of Record** | ERPNext MariaDB tables (`tabGL Entry`, `tabJournal Entry`). | Custom PostgreSQL ledger tables with custom double-entry bookkeeping engine. | External commercial ERP cloud; AINTRIX OS acts as a governance and approval front-end. |
| **Compliance & Auditability** | Native ERPNext audit trail, immutable posted entries, strict period-closing locks, and reversible journal vouchers. | Must implement double-entry math, multi-currency conversion, rounding rules, and audit immutability from scratch. | Enterprise-grade certified compliance (IFRS / US GAAP), external SOC 1 / SOC 2 certification. |
| **Inter-Company Automation** | Native paired journal entries across companies within the shared ERPNext database. | Requires complex custom inter-company balancing engine and currency conversion rules. | Requires complex dual-sided REST API calls to external ERP with distributed transaction rollback. |
| **Development & Maintenance Cost** | Zero incremental ledger development; leverages millions of lines of battle-tested ERP accounting code. | Very high: multi-year maintenance burden to maintain tax compliance, depreciation, and GAAP rules. | High recurring subscription licensing fees and ongoing vendor API version maintenance. |
| **Latency & Real-Time Analytics** | Sub-second real-time SQL aggregation for Group Command Centre and cash projections. | Fast local SQL queries, but requires custom consolidation views. | High latency (API network round-trips, rate limiting, batch sync delays of hours). |

---

## 4. Financial and Compliance Consequences

1. **Reconciliation Ambiguity Elimination:** Option A eliminates the dangerous risk of split ledgers where spreadsheet data diverges from accounting reality. A transaction either exists in the General Ledger with an immutable voucher number or it is unposted.
2. **Reversibility vs Deletion:** Under Option A, posted financial entries are strictly immutable. Corrections require formal reversing journal entries with documented business justification, satisfying statutory audit requirements.
3. **Data Loss & Disaster Recovery:** Financial integrity is tied directly to MariaDB database backups and sealed retained snapshots (`create_retained_lab_backup.py`), requiring strict database replication and point-in-time recovery (PITR) in production.

---

## 5. Recommended Option and Rationale

**Recommendation:** **Option A (Adopt ERPNext Native General Ledger as Sole Financial System of Record)**.
- **Rationale:** Building and auditing a custom accounting engine (Option B) represents immense technical risk and financial liability. Integrating an external ERP (Option C) introduces recurring SaaS fees and severe latency into executive decision-making. ERPNext provides an open-source, battle-tested, double-entry accounting core that is fully integrated into the AINTRIX governance model.

---

## 6. Required Acceptance Evidence for Production Sign-off

Before the CFO and Business Owner sign this ADR for Production:
1. **Chart of Accounts Approval:** Formal sign-off on the standard corporate chart of accounts structure and statutory tax schedules across all jurisdictions.
2. **Opening Balance Reconciliation:** External statutory auditor verification and sign-off on historical trial balance imports and opening journal entries.
3. **Bank Settlement Integration:** Replacement of synthetic mock payment verification with certified bank direct feeds (SWIFT, Plaid, Host-to-Host SFTP) under approved dual-authorization controls.
4. **Independent Financial Audit:** Formal review by external chartered accountants verifying period lock enforcement, depreciation calculations, and consolidated financial reporting.

---

## 7. Production Release Gate Verdict

**PRODUCTION READINESS: STRICT NO-GO.**  
Until this ADR is formally executed by the Chief Financial Officer and verified by independent external financial auditors, AINTRIX OS financial operations remain strictly restricted to synthetic testing data. Real fund transfers, live payroll, and statutory tax filings are strictly prohibited.
