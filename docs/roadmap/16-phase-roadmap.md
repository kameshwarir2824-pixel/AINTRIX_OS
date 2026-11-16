# 16-phase roadmap

Proposed dependencies and acceptance gates. The [traceability matrix](../requirements/traceability-matrix.md) crosswalks SRS and V2 module coverage. Obtain approval for architecture or financial policy changes. Each phase produces reviewed migrations, rollback or repair notes, evidence and an acceptance report when applicable.

## 0. Architecture, decisions and agent foundation

- **Prerequisites and dependencies** — —.
- **Scope and data ownership** — Decision register and engineering specs.
- **Backend tasks** — Define ADRs, interfaces and traceability.
- **Frontend tasks** — Specify the two UI registers.
- **Skills and MCP** — All six; Context7 and read-only MCP smoke checks.
- **Security** — Review authority boundaries and source precedence.
- **Automated and manual checks** — Validate docs and skill metadata; review the source crosswalk and record the scoped stack decision.
- **Acceptance demonstration** — Accepted documentation foundation and walkthrough from requirement to phase.

## 1. Infrastructure and DevOps

- **Prerequisites and dependencies** — 0.
- **Scope and data ownership** — Environment and release metadata.
- **Backend tasks** — Compose, private networking, CI, images, backup/restore and migration runbooks.
- **Frontend tasks** — Local app shell health and readiness routes.
- **Skills and MCP** — DevOps, ERPNext, QA; Context7, GitHub if connected.
- **Security** — Separate secrets and isolated backups.
- **Automated and manual checks** — Build and restore synthetic data; rehearse migration recovery.
- **Acceptance demonstration** — Reproduce clean install and restored site from runbooks.

## 2. Legal entity management

- **Prerequisites and dependencies** — 1.
- **Scope and data ownership** — Legal registry and ERPNext Company mapping.
- **Backend tasks** — Entity profile, company lifecycle and validated links.
- **Frontend tasks** — Registry, details and lifecycle forms.
- **Skills and MCP** — ERPNext, security, QA; Context7.
- **Security** — Scope legal documents and administrative writes.
- **Automated and manual checks** — Mapping uniqueness and cross-company denial; check registered facts.
- **Acceptance demonstration** — Create and review two synthetic companies.

## 3. Authentication, access and delegation of authority

- **Prerequisites and dependencies** — 2.
- **Scope and data ownership** — Principals, company grants and delegations.
- **Backend tasks** — Identity, grants, revocation, independent authority and audit.
- **Frontend tasks** — Access administration and grant review.
- **Skills and MCP** — Security, ERPNext, QA; Context7, Playwright.
- **Security** — MFA and technical/business identity separation.
- **Automated and manual checks** — Revoked grants across API/file/export/jobs; inspect delegation boundaries.
- **Acceptance demonstration** — Give and revoke a scoped grant while services enforce it.

## 4. Frontend design system and workspaces

- **Prerequisites and dependencies** — 3.
- **Scope and data ownership** — UI tokens and workspace preferences.
- **Backend tasks** — Authorized navigation and provenance contracts.
- **Frontend tasks** — Shared components, both registers, responsive workspaces.
- **Skills and MCP** — Frontend, QA; Playwright, Chrome DevTools; Figma with approved reference.
- **Security** — Never infer rights from UI flags.
- **Automated and manual checks** — Component and browser tests; keyboard, contrast and reflow review.
- **Acceptance demonstration** — Switch theme by route with unchanged workflows and visible focus.

## 5. Accounting and financial management

- **Prerequisites and dependencies** — 3, 4.
- **Scope and data ownership** — Company ERPNext accounting.
- **Backend tasks** — Accounts mapping, native posting, reversals, bank imports and period controls.
- **Frontend tasks** — Accounting workspaces and linked exceptions.
- **Skills and MCP** — Finance, ERPNext, security, QA; Context7, Playwright.
- **Security** — Finance role separation, per-company ledger and evidence.
- **Automated and manual checks** — Test posting, reversals, dedupe, periods and statement matching; finance validates totals.
- **Acceptance demonstration** — Trace a synthetic transaction to GL, evidence and correction.

## 6. Budgeting and forecasting

- **Prerequisites and dependencies** — 5.
- **Scope and data ownership** — Finance-owned budgets and forecast versions.
- **Backend tasks** — Budget scenarios, approved baselines and actuals linkage.
- **Frontend tasks** — Budget review and variance views.
- **Skills and MCP** — Finance, ERPNext, frontend, QA; Playwright.
- **Security** — Scope by company, restrict approvals and preserve versions.
- **Automated and manual checks** — Variance and version tests; finance checks sample forecasts.
- **Acceptance demonstration** — Compare versioned forecast against period actuals.

## 7. Legal agreements and document governance

- **Prerequisites and dependencies** — 3, 4.
- **Scope and data ownership** — Legal agreement revisions and private artifacts.
- **Backend tasks** — Party links, Aintrix CEO template approval/versioning, file grants, retention, holds and archival.
- **Frontend tasks** — Agreement register and evidence viewer.
- **Skills and MCP** — ERPNext, security, frontend, QA; Context7, Playwright.
- **Security** — Per-party private access and preservation holds.
- **Automated and manual checks** — Test file denial, revisions and holds; legal reviews a sample lifecycle.
- **Acceptance demonstration** — Review agreement history and evidence by party.

## 8. Digital signing

- **Prerequisites and dependencies** — 7.
- **Scope and data ownership** — Legal-owned signature and provider evidence.
- **Backend tasks** — Evaluate preferred eMudhra, approved provider sandbox, replay-safe callbacks and digest checks.
- **Frontend tasks** — Signer experience, verification and signature history.
- **Skills and MCP** — Security, ERPNext, frontend, QA; Context7, Playwright.
- **Security** — Named signatory rights, bound version and callback authenticity.
- **Automated and manual checks** — Replay and ordering tests; manually verify sample signed bytes.
- **Acceptance demonstration** — Verify sandbox completion for an exact document revision.

## 9. Inter-company funding and joint approvals

- **Prerequisites and dependencies** — 5, 6, 8.
- **Scope and data ownership** — Governance request and vote events; native company ledgers.
- **Backend tasks** — Versioned policy, transitions, scoped paired posting, reconciliation links.
- **Frontend tasks** — Requester, finance and designated authority queues.
- **Skills and MCP** — Finance, security, ERPNext, QA; Context7, Playwright.
- **Security** — Distinct humans, no self-approval and independent signing/posting rights.
- **Automated and manual checks** — Concurrent votes, replays, settlement failure and exceptions; trace synthetic approval.
- **Acceptance demonstration** — Demonstrate joint vote through reconciliation using synthetic evidence.

## 10. Group Command Centre

- **Prerequisites and dependencies** — 4, 6, 9.
- **Scope and data ownership** — Read models by company and reporting period.
- **Backend tasks** — Authorized aggregates, freshness and drill-down.
- **Frontend tasks** — Executive Private workspace with source links.
- **Skills and MCP** — Frontend, finance, security, QA; Playwright, Chrome DevTools.
- **Security** — Enforce source scope and suppress unauthorized aggregate data.
- **Automated and manual checks** — Verify totals, stale periods and role leak checks; compare approved report.
- **Acceptance demonstration** — Demonstrate the integrated funding MVP from request and independent approvals through agreement, verified settlement evidence, posting and reconciliation, then drill into authorized source records. Use synthetic fixtures for the demonstration.

## 11. Strategy, goals and KPI management

- **Prerequisites and dependencies** — 10.
- **Scope and data ownership** — Strategy owners and versioned KPI definitions.
- **Backend tasks** — Goal hierarchy, targets, measurement periods and rollups.
- **Frontend tasks** — Strategy map, targets and status review.
- **Skills and MCP** — ERPNext, frontend, QA; Playwright.
- **Security** — Restrict edits and validate source scope.
- **Automated and manual checks** — Hierarchy, periods and KPI calculation tests; review sample scorecard.
- **Acceptance demonstration** — Follow a goal through its KPI sources.

## 12. Tasks, blockers, risks and product portfolio

- **Prerequisites and dependencies** — 11.
- **Scope and data ownership** — Execution and portfolio owners.
- **Backend tasks** — Tasks, escalation, risk register and portfolio linkage.
- **Frontend tasks** — Boards, risk review and portfolio views.
- **Skills and MCP** — ERPNext, frontend, security, QA; Playwright.
- **Security** — Scope assignment and sensitive risk details.
- **Automated and manual checks** — Test workflow and deadline jobs; review blocker escalation.
- **Acceptance demonstration** — Trace a blocker from task to goal and escalation.

## 13. CRM, revenue, vendors and procurement

- **Prerequisites and dependencies** — 5, 12.
- **Scope and data ownership** — Company sales and buying records.
- **Backend tasks** — Native leads, orders, customer and vendor controls, procurement and ledger linkage.
- **Frontend tasks** — Pipeline, vendor review and buying workspace.
- **Skills and MCP** — ERPNext, finance, security, QA; Context7, Playwright.
- **Security** — Scope commercial and vendor data, separate buying approval.
- **Automated and manual checks** — Test order-to-revenue, purchasing and denial; reconcile source records.
- **Acceptance demonstration** — Demonstrate synthetic sale and purchase through native records.

## 14. HR, compliance, meetings, continuity and resource allocation

- **Prerequisites and dependencies** — 3, 7, 12.
- **Scope and data ownership** — People, compliance and continuity owners.
- **Backend tasks** — HRMS fit, obligation register, minutes, decision register, continuity tasks and allocations.
- **Frontend tasks** — Role-scoped people workspace and operational calendars.
- **Skills and MCP** — ERPNext, security, frontend, QA; Context7, Playwright.
- **Security** — Sensitive HR fields, private minutes and approved legal dates.
- **Automated and manual checks** — Field and export denial; manually review continuity drill.
- **Acceptance demonstration** — Show scoped staff allocation and audit evidence for a continuity exercise.

## 15. Analytics, optional AI, final QA and production hardening

- **Prerequisites and dependencies** — 1–14.
- **Scope and data ownership** — Analytics read models and evidence of release readiness.
- **Backend tasks** — Approved reporting, optional read-only AI, observability, recovery and capacity.
- **Frontend tasks** — Provenance, reporting and optional AI interfaces.
- **Skills and MCP** — All six; Playwright, Chrome DevTools, Sentry if configured.
- **Security** — AI filtered reads only, telemetry minimization and production segregation.
- **Automated and manual checks** — Regression, load, restore, access and AI scope tests; authorized release review.
- **Acceptance demonstration** — Present release evidence and verified recovery before sign-off.


## Approved development and final security gates

The project owner approved the [phase acceptance policy](../engineering/phase-acceptance-policy.md) on 16 November 2026. Phases 2–14 use development-only gates. Phase 15 requires the full independent security and release gate. Phase 1 is **ENGINEERING COMPLETE — FINAL SECURITY ACCEPTANCE DEFERRED**. The existing roadmap dependencies and ADR prerequisites apply.
