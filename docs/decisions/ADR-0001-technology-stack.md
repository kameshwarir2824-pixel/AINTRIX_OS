# ADR-0001 — Technology stack

**Status: APPROVED FOR PHASE 1 LOCAL INFRASTRUCTURE EVALUATION.** The SRS remains authoritative for business requirements. SRS pp. 7, 20 specifies PostgreSQL for controlled records and recommends React/Next.js and Node/TypeScript. V2 pp. 3, 8–9, 23 proposes an ERP-first replacement.

| Dimension | SRS stack per brief | V2 local candidate |
| --- | --- | --- |
| Runtime and UI | Node.js, React/Next.js | Frappe/Python, Vue 3/Frappe UI, compatible Tailwind |
| Storage | PostgreSQL | MariaDB and supported Redis-compatible cache/queue |
| Domain capabilities | Implement or integrate finance, buying and CRM | Reuse ERPNext native ledgers, controls and transactions with custom governance |
| Trade-offs | UI and schema flexibility, higher integration and accounting ownership | Faster access to native accounting, coupled app release cadence and native permission review |
| Operations | Operate selected Node services and PostgreSQL | Operate Frappe web, workers, scheduler and realtime services with DB and private files backed up together |

Use matching Frappe and ERPNext v16 release families as the approved local evaluation baseline. Phase 1 should validate exact pins, native authorization coverage, migration and restores on synthetic data using the official Docker project. This also tests whether a shared site meets isolation obligations before domain adoption.

Frappe Framework is MIT and ERPNext GPLv3 under upstream policy. Review component licenses at selected commits, including UI, HRMS, database, queue implementations and images. Review redistribution and custom-app licensing before shipping. [Frappe license policy](https://docs.frappe.io/legal/others/license-and-trademark) · [Dependency matrix](../architecture/dependency-matrix.md).

## Approval record

- **Decision-maker** — The requester in the AINTRIX OS Phase 0 closure chat, acting as the self-identified authorized technical architecture approver. The approval message does not provide a personal name.
- **Decision date** — 15 November 2026 (Asia/Calcutta).
- **Evidence** — The user message titled “AINTRIX OS — Phase 0 Architecture Approval and Closure” explicitly authorizes the stack and resolves the Phase 0 scope.
- **Approved scope** — Development and Phase 1 local infrastructure evaluation only. Exact pins, compatibility, licensing, security and backup and recovery behavior require verification before wider use. Separate approvals govern finance, company isolation and approval policy.

### Approved baseline

> I approve replacing the SRS React/Next.js, Node.js/TypeScript and PostgreSQL baseline for Phase 1 local infrastructure evaluation with matching Frappe and ERPNext v16, Python, MariaDB, a supported Redis-compatible service, Vue 3/Frappe UI with compatible Tailwind, and Docker Compose. Exact pins, compatibility and recovery must be verified. This approval is scoped to the technical baseline.

There is no existing application or ledger to migrate. Before any finance cutover, map and reconcile legacy workbooks, chart, company identifiers, opening balances, historical references and private evidence. Preserve originals, reconcile sample imports to source and obtain Finance approval of the cutover and recovery plan. Retaining the original stack would require selecting and integrating an accounting system capable of the same controls.

Upstream documents the v16 runtime line and matching Frappe/ERPNext branches for container builds. That verifies the release-family candidate only. Exact image digests, dependency locks, frontend combinations, queue choice and restore/migration remain untested. Review each pinned license and distribution model. [Frappe requirements](https://docs.frappe.io/framework/user/en/installation) · [Custom image build](https://github.com/frappe/frappe_docker/blob/main/docs/02-setup/02-build-setup.md).
