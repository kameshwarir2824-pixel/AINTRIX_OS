# Phase acceptance policy

**Approved and effective 16 November 2026 for isolated synthetic-data development.**

## Phase 1 evidence

**ENGINEERING COMPLETE — FINAL SECURITY ACCEPTANCE DEFERRED.** Engineering passed for isolated synthetic-data evaluation. Scoped Chromium containment and the PDFKit engineering mitigation passed. Production promotion remains NO-GO and formal Phase 1 security acceptance remains OPEN. Independent security review is **DEFERRED, NOT APPROVED** and is mandatory in Phase 15. Preserve the evidence, unresolved findings and scoped nonapplicability decisions in their existing records. [Phase 1 acceptance](phase-1-acceptance.md)

## Development gates for Phases 2–14

Each phase requires:

1. Implementation of its approved requirements.
2. Functional and integration tests.
3. Required authentication and authorization tests, including denial paths.
4. Company and data-isolation tests where applicable.
5. Financial and legal control tests where applicable.
6. Database migration, persistence and regression checks.
7. Documentation and acceptance evidence tied to the tested change.
8. An updated security-risk register that records new and unresolved findings.

Final independent security certification is scheduled for Phase 15. Phase-specific security controls and tests remain required. Existing SRS, ADR, business approvals and phase prerequisites still govern implementation. Keep Critical and serious applicable High findings visible until remediation or authorized disposition.

Development must stay isolated and use synthetic data. Keep vulnerable Chromium rendering, unrestricted PDFKit options and built-in Frappe MCP disabled. Preserve essential controls and unsuppressed scan evidence. Production deployment, real business data and external production integrations are outside this authorization.

## Phase 15 final gate

Require a full application security audit, independent vulnerability dispositions, authorized penetration testing, and container and dependency security review. Audit authentication, authorization and company isolation. Test financial workflow security. Verify backup, restoration and disaster recovery, and review production infrastructure hardening. Require authorized, individually scoped risk decisions where applicable and separate final security and release approvals before production promotion.

## Project-owner decision

**Decision: APPROVED.** Adopt the development-only gates above and defer final independent review to Phase 15. Phase 2 may begin in a separate implementation task once the applicable prerequisites are satisfied. Resolve pending ADR and business-policy decisions before implementing the features they govern. The approval grants no risk exception, production release or independent security sign-off.

- Approving identity and authority: the user who issued the approval in this conversation, identifying themselves as the AINTRIX OS project owner. The approval supplies no personal name.
- Decision and effective date: 16 November 2026, Asia/Kolkata.
- Approval evidence: the user message titled AINTRIX OS — PROJECT OWNER APPROVAL, explicitly stating Decision: APPROVED and specifying nine conditions. No separate signature was supplied.
