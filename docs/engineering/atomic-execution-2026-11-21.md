> Historical checkpoint report. Current source decomposition, classification and later evidence: [21 November continuation](completion-continuation-2026-11-21.md). The canonical register now uses `summary.incomplete_ids`; earlier counts below are retained history.

# Atomic execution evidence — 21 November 2026

Entry `f256e49`, clean worktree. Overall engineering remains PARTIAL. ADR-0002/0003/0004, owner acceptance and independent security review remain pending. Production promotion remains NO-GO.

## Financial source validation

Added `aintrix_os.financial_import` and Accounting Inspection's **Validate Financial Source** dialog. The synthetic template has exactly eight columns: reference, company, posting_date, account, cost_center, currency, debit, credit. This is an evaluation format, not an owner-approved workbook standard.

Only disposable-site Administrator can validate a private local File attached to the selected Company. Maximum 2 MiB, 1,000 rows, one XLSX worksheet, bounded archive expansion. Formula/error cells, macro/external-link packages, malformed headers and excess columns are rejected. Native Account/Cost Center/Fiscal Year snapshots validate Company references, enabled leaf status, currency and reporting dates. Decimal amounts, within-source duplicates and row-specific errors are reported. SHA256 uses original bytes. Authorized CSV/XLSX templates and error exports reuse formula-safe downloads.

INVALID and VALIDATED_ONLY results always contain approved=false, posted=false, posting_enabled=false and native_accounting_validation_executed=false. No accounting document, Data Import or GL Entry is created. Balanced preview does not establish posting validity or bank reconciliation.

The next milestone added **Aintrix Financial Import**, an immutable validation record, because a durable import lifecycle is distinct from native accounting and cannot safely reuse an AI summary or a posted document. It retains the private source, SHA256, reporting period, validation status, versioned validation JSON, native submitter/creation metadata and unique identity. Company and File locking serialize concurrent staging. The identity includes validator version, Company, exact source bytes and period; retrying the same request returns the original evidence. Native File guards prohibit tested publication, URL/reassociation changes and deletion of referenced source evidence. These are application controls, not WORM storage or protection against a privileged database/filesystem maintainer.

Accounting Inspection now exposes retained history, CSV/XLSX history exports and immutable record drill-downs. Home includes Financial Import Evidence, and Command Centre's twenty-first indicator counts actual retained validations, explicitly not postings. Exact source-to-ledger diagnostics distinguish unique field matches, unmatched, ambiguous and invalid source rows, without claiming bank reconciliation or validating external reference authenticity. Matching fields are date, Account, Cost Center, debit and credit; source reference/counterparty are not matched.

Remaining imports: semantic duplicates across different files, approved workbook/mapping policy, native draft adapters, full failure-attempt history, background import jobs and policy-specific native validation. Invalid schema/formula/archive requests are rejected before staging; they do not yet have dedicated durable failure-attempt records. Retrying equal bytes does not prove that similar business transactions in different files are distinct. Staging never activates accounting adoption or posting.

Executed `bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_financial_import`: initially 5/5, then 6/6 with matching, finally **8/8 PASS** with staging. Initial negative fixture used a nonexistent Company; corrected to an existing different Company and reran. Tests cover CSV/XLSX equivalence, decimal totals, duplicates, invalid rows/amounts/dates, period/currency compatibility, formulas, extra worksheets, private/public/wrong-Company sources, Guest/restricted denial, exact/ambiguous/missing matches, idempotent immutable staging/source protection and unchanged accounting counts.

Executed `node infra/scripts/check_financial_import.cjs`: **PASS** on 18088, including simultaneous staging requests returning one record, retained history, immutable source/record, exact byte checksum, error/GL preview, CSV/XLSX errors/templates/history, actual dialog workflow and private download/API denial. Four populated dialog Axe scans: 1280/320 widths × light/dark, plus reflow, forward Tab containment and Escape. Fixed confirmed accessible-name and Tab-escape defects. No universal accessibility or assistive-technology certification. Initial runner errors (Axe selector/context and cleanup attempting to delete retained evidence) were corrected without suppressing rules or removing evidence. A failed cleanup runner was interrupted; no background browser execution is intended.

Fresh read-only code review identified **ENG-IMPORT-XLSX-001 (P2)**: understated worksheet dimensions could silently hide rows/cells from openpyxl read-only iteration. The regression first failed against the old parser. The fix preflights actual bounded worksheet XML (UTF-8, no DTD/entities, explicit ordered/unique coordinates within eight columns/1,001 total rows), then resets declared dimensions before iteration. Forged hidden formula row, column I and row 1,002 regressions PASS. The reviewer independently reran the in-memory reproductions and confirmed resolution; this is not the Phase 15 independent security audit. Validator version is now **synthetic-v2**, giving corrected validation a distinct idempotency key while preserving earlier immutable v1 evidence. Historical recovery points precede this code-only parser revision. No new XML dependency was installed. Browser also checks reverse Tab, missing-CSRF rejection and wrong-Company staging denial.

Fresh-creation concurrency testing also exposed a repeatable-read race: a locking existence query saw the committed winning record, but its subsequent nonlocking read could still use an older snapshot and return 404. The read is now `get_doc(..., for_update=True)`. Two consecutive browser runs with new checksums each time passed, each asserting exactly one creation, one reuse and the same record. Earlier tests that only retried already-present evidence were insufficient for this race. The read-only reviewer confirmed the current-read correction; concurrency execution was performed by this session, not by the reviewer.

Protected baseline Entity Profile Bench **12/12 PASS** after image recreation; no migration.

## Budget, KPI and native ledger integrations

Budget Inspection has **Compare Versions**, adjacent predecessor deltas, undefined percentages from zero, provenance/assumptions, historical/latest labels and CSV/XLSX exports. Values remain synthetic estimates. Bench Budget Scenario **2/2 PASS**; browser version report, negative API/exports and eight scoped AURORA scans (four widths × light/dark) PASS. No budget approval or financial targets invented.

KPI explicit synthetic aggregation now rejects unknown/different Company on parent, child or measurement; compatible period comparisons also require the same target direction. Four standalone `check_report_aggregation.py` cases PASS. Existing Goal Measurement and integrated browser tests PASS. No business aggregation policy activated.

`check_native_gl.py` PASS in verified `aintrix-native-gl-test.localhost`: native Journal Entries yield expense 100.10, credit 20.05, opening boundary 5, native Trial Balance closing 85.05. Native cancellation retains GL evidence and excludes cancelled actuals. Second Cost Center expense 3.75 remains separate from main 80.05; exact source-field match is diagnostic only. Finally rollback asserts no GL/submitted Journal Entry/Email Queue remnants.

The selected source regression passed 26 Bench cases across thirteen DocTypes and root governance. With eight new import cases and twelve protected baseline cases, **46 unique Bench cases PASS**. Standalone arithmetic/retention cases are not included in that count. `check_integrated_reports.cjs`, `check_capacity_command.cjs`, `check_governance_boundaries.cjs`, `check_aintrix_home.cjs` and the 32-scan `check_aurora_accessibility.cjs` PASS. Chromium/PDFKit containment checks PASS, as do native worker Guest/restricted denial and five-site boundary checks. This is scoped regression, not exhaustive independent security acceptance.

## Performance

Reproducible existing harnesses: `measure_integrated_command.py`, `measure_auxiliary_reports.py`. Latest twenty-one-indicator local Bench process, synthetic Administrator, 41 current risks/63 person allocation records, MariaDB Questions and tracemalloc; 100 samples per Command scenario, no cross-user result cache. The preceding Bench Summary Audit test finished before measurement; no test/restore process overlapped this latest run.

| Scenario | p50/p95/p99 ms | SQL | Response bytes |
| --- | --- | --- | --- |
| Company | 58.5 / 106.4 / 123.3 | 45 | 5,199 |
| Group prototype/date window | 89.7 / 139.7 / 182.5 | 45–46 | 9,187 |
| Company +120 rollback-only risks | 65.9 / 93.3 / 117.3 | 45 | 5,200 |

Latest first Bench-process call 727.6 ms /365 SQL; this is not a full HTTP cold start or an explicitly cleared-cache measurement. The prior twenty-indicator quiet run had Company 51.2/67.3/92.7 ms, Group 69.3/98.9/128.8 ms and expanded 53.9/103.0/108.1 ms; conditions differ and no causal slowdown claim is made. Auxiliary measurements preceded final staging: Search (30): 7.6/9.3/10.2 ms, 17 SQL, 4,487 bytes. Qualification CSV (30): 3.9/7.0/7.0 ms, 4 SQL, 259 bytes. Short worker (20), including 50 ms polling: 205.1/209.7/259.3 ms. An earlier Command run overlapped Bench tests (expanded p95 284.8, p99 827.9 ms, up to 347 SQL); retained as contended evidence and excluded from quiet conclusions. No production SLA, full cold-cache/HTTP coverage or import-staging performance claim.

## Requirements expansion

`infra/scripts/expand_atomic_requirements.py` reads both original PDFs and the completion request. `docs/requirements/atomic-completion-2026-11-21.json` retains previous audit and PDF SHA256s. There are 729 source-clause inventory rows and 280 requested behavior rows, each with evidence fields and an explicit unverified-ID inventory.

This remains a decomposition checkpoint. **41/280 requested behavior rows (14.6429%) have freshly mapped evidence**. The combined inventory ratio is 41/1009 (4.0634%), which is not a defensible whole-product completion percentage: 729 original source clauses still need atomic decomposition/cross-mapping, and source/request rows overlap. Compound clauses, V2 normative applicability, individual implementation/test mappings and per-action approval classification need review. Conservative unverified status does not imply every underlying feature is absent. Original 50-row audit remains unchanged.

Exact unverified IDs are in `summary.unverified_ids` (968 inventory rows); known approval-dependent source rows are in `summary.owner_approval_ids`. Earlier acceptance blockers remain SRS-28-01/02/05/06/07/09/10/13/17/20. This is not an exhaustive business-dependency audit. The small `dependency_ready_queue` selects concrete next independent behaviors; it does not replace the original backlog.

## Migration, recovery and continuation

Initial validation/budget/KPI changes were code-only. A subsequent supported **source-only migrate** installed Aintrix Financial Import. Baseline metadata was not migrated and its new-DocType absence was checked. Existing tables, Company profiles, archives and volumes were retained. Browser source evidence bound to staging is intentionally retained; unreferenced temporary uploads are deleted. Bench database fixtures roll back; native insertion may leave synthetic filesystem artifacts.

Pre-schema retained point: `aintrix-phase2-workflow.localhost-20261121_044840_454545`. It restored into new `aintrix-atomic-recovery.localhost`: **34 table snapshots /40 file hashes**, seven accounting/reference tables, calendars/revision relationships, worker, nine-module Desk, private revision download integrity/authorization and logout PASS, repeated after backend/worker restart. External eight-file inventory verified (2,412,754 bytes). Its temporary frontend was stopped; database retained.

Post-schema retained point: `aintrix-phase2-workflow.localhost-20261121_045951_146336`. External eight-file manifest/archive verification PASS (2,427,626 bytes). New target `aintrix-import-recovery.localhost`: **35 table snapshots /42 file hashes**, seven extra native accounting/reference tables, worker read, ten-module Desk including staged source hash/private download, authorization and logout PASS. Table/file/worker and browser checks passed again after backend and worker restart. Temporary recovery frontend stopped; database retained. Seven distinct schemas and applicable no-GL/no-email/no-Purchase-Order/MCP/baseline invariants PASS. Source scheduler re-enabled; recovered schedulers disabled. Later browser/Bench fixtures can be newer than the sealed point. Both copies reside outside repository and native rotation directories. Native age/count rotation fixtures PASS; standalone retention 5/5 PASS on Windows and Bench/Linux. Older removed original archive bytes remain unavailable.

Rollback: build the preceding revision in an isolated checkout/image, preserve current sites and validate against a distinct recovery site. Never overwrite active or protected databases.

Remaining work includes full source atomic decomposition, approved financial template/mapping/native adapters, complete finance/reconciliation/forecast portfolios, broader KPI/calendar/commercial/governance/security behavior and the independent release gate. Matrix rows with source_review_complete=false or classification_review_required=true need individual review; these flags never authorize governed activation. No continued background execution after the session.

## Phase and route inventory

| Phase | Actual status |
| --- | --- |
| 0 | Prior ACCEPTED foundation retained |
| 1 | Prior engineering PASS; independent security acceptance deferred |
| 2 | Engineering PASS; owner acceptance pending; protected baseline regression PASS |
| 3 | PARTIAL: deny-only access/provisioning prototypes; ADR-0002 pending |
| 4 | PARTIAL: 32 existing controlled-region scans +8 budget-version +4 import-dialog scans; universal/manual coverage incomplete |
| 5 | PARTIAL: durable validation staging, diagnostics and native GL integration; governed adoption/posting and broader reconciliation incomplete |
| 6 | PARTIAL: synthetic version comparisons/actual diagnostics; complete forecasts/revenue/cash planning incomplete |
| 7 | PARTIAL: existing agreement revisions retained; legal publishing disabled |
| 8 | PARTIAL: existing mock signing retained; real providers/signing disabled |
| 9 | PARTIAL: existing funding readiness retained; approvals/transfers/posting disabled |
| 10 | PARTIAL: existing real-record Command Centre/prototype; full integrations/production Group authority incomplete |
| 11 | PARTIAL: compatible Company-aware synthetic KPI aggregation; complete strategy/period coverage incomplete |
| 12 | PARTIAL: native Task/risk/mitigation foundations; complete incident/product/escalation scope incomplete |
| 13 | PARTIAL: existing native CRM/draft procurement; complete commercial/revenue workflows incomplete |
| 14 | PARTIAL: existing calendars/capacity/compliance/meetings/continuity; complete behavior coverage incomplete |
| 15 | PARTIAL: scoped regressions, current restores and performance evidence; exhaustive UAT/security/release incomplete |

Local evaluation stack unchanged: ERPNext 16.55.0, Frappe 16.56.0, Python/MariaDB/Redis, custom AINTRIX app. Existing Desk routes: `/desk/aintrix-home`, `aintrix-accounting`, `aintrix-budget-inspection`, `aintrix-command`, `aintrix-kpi-portfolio`, `aintrix-organization`, `aintrix-crm`, `aintrix-procurement`, `aintrix-operations`, `aintrix-access-review`, `aintrix-search`. New retained record route: `/desk/aintrix-financial-import/<key>`. Native ERPNext records remain authoritative for ledger reads; finance adoption remains pending ADR-0003. No replacement stack or financial policy approved.

## Reproduction and exact continuation

Run Bench from `/home/frappe/frappe-bench` in `aintrix-phase2-backend-1`, site `aintrix-phase2-workflow.localhost`. New tests: `bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_financial_import`; budget: `run-tests --doctype "Aintrix Budget Scenario"`. Protected regression uses `aintrix-phase2.localhost` and `Aintrix Entity Profile`. Browser secrets/dependencies remain under private `%LOCALAPPDATA%/AINTRIX/phase2` as documented in the ledger; no credential values committed.

`node infra/scripts/check_financial_import.cjs` and `node infra/scripts/check_budget_scenario.cjs` reproduce new workflows. Existing Python harnesses run by piping their source into the Bench environment's Python from its `sites` directory. Restore scripts refuse existing target directories and allow only the explicitly named disposable recovery sites. Never rerun a restore over either active database. Keep sealed backup directories and externally copied manifests private.

Next unclosed concrete IDs include EXEC-04-009 (semantic cross-file duplicates), EXEC-05-006 (cash projection foundations), EXEC-06-006 (broader period comparisons), and all other `summary.unverified_ids`. Staging's malformed-file attempt history and source-reference reconciliation remain incomplete despite the verified valid/invalid-row staging subset. Future schema changes need another sealed point and a new distinct restore target.

Current reviewed application image: `sha256:6a1e0954b6280c506db2d09ce4bc61ebe8d4d4849a39f2a8833cc9d87a881fbd`; seven application containers match, and 172 source file hashes match the backend. Changed-file inventory: [exact paths](atomic-2026-11-21-files.txt). No push. Local commits are available with `git log --oneline f256e49..HEAD`; entry milestone `8f66899` records the initial preview/source inventory, followed by the durable staging/report/recovery milestone.

Final validator-v2 retention point: `aintrix-phase2-workflow.localhost-20261121_052323_117575`, eight externally verified files /2,443,686 bytes. Restored into a new eighth schema, `aintrix-final-import-recovery.localhost`: **35 tables /47 file hashes** and seven additional accounting/reference tables matched. Ten-module Desk including retained import source integrity/authorization/logout, table/file equality and worker reads passed before and after backend/worker restart. Temporary frontend stopped; source scheduler enabled and recovery scheduler disabled. All eight schema identities and applicable no-posting/no-mail/no-MCP/baseline preservation invariants passed. This final point includes v2 evidence; earlier points remain preserved. Source schema remains the single additive new DocType; later parser/focus/concurrency/dashboard changes are code-only.
