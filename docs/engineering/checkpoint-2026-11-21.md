# Development checkpoint — 21 November 2026

This is a tested engineering checkpoint, not 100% project completion or formal acceptance. Work continued through reporting, mitigation, capacity/calendar schema, restoration, governance enforcement, accessibility and procurement history. Authorized technical gaps remain as well as human-policy dependencies. No execution continues after this session ends.

## A–D. Application, requirements, phases and functionality

Active synthetic lab: `http://127.0.0.1:18088/desk/aintrix-home`. Protected Phase 2 baseline: loopback 18087. Frappe 16.56.0 / ERPNext 16.55.0; supported native masters remain in use. [Requirements matrix](../requirements/completion-matrix.json) covers all 25 V2 module groups with actual gaps and source references. Complete atomic SRS decomposition is still missing; the matrix is not proof of full requirement coverage.

| Phase | Actual status | Implemented/tested scope and routes | Remaining requirements |
| --- | --- | --- | --- |
| 0 | ACCEPTED | Recorded requirements/architecture foundation | New decisions require their owners |
| 1 | Engineering PASS; final security review DEFERRED | Isolated Docker/Bench, operations and recovery | Independent security acceptance and residual advisory dispositions |
| 2 | Engineering PASS; formal owner review PENDING | Native Company and Entity Profile; `/desk/aintrix-entity-profile`; baseline 12/12, prior create/edit/history and current Desk/export regression | Owner acceptance and ADR-0002; no fresh-site create workflow rerun claimed here |
| 3 | PARTIAL | `/desk/aintrix-access-review`, proposals, expiry/reviewer history, search/exports, deny-only previews, native Company permission safeguards | Delegation, authority identities, MFA coverage, approved grants/revocation; ADR-0002 |
| 4 | PARTIAL | Home/search/shared AURORA regions; functional mobile/focus checks; 32 scoped Axe scans | All-screen keyboard/assistive technology, dialogs and both complete UI registers |
| 5 | PARTIAL | `/desk/aintrix-accounting`; native read-only GL/Company/Account/Cost Center checks and exports; genuine isolated native nonzero GL harness | Comprehensive reconciliation, imports, reversals and finance-owner policies/ADR-0003 |
| 6 | PARTIAL | `/desk/aintrix-budget-inspection`; versioned synthetic scenarios, actual/variance/credit/missing/zero handling and exports | Complete forecast and Cost Center portfolios, approved baselines/policies |
| 7 | PARTIAL | `/desk/aintrix-agreement`; private immutable revision evidence, renewal foundation, download denial and recovery | Full template/review/hold/archive governance and legal owner sign-off; publishing disabled |
| 8 | PARTIAL | `/desk/aintrix-mock-signature`; HMAC-bound mock callbacks, replay/timestamp/document/cancellation tests | Failure/lifecycle reporting, approved provider sandbox and real signatory rights |
| 9 | PARTIAL | `/desk/aintrix-funding-request`; draft/review-ready intake, currency/evidence checks, deny-only adapter | Repayment/reconciliation lifecycle and ADR-0003/0004; posting/transfer disabled |
| 10 | PARTIAL | `/desk/aintrix-command`; 20 actual-record indicators, auditable deterministic summary, Company/Group-prototype measurements | Broader new-workstream indicators/drill-downs and approved Group authority |
| 11 | PARTIAL | `/desk/aintrix-kpi-portfolio`; corrections, previous periods, compatible explicit synthetic parent sums, exports/charts | Full hierarchy/missing-measurement/aggregation edge coverage and approved business KPI definitions |
| 12 | PARTIAL | `/desk/aintrix-operations`; existing Task mitigation start/complete/reopen/evidence, history, scoped reports/exports | Wider lifecycle/concurrency/owner/search scenarios and approved escalation policy |
| 13 | PARTIAL | `/desk/aintrix-crm`, `/desk/aintrix-procurement`; native conversion/follow-ups, stage/currency forecasts, comparable draft lines, response gaps, recorded vendor-review history/exports | Historical Lead qualification unavailable (`track_changes=0`); full conversion trends and procurement lifecycle/qualification policy |
| 14 | PARTIAL | `/desk/aintrix-organization`, allocation/calendar native forms; append-only corrections, explicit recorded days, unknown/zero availability, Department history; compliance/meeting/continuity foundations | Recurring calendars, approved scheduling/inheritance, resource rollups, continuity versions/dependencies and broader HR coverage |
| 15 | PARTIAL | Authorization/export/private-file/worker controls, retained recovery and performance evidence | Independent audit/penetration review, refreshed dependency/container dispositions, full security/UAT/release coverage |

## E. UI and browser evidence

Native Desk forms and existing shared AURORA styles remain in use; no alternate frontend stack was introduced. [Accessibility scope and limitations](aurora-accessibility-2026-11-21.md). Procurement now shows current review owner/status, recorded native Version transitions and review links, and provides CSV/XLSX history downloads. Missing historical events are labeled rather than reconstructed. Reviewed is not an invented business qualification or purchase authorization.

The execution ledger records actual runner invocations/results and failures fixed. Browser test existence alone does not establish PASS. Private QA dependencies and evidence remain outside Git. Protected baseline create/edit was verified earlier on the then-empty disposable site; that destructive-assumption runner was not rerun against today's populated source.

### Executed regression inventory

Bench PASS: **22 source tests** (Vendor Review 3; Access Proposal 1; Agreement 2; Budget Scenario 1; Capacity Allocation 1; Funding Request 3; Goal Measurement 1; Meeting Record 1; Operations Issue 2; Strategic Goal 1; Summary Audit 1; Working Calendar 1; root governance module 4), plus **12 protected-baseline Entity Profile tests**. Each suite used `bench --site <its-isolated-site> run-tests --doctype <name>`; root governance used `--module aintrix_os.test_lab_governance`. The fixture failures and successful corrections are recorded in the execution ledger.

Final sequential browser regression PASS for all ten:

```text
node infra/scripts/check_commercial_lab.cjs
node infra/scripts/check_integrated_reports.cjs
node infra/scripts/check_organization.cjs
node infra/scripts/check_capacity_command.cjs
node infra/scripts/check_mock_funding.cjs
node infra/scripts/check_aintrix_home.cjs
node infra/scripts/check_governance_boundaries.cjs
node infra/scripts/check_phase2_desk.cjs
node infra/scripts/check_phase2_background_export.cjs
node infra/scripts/check_wave_authorization.cjs
```

Additional executed harnesses include `check_native_gl.py` (nonzero native GL and complete posting rollback), `check_lab_boundaries.py` (four-site identities/side effects), `check_pdf_options.py`, `check_chromium_containment.py`, `check_aurora_accessibility.cjs` (32 scoped scans), and the capacity milestone's recovery/query/benchmark harnesses documented in their artifacts. Tests were not all run as one global application command; site-specific isolation is intentional. This inventory is not a coverage percentage or exhaustive SRS/UAT suite.

## F. Database, migrations and fixtures

Source-only supported Bench migration added `Aintrix Working Calendar`, child `Aintrix Calendar Day`, and four Capacity Allocation fields: unique `supersedes`, `correction_reason`, server `recorded_at`, immutable `calculation_snapshot`. [Data/interval/constraint and rollback contract](capacity-corrections-calendars.md). Native Company/Employee/Department/Task/Project/Lead/Opportunity/Supplier/accounting masters were preserved. Mitigation and other reporting use existing fields; governance/procurement-history changes require cache/image refresh, not another schema migration.

All persistent new fixtures are synthetic. Financial integration uses a third isolated database and supported native Journal Entry lifecycle, then rolls back. No direct GL row insertion. Source native submission/ledger writes and Company permission changes are blocked through supported application paths. Tests do not establish protection against a trusted administrator running arbitrary SQL/private framework helpers.

## G. Security engineering

Administrator-only source APIs check Company/resource/action/state and related Company links. Restricted/Guest denial includes list/detail/search, synchronous and queued exports, result/status visibility, private File metadata/content and guarded downloads. Installed Report Builder queue initiation is guarded before enqueue, with native worker permissions retained. Mail is muted and Email Queue remains empty. The new native bulk permission overrides close direct-delete paths that bypassed Document hooks.

PDFKit option controls, Chromium launch/downloader containment and disabled built-in MCP remain enforced. App frontends publish only loopback 18087/18088; database/Redis have no published host ports. Credentials, backups and browser artifacts are outside Git. No real outbound contact, funds or legal signing was enabled.

Historical Phase 1 scanner/reviewer records retain unresolved Critical/High findings for their exact reviewed digests. No fresh whole-image scan or independent review was performed in this wave; those findings are not claimed resolved by feature tests. [Security decision record](../security/phase-1-security-decision.md), [development-only gate](phase-acceptance-policy.md). Technical-administrator trust, business authority separation and full source/file/print/session/CSRF/AI prompt-injection coverage remain incomplete.

## H. Performance

[Measured query attribution and benchmarks](command-query-profile-2026-11-20.md): latest 100-sample warm Company p50/p95/p99 **50.7/71.7/90.9 ms**, Group prototype **69.7/111.0/127.0 ms**, plus 120 rollback-only risks **57.3/104.2/127.2 ms**. Warm SQL 42–43; cleared-cache profile 410 calls including 364 metadata calls. These are local in-process measurements with instrumentation, not HTTP or production SLAs. No authorization-crossing result cache was added. The exact historical 341-call condition was not reproduced.

## I. Recovery and preservation exception

Capacity-schema recovery matched **33 table snapshots and 30 file hashes** in distinct `aintrix-capacity-calendar-recovery.localhost`; restored login/private downloads/worker reads and restart persistence passed. Temporary 18089 frontend was stopped; retained databases/volumes remain. Later source fixtures do not belong to that historical snapshot. No repeat restore was performed merely for browser/code-only changes.

**Preservation error:** native backup rotation removed older original source archives before retention copies were made. Their original bytes are unavailable. The earlier restored database/files survived and were freshly archived; that is not recovery of the original archive bytes. New unique retained backup directories preserve preexisting temporary archives before native rotation and are copied outside Docker. [Incident and retention/rollback runbook](../operations/backup-restore.md#retained-development-snapshots).

Final image `sha256:03037b9ddc81012127c00389b1bf30cd297e197fed6412e4b2a8fa4c3889633c`: seven app containers matched; 162 source-file hashes matched the baked backend. Five complete application-table snapshots remained unchanged across backend/worker/frontend recreation. Final-image Meeting Record and Vendor Review Bench reruns passed, and the four-schema boundary probe passed again. Git integrity exited successfully; dangling objects were retained without pruning.

## J. Governance

ADR-0002/0003/0004 PENDING. No owner approval was invented. Company grants/revocation, governed approval, posting policy, transfers, real signing and production promotion remain disabled. Engineering previews do not certify business authority. Phase 2 formal acceptance awaits owner review; independent security audit PENDING (Phase 1 review deferred to Phase 15). Production NO-GO.

## K–L. Git and verdict

Local milestones: `c4c723d` (reports/mitigation/profile), `ace4d57` (capacity/calendars/recovery), `25a6ce5` (governance/accessibility), `13ffd44` (procurement/history verification). Earlier entry checkpoints `ada2877`/`fc4b8d4` are preserved. No push, publication or remote creation. [Exact feature changed-file manifest](checkpoint-2026-11-21-files.txt) covers entry through `13ffd44`; subsequent checkpoint-documentation updates are separate. Use `git diff --name-status ada2877..HEAD` for the current complete diff.

Overall development requirements: **PARTIAL**. Tested feature subsets are implemented/integrated; whole Phases 3–15 are incomplete. Remaining work includes technically feasible engineering as well as external decisions. Neither 100% completion, independent security acceptance nor production readiness is established.
