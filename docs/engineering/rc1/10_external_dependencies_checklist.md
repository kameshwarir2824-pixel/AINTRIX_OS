# Report 10: External Dependencies & Third-Party Integration Checklist

**Document Reference:** `docs/engineering/rc1/10_external_dependencies_checklist.md`  
**Governing Category:** Category F (9 Locked Assertions requiring External Commercial Contracts & Statutory Integrations)  
**Detailed Technical Specification:** [`docs/governance/external_dependencies_checklist.md`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/docs/governance/external_dependencies_checklist.md)  
**Verification Date:** 23 November 2026  

---

## 1. Scope & Category-F Summary

Category F contains **9 source requirements** from SRS v1.2 and V2 Architecture that depend on commercial agreements, paid APIs, statutory licensing, or hardware tokens:
1. `SRS-CLAUSE-0005-A05`: eMudhra preferred digital signing provider.
2. `SRS-CLAUSE-0556-A01`: Digital signing layer in production architecture.
3. `SRS-CLAUSE-0615-A01`: eMudhra QA and acceptance test suite.
4. `V2-P23-B12-A01`: Pluggable signing adapter & manual legally valid evidence path.
5. `V2-P24-B11-A01`: Signing manual evidence path for physical execution.
6. `V2-P24-B11-A02`: Accredited eSign provider adapter (Indian IT Act / Aadhaar).
7. `V2-P24-B11-A03`: Hardware Class 3 DSC token PKCS#11 integration.
8. `V2-P24-B11-A04`: Statutory e-Stamp duty & registration cost boundaries.
9. `V2-P33-B23-A01`: Cost boundary invariant (decorative animation ≠ legal signature).

---

## 2. Readiness Matrix & Production Activation Gates

| Item | Requirement | Lab / Development State | Production Activation Gate | Owner Action Required |
| :---: | :--- | :--- | :--- | :--- |
| **F-01** | eMudhra Signing Provider | Pluggable Mock ESP adapter active | Commercial Contract & API keys | Execute vendor agreement with eMudhra Ltd. |
| **F-02** | Production Signing Architecture | Abstract adapter with hash-only transmission | Dedicated mTLS VPC Gateway | Deploy KMS-backed certificate storage |
| **F-03** | eMudhra Sandbox QA | Automated Playwright callback verification | Sandbox test with test Aadhaar/DSC | Execute staging sandbox test run |
| **F-04** | Pluggable Signing & Manual Path | Offline document upload & SHA-256 seal | Standard Operating Procedure | Legal counsel approval of scan workflow |
| **F-05** | Manual Evidence Attestation | Dual-officer witness attestation RPC | Corporate Secretarial workflow | Distribute manual execution guidelines |
| **F-06** | Accredited eSign Adapter | Simulated OTP & cryptographic receipt | Empanelment with licensed CA | Procure eSign API pack |
| **F-07** | Hardware DSC Token | PAdES signature structure verified | PKCS#11 desktop helper utility | Issue Class 3 DSC tokens to signatories |
| **F-08** | Statutory e-Stamp Duty | Fee disclaimer invariant enforced | SHCIL / State Revenue portal link | Establish corporate stamp duty account |
| **F-09** | Cost Boundary Invariant | Explicit UI banner & disclaimer active | Mandatory UI template review | Approve customer portal terms of service |

---

## 3. Verdict on Category F

**RC-1 DEVELOPMENT STATUS:** **PASS (100% of mock adapters and architectural boundaries verified)**.  
**PRODUCTION READINESS:** **STRICT NO-GO (Blocked pending vendor contracts and live API credentials)**.
