# ADR-0004 — Approval Authority, Thresholds, Dual Approvals & Signatory Governance

**Status:** PENDING AUTHORIZED OWNER & BOARD SIGN-OFF (STRICT PRODUCTION RELEASE BLOCKER)  
**Date:** 23 November 2026  
**Decision Authority:** Board of Directors & Authorized Business Owner  
**Technical Authors:** AINTRIX Legal & Enterprise Governance Engineering  
**Scope:** Delegation of Authority (DoA), Financial Approval Thresholds, Dual Signatory Mandates & AI Execution Prohibitions  

---

## 1. Context and Decision Required

Under **SRS v1.2** (pp. 8–9, 16–17) and **Master Architecture V2** (pp. 12–15, 33), AINTRIX OS enforces enterprise governance across high-stakes corporate decisions:
- Procurement purchase orders and capital expenditures (CapEx).
- Inter-company funding requests and credit disbursements.
- Commercial contracts, partner agreements, and legal settlements.
- System access proposals, role elevation, and identity provisioning.

Under enterprise governance principles:
1. No single individual must possess unilateral approval authority over expenditures exceeding defined corporate thresholds.
2. Self-approval by a requester is strictly prohibited under all circumstances.
3. Approval of an expenditure is legally distinct from contract execution or bank disbursement.
4. AI models, automated agents, and background heuristics are strictly prohibited from approving transactions, releasing funds, signing contracts, or provisioning administrative access.

**The Decision Required from the Board and Business Owner:**  
Does the enterprise formally approve:
1. The **Delegation of Authority (DoA) Threshold Bands** and mandatory dual-approver requirements across all entity categories?
2. The **Cryptographic Signing Governance Flow** requiring distinct human approvers, policy version binding, and immutable agreement revision lineage?
3. The **Absolute Invariant Prohibition on AI Model Execution** in financial transactions and legal commitments?

---

## 2. Current Development/Synthetic Implementation

In the verified development implementation (Commit `819516c`):
- All approval logic is enforced in Python server-side transactions (`aintrix_os.access_governance`, `aintrix_os.signing_governance`, `aintrix_os.finance_governance`):
  - Client-side approval flags (`is_approved=1` in form submissions) are explicitly stripped and rejected; approvals require server-side RPC methods that validate caller identity and authority.
  - Requesters attempting to approve their own requests are rejected with HTTP 403 Forbidden.
  - Transactions exceeding configured monetary thresholds mandate two distinct, eligible human approvers.
  - Every approval record stores the exact policy version, timestamp, actor ID, and cryptographic hash of the document snapshot.
  - AI Execution Prohibitions: In `aintrix_os.security_governance.execute_ai_executive_briefing`, all 6 operational execution invariants (automated payment release, automated contract signature, automated access grant, autonomous budget reallocation, direct system parameter mutation, unreviewed filing submission) are rejected with HTTP 417 Expectation Failed.
  - The External Counterparty Signing Portal (`aintrix_os.counterparty_portal`) operates strictly with mock adapters (`Aintrix Mock ESP`); real commercial e-signature dispatch (DocuSign, Adobe Sign) is stubbed until production licensing and legal approval.

---

## 3. Available Architectural Options & Trade-offs

| Criterion | Option A: Hardcoded Server-Side State Machine (Current Implementation) | Option B: Low-Code Workflow Engine (Frappe Native Workflow) | Option C: External Enterprise Workflow (Camunda / Temporal) |
| :--- | :--- | :--- | :--- |
| **Tamper Resistance** | Maximum: Enforced in Python controllers within MariaDB ACID database transactions. | Low to Moderate: Workflow states and transitions can be modified via Frappe Desk UI by desk administrators. | High: Orchestrated externally via distributed workflow engine with event sourcing. |
| **Concurrency & Race Conditions** | Handled natively via MariaDB row-level locks (`SELECT ... FOR UPDATE`) preventing double-spend or double-approval. | Susceptible to race conditions during rapid concurrent approval clicks without custom mutexes. | Robust compensation transactions and distributed state locks, but complex network failure modes. |
| **Separation of Legal States** | Complete separation of `Requested` -> `Approved` -> `Signed` -> `Disbursed` -> `Reconciled` as distinct business entities. | Difficult to model complex multi-party dual-approvals and external counterparty receipt verification in basic UI state graphs. | Fully supported, but requires separate process definitions for each micro-step. |
| **Operational Agility** | Threshold changes require formal versioned policy configuration updates (`Aintrix Delegation Matrix`). | Fast UI edits, but carries high risk of unauthorized executive threshold inflation. | Moderate agility; requires deploying workflow definition files (BPMN / code). |

---

## 4. Governance and Liability Consequences

1. **Self-Dealing & Fraud Prevention:** Enforcing rigid programmatic checks against self-approval and requiring two distinct human approvers prevents executive overreach and fraudulent disbursement.
2. **Legal Enforceability of Digital Signatures:** Contract validity requires an unbroken audit trail: initial draft revision hash -> legal review approval -> internal executive signature -> external counterparty signature -> final executed document hash. Any break in this chain invalidates legal enforceability.
3. **AI Liability Containment:** Strictly limiting AI models to read-only advisory summaries protects the enterprise from unintended legal obligations or financial commitments triggered by model hallucinations or prompt injection attacks.

---

## 5. Recommended Option and Rationale

**Recommendation:** **Option A (Hardcoded Server-Side Orchestration with Versioned Policy Configuration)**.
- **Rationale:** High-stakes financial and legal workflows must not rely on fragile UI-configurable workflows where a misconfigured permission can inadvertently grant unilateral multi-million dollar approval authority. Enforcing invariants at the Python controller and database transaction layer provides mathematically verifiable compliance.

---

## 6. Required Acceptance Evidence for Production Sign-off

Before the Board and Business Owner sign this ADR for Production:
1. **Delegation of Authority Matrix Approval:** Board resolution formally adopting specific monetary threshold bands (e.g., Tier 1: <$10k single approver, Tier 2: $10k-$100k dual approver, Tier 3: >$100k Board/CEO sign-off).
2. **Commercial E-Signature Integration:** Implementation of certified e-signature provider adapters (e.g. DocuSign, Adobe Sign, or Indian IT Act compliant Aadhaar e-Sign / DSC Token) with verified cryptographic timestamping and certificate revocation checking.
3. **Dual-Key Banking Authorizations:** Technical integration with corporate banking APIs enforcing host-to-host dual token authorization (Maker-Checker protocol) for all outbound SWIFT/ACH/NEFT payments.
4. **Legal Review of Portal Disclaimers:** Legal counsel approval of external counterparty terms of service, consent language, and electronic signature disclosures.

---

## 7. Production Release Gate Verdict

**PRODUCTION READINESS: STRICT NO-GO.**  
Until this ADR is formally executed by the Board of Directors and authorized business owner, all approval and signing workflows in AINTRIX OS remain strictly simulated. Real contract signing, live banking authorization, and unilateral authority elevation are strictly prohibited.
