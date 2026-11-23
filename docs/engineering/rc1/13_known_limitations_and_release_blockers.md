# Report 13: Known Limitations & Production Release Blockers

**Document Reference:** `docs/engineering/rc1/13_known_limitations_and_release_blockers.md`  
**Classification:** Release Candidate 1 (RC-1) Formal Gate Assessment  
**Production Gate Status:** **STRICT NO-GO**  
**Verification Date:** 23 November 2026  

---

## 1. Summary of Release Status

AINTRIX OS has achieved **Release Candidate 1 (RC-1)** status for its **authorized synthetic development and laboratory scope**. 

All 2,043 technically implementable requirements are engineering-verified. However, **PRODUCTION DEPLOYMENT IS STRICTLY BLOCKED** by fundamental business, legal, and independent audit prerequisites.

---

## 2. Inventory of Production Release Blockers

### Blocker 1: Pending Owner Sign-off on Foundation ADRs (Category E — 60 Assertions)
- **ADR-0002:** Formal approval of Multi-Company Shared Site Architecture and Group Authority scope by authorized business owner.
- **ADR-0003:** Formal adoption of ERPNext General Ledger on MariaDB as the statutory financial system of record by Chief Financial Officer.
- **ADR-0004:** Formal adoption of Delegation of Authority (DoA) threshold bands, dual-signatory mandates, and AI model execution prohibitions by Board of Directors.
- **Release Condition:** Written signatures on all three ADRs.

### Blocker 2: External Commercial Provider Contracts & API Keys (Category F — 9 Assertions)
- **eMudhra / Electronic Signature Provider:** Execution of Master Services Agreement (MSA) and procurement of production API credentials.
- **Statutory e-Stamping Portal:** Empanelment with state government revenue / SHCIL portals for stamp duty payments.
- **Hardware Cryptographic Tokens:** Issuance of Class 3 Digital Signature Certificate (DSC) USB tokens to designated corporate officers.
- **Release Condition:** Commercial contract execution, live API key deployment to KMS, and successful staging sandbox runs.

### Blocker 3: Independent Third-Party Security & Financial Audit (Category G — 8 Assertions)
- **Independent Penetration Testing:** Formal engagement with an accredited cybersecurity firm to conduct comprehensive black-box and grey-box penetration testing on multi-tenant boundaries.
- **Statutory Financial Elimination Review:** Independent certification by external chartered accountants of inter-company elimination journal entries and consolidated balance sheets.
- **Formal Human User Acceptance Testing (UAT):** Execution of human UAT sessions with real venture CEOs and Group Executives.
- **Release Condition:** Clean penetration test report (zero High/Critical vulnerabilities) and signed UAT acceptance certificates.

---

## 3. Known Technical Limitations in RC-1

1. **Pluggable Mock Adapters:** E-signatures and banking payment releases are handled via synthetic mock adapters (`Aintrix Mock ESP`). Real funds cannot be transmitted in the current build.
2. **Synthetic Identities:** All user accounts, employee profiles, and vendor contacts use `@example.invalid` email addresses to guarantee zero data leakage during development.
3. **Local Loopback Network Binding:** Disposable and baseline frontends bind strictly to `127.0.0.1:18088` and `127.0.0.1:18087`. Public Internet TLS termination (HTTPS) is not configured in this local container topology.
4. **Cold Start Latency:** Cold requests take ~1.7s due to Python module importing. In production, pre-forked Gunicorn worker preloading must be enabled.
