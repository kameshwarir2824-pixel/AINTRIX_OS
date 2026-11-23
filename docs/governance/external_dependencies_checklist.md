# AINTRIX OS — External Dependency & Integration Prerequisite Checklist (Category F)

**Document Reference:** `docs/governance/external_dependencies_checklist.md`  
**Classification:** Category F (External Dependencies & Third-Party Commercial/Statutory Integrations)  
**Total Assertions Governed:** 9 Assertions  
**Release Candidate Status:** RC-1 COMPLIANT VIA MOCK ADAPTERS; STRICT PRODUCTION ACTIVATION BLOCKER  
**Date:** 23 November 2026  

---

## 1. Executive Summary & Purpose

In AINTRIX OS, **Category F** consists of 9 distinct source requirements from **SRS v1.2** and **Master Architecture V2** that require commercial contracts, statutory accreditations, paid third-party APIs, or physical cryptographic hardware that cannot be finalized in an autonomous software development environment.

Under the approved Phase Acceptance Policy, all 9 requirements are implemented using **pluggable mock adapters** (`Aintrix Mock ESP`, simulated PKI timestamping, synthetic audit trails). This document defines the exact technical interfaces, authentication mechanisms, privacy constraints, contractual prerequisites, test protocols, and activation gates required before connecting live external services in production.

---

## 2. Category-F Inventory and Scope Matrix

| Item | Assertion ID | Source Ref | Requirement Scope | Current Lab Implementation | Production Dependency |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **F-01** | `SRS-CLAUSE-0005-A05` | SRS p. 5 | eMudhra Preferred Digital Signing Provider | `Aintrix Mock ESP` in `apps/aintrix_os/aintrix_os/signing_governance.py` | Commercial contract & API credentials with eMudhra Ltd. |
| **F-02** | `SRS-CLAUSE-0556-A01` | SRS p. 20 | Digital Signing Layer in Production Architecture | Pluggable signing adapter architecture | Certified Electronic Service Provider (ESP) Gateway |
| **F-03** | `SRS-CLAUSE-0615-A01` | SRS p. 22 | eMudhra Integration QA & Acceptance | Automated test suite (`test_signing_governance.py`) | Staging Sandbox API test with registered enterprise DSC |
| **F-04** | `V2-P23-B12-A01` | V2 p. 23 | Pluggable Signing Adapter & Manual Evidence Path | Document upload & hash verification for wet ink / manual signatures | Dual-mode dispatch (API vs Offline Executed Scan) |
| **F-05** | `V2-P24-B11-A01` | V2 p. 24 | Manual Legally Valid Signing Evidence Path | Physical signature witness record & SHA-256 seal | Corporate Legal Counsel attestation of manual execution |
| **F-06** | `V2-P24-B11-A02` | V2 p. 24 | Accredited eSign Provider Adapter (Aadhaar / IT Act) | Simulated OTP & cryptographic receipt generation | Controller of Certifying Authorities (CCA) licensed ESP |
| **F-07** | `V2-P24-B11-A03` | V2 p. 24 | Hardware DSC (Digital Signature Certificate) Token | PKCS#7 / PAdES mock signature structure | PKCS#11 Client Middleware & USB Cryptographic Token |
| **F-08** | `V2-P24-B11-A04` | V2 p. 24 | Statutory e-Stamp Duty & Registration Costs | Fee disclaimer & uncollected fee invariant | State Government e-Stamping API (SHCIL / GRAS) integration |
| **F-09** | `V2-P33-B23-A01` | V2 p. 33 | Cost Boundary Invariant (Animation ≠ Legal Execution) | Explicit UI warning banner and mandatory disclaimer | Board-approved Legal Disclaimer on all signing screens |

---

## 3. Deep-Dive Requirements per Assertion

### F-01 & F-03: eMudhra Preferred Digital Signing Provider (`SRS-CLAUSE-0005-A05`, `SRS-CLAUSE-0615-A01`)
- **Technical Interface:** RESTful JSON API / XML SOAP over TLS 1.3 with mTLS (Mutual TLS).
  - Endpoints: `POST /api/v2/esign/prepare`, `POST /api/v2/esign/send-otp`, `POST /api/v2/esign/authorize`.
- **Authentication & Secret Management:**
  - Client ID, API Secret Key, and Client Certificate stored in Hardware Security Module (HSM) or AWS Secrets Manager.
  - Never stored in Git, environment variables, or database tables.
- **Privacy & Data Residency:**
  - Zero document payload exposure: only the SHA-256 hash of the final revision PDF is transmitted to the eMudhra gateway. Raw contract text and sensitive financial tables remain strictly within the private enterprise VPC.
- **Contractual Prerequisites:**
  - Enterprise Master Services Agreement (MSA) with eMudhra Ltd.
  - Per-signature API consumption tier pricing agreed by Procurement and Finance.
- **Sandbox Testing:**
  - Verification on eMudhra Staging Sandbox (`https://sandbox.emudhra.net`).
  - Test execution with test Aadhaar numbers and test DSC certificates.
- **Activation Gate:**
  - Signed commercial agreement, valid enterprise credentials, and successful completion of end-to-end sandbox signing sequence.

---

### F-02 & F-04: Pluggable Signing Architecture & Manual Evidence Path (`SRS-CLAUSE-0556-A01`, `V2-P23-B12-A01`)
- **Technical Interface:**
  - Abstract base class `AintrixSigningAdapter` defining standard methods:
    - `dispatch_document(agreement, revision, signers) -> session_id`
    - `check_signing_status(session_id) -> status`
    - `retrieve_executed_package(session_id) -> (pdf_bytes, audit_trail)`
  - Current implementations: `MockSigningAdapter` (active in dev/test) and `ManualSigningAdapter` (offline executed scan).
- **Manual Evidence Path Specification:**
  - For contracts requiring wet-ink physical execution, foreign notary certification, or consular apostille:
    1. System exports clean draft PDF with unique watermarked revision hash.
    2. Physical document is signed by wet ink.
    3. High-resolution PDF scan of the countersigned physical agreement is uploaded into `Aintrix Agreement Revision`.
    4. Two authorized legal officers attest to physical signature authenticity and record witness identity.
    5. SHA-256 integrity hash of the scanned PDF is permanently locked in the database.
- **Activation Gate:**
  - Approval by Chief Legal Officer of manual evidence upload and dual-attestation protocol.

---

### F-05: Manual Evidence Path Attestation (`V2-P24-B11-A01`)
- **Technical Interface:**
  - Internal API: `POST /api/method/aintrix_os.signing_governance.record_manual_signing_evidence`
  - Required payload: `revision_name`, `witness_name`, `witness_identification_type`, `physical_storage_location`, `scan_file_url`.
- **Audit Logging:**
  - Records upload user, timestamp, client IP, file hash, and dual-officer approval in `Aintrix Summary Audit`.
- **Activation Gate:**
  - Written Standard Operating Procedure (SOP) distributed to Corporate Secretarial and Legal teams.

---

### F-06: Accredited eSign Provider Adapter (`V2-P24-B11-A02`)
- **Regulatory Framework:** Information Technology Act, 2000 (Section 3A) and Electronic Signature or Electronic Authentication Technique and Procedure Rules.
- **Technical Interface:**
  - Integration with licensed Certifying Authority (CA) supporting Aadhaar eSign (eKYC OTP or Biometric) or PAN-based eSign.
- **Security & Cryptography:**
  - XML DSig standard with SHA-256 and RSA 2048-bit key.
  - Timestamp authority (TSA) compliant with RFC 3161.
- **Activation Gate:**
  - Empanelment with licensed CA and legal review of cross-border counterparty enforceability.

---

### F-07: Hardware DSC (Digital Signature Certificate) USB Token (`V2-P24-B11-A03`)
- **Technical Interface:**
  - PKCS#11 browser extension or desktop signer utility (e.g. ePass2003, Watchdata, ProxKey).
  - PAdES (PDF Advanced Electronic Signatures) standard embedding X.509 Class 3 certificate into PDF.
- **Desktop Client Integration:**
  - Local desktop daemon listening on `127.0.0.1:28080` to communicate with USB cryptographic crypto-token.
  - Zero extraction of private keys from hardware token.
- **Activation Gate:**
  - Procurement of Class 3 Organization DSC tokens for designated corporate signatories.

---

### F-08: Statutory e-Stamp Duty & Registration Costs (`V2-P24-B11-A04`)
- **Technical Interface:**
  - Integration with Stock Holding Corporation of India Limited (SHCIL) e-Stamping API or State Government Revenue portals.
- **Financial Boundary & Invariant:**
  - AINTRIX OS does not collect or remit state stamp taxes without explicit escrow integration.
  - Invoices and agreements must explicitly display: *"Stamp duty, registration charges, and statutory fees are external legal obligations and must be discharged separately."*
- **Activation Gate:**
  - Corporate finance registration with e-Stamping portals in each operational state.

---

### F-09: Cost Boundary Invariant (`V2-P33-B23-A01`)
- **UX & Governance Rule:**
  - Screen animations, celebratory modals, or decorative "Signed!" banners must NEVER be presented as proof of legal execution.
  - The UI must strictly render:
    - Current Legal State: `Draft`, `Pending External Signatures`, or `Fully Executed`.
    - Cryptographic verification badge linking to SHA-256 certificate and audit trail.
    - Explicit disclaimer: *"This digital view reflects administrative tracking. Legal enforceability is established strictly by the underlying digital certificates and physical covenants."*
- **Verification:**
  - Automated Playwright accessibility and UI tests verify banner presence (`test_wf05_counterparty_portal_mock_receipt`, `check_counterparty_portal.cjs`).
- **Activation Gate:**
  - Mandatory audit of all Desk and Portal templates before production build.

---

## 4. Production Activation Governance Flow

```
[ RC-1 Development: Pluggable Mock Adapters (VERIFIED) ]
                          │
                          ▼
[ Step 1: Procurement & Master Services Agreement (MSA) ]
  - eMudhra / DocuSign / State e-Stamping Contracts
                          │
                          ▼
[ Step 2: Certified Staging Sandbox Integration & Tests ]
  - API Credentials in KMS, mTLS Certificates
  - End-to-End Automated Test Runs in Staging
                          │
                          ▼
[ Step 3: Legal & Regulatory Compliance Sign-off ]
  - Corporate Legal Counsel written approval
  - Indian IT Act / E-SIGN Act compliance verification
                          │
                          ▼
[ Step 4: Independent DevSecOps Penetration Review ]
  - Zero token leakage, HSM key protection verified
                          │
                          ▼
[ Step 5: Authorized Board & CFO Production Sign-off ]
  - Production Gate Unlocked
```

---

## 5. Formal Verdict on Category F

**RC-1 DEVELOPMENT STATUS:** **PASS** (100% of required interfaces, invariants, error handlers, and mock flows verified).  
**PRODUCTION READINESS:** **STRICT NO-GO** (Pending commercial contracts, CA licensing, and live API credentials).
