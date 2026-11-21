# AINTRIX OS

AINTRIX OS is an enterprise operating system for managing group entities, venture operations, governance, and finance. [SRS v1.2](docs/reference/AINTRIX_OS_SRS_v1.2.pdf) governs business requirements. The [16-phase roadmap](docs/roadmap/16-phase-roadmap.md) runs from Phase 0 through Phase 15.

## Development status

- [Phase 0](docs/engineering/phase-0-acceptance.md) was accepted on 15 November 2026 and records the requirements reconciliation, architecture decisions, and engineering foundation.
- [Phase 1](docs/engineering/phase-1-acceptance.md) is engineering-complete for isolated synthetic-data evaluation. [ADR-0001](docs/decisions/ADR-0001-technology-stack.md) approves the local ERPNext and Frappe v16 stack with Python, MariaDB, Redis, and Docker Compose. Final independent security review is deferred to Phase 15.
- [Phase 2](docs/engineering/phase-2-acceptance.md) implements a synthetic entity registry linked to native ERPNext Companies. See the acceptance record for current verification and the [ADR-0002 decision request](docs/decisions/phase-2-adr-0002-decision-request.md) for pending governance decisions. Phase 2 acceptance remains blocked.

## Local development

The active synthetic development lab is `http://127.0.0.1:18088/desk/aintrix-home`; port 18087 is the protected Phase 2 baseline. Current cross-phase implementation and test evidence is recorded in the [autonomous execution ledger](docs/engineering/autonomous-execution-ledger.md). CRM, draft quotation comparisons and KPI trends provide Administrator-only CSV/XLSX downloads. Parent KPI sums require an explicit synthetic aggregation selection and compatible definitions, units, directions and measurement periods. These capabilities do not establish whole-phase acceptance.

The Home now links 24 modules, including explicit working calendars. [Capacity corrections and calendar reporting](docs/engineering/capacity-corrections-calendars.md) retain immutable history and distinguish unknown from zero capacity. Risk mitigation uses existing Tasks with evidence-preserving completion/reopening. Access review, Operations, budget and native GL reports provide authorized downloads. The [25-module completion matrix](docs/requirements/completion-matrix.json) records actual gaps; Phases 3–15 remain partially implemented. Use [retained backups](docs/operations/backup-restore.md#retained-development-snapshots) for new snapshots.

Use [local setup](docs/operations/local-setup.md) for prerequisites, secret initialization, and service startup. Follow the [Phase 2 setup and verification steps](docs/engineering/phase-2-acceptance.md#isolated-development-environment) for the separate lab at `http://127.0.0.1:18087`. Keep generated credentials outside the repository. See [service operations](docs/operations/start-stop-restart.md) and [backup and restore](docs/operations/backup-restore.md) before recreating services or restoring data.

Administrator-only [governance previews](docs/engineering/disabled-governance-boundaries.md) explicitly deny grants, approvals, posting and transfers. Procurement comparisons expose recorded vendor-review transitions and authorized history exports. [Scoped accessibility evidence](docs/engineering/aurora-accessibility-2026-11-21.md) covers four populated screens; it does not certify all ERPNext pages. See the execution ledger for tested milestones and remaining requirements.

The [21 November development checkpoint](docs/engineering/checkpoint-2026-11-21.md) provides the phase 0–15 matrix, executed tests, schema/security/performance/recovery evidence, preservation exception and remaining approvals.

The [requirements closure checkpoint](docs/engineering/engineering-closeout-2026-11-21.md) adds immutable continuity revisions, prospective Lead qualification history and read-only native GL/Trial Balance diagnostics. It records current test/performance/recovery results and the still-partial 50-row source acceptance/module audit. The [backup runbook](docs/operations/backup-restore.md) now documents both native cleanup paths and verified retention outside them. Overall development remains partial; production stays NO-GO.

## Repository layout

| Path | Contents |
| --- | --- |
| `apps/aintrix_os/` | Frappe app, Entity Profile controller and integration tests |
| `frontend/styles/` | Shared AURORA design tokens |
| `infra/docker/` | Local images, Compose configurations and dependency patches |
| `infra/scripts/` | Local setup, regression and recovery checks |
| `docs/` | Requirements, roadmap, decisions, operations and acceptance evidence |
| `.agents/skills/` | AINTRIX DevOps engineer, ERPNext engineer, finance engineer, frontend engineer, QA engineer, and security auditor skills |

## Security boundaries

Use isolated local environments and synthetic data. Preserve Chromium containment, PDFKit option protections, and the disabled built-in Frappe MCP setting. Keep database and queue services unpublished. Production promotion is no-go, and real business data, bank access, fund transfers, and external production integrations are outside the development authorization. [Phase acceptance policy](docs/engineering/phase-acceptance-policy.md)
