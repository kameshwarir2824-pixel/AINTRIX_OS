# Requirements completion continuation — 21 November 2026

Entry `78bb357`, working tree clean. Previous 46-case Bench/recovery evidence is historical and retained, not silently counted as rerun. Production NO-GO; ADR-0002/0003/0004 and independent security/owner acceptance remain pending.

## Canonical source register

`docs/requirements/atomic-completion-2026-11-21.json` is the one canonical register, schema 2. Its prior register is recoverable from `78bb357` with SHA256 recorded. Original SRS v1.2 (24 pages), V2 (37 pages), all nine diagram pages and the written controls were inspected. The old V2 page-sized clauses have been replaced with PDF-block assertions and explicit source dispositions. Quoted compound requirements are projected into independently checkable operands; the full conditions remain attached to each source unit. Cardinality and relational constraints retain their source context.

The register initially contains 2,120 active document assertions/requested behaviors and 1,257 source units. Context, conceptual/sample diagrams and superseded proposed palettes are retained with reasons. The approved AURORA contract governs palette supersessions. All previous source IDs map to descendants/dispositions; all 280 prior execution IDs remain. Four structural/source/evidence tests PASS (`python infra/scripts/test_completion_register.py`). The builder refuses regeneration after reviewed milestones are added.

Classification uses the requested A–G definitions. Four previous broad import rows were downgraded from verified because rejected parser/schema attempts were missing. Existing module/source-code presence is not promoted to A. B denotes identified existing implementations whose exact workflow verification remains incomplete. C is conservative module-foundation evidence, not proof of the complete quoted behavior. E/F/G distinguish owner actions, real external arrangements and independent review. The denominator counts source obligations, including overlaps, not unique product features or a production-completion percentage.

## Phase 5 — retained rejected sources and duplicate review

Validator `synthetic-v3` extends the existing immutable Financial Import with `REJECTED_SOURCE`. Eligible private local managed sources up to 2 MiB retain failed schema/encoding/workbook parsing evidence, source checksum, Company, period, engine version and first submission identity/time. Counts and totals are unknown when parsing fails. Preview is nonpersistent; Retain Validation Evidence explicitly creates or reuses the immutable record. Invalid row and validated-only states remain distinct from source rejection and from accounting posting. Select metadata was updated only on the disposable source; no new DocType or baseline migration.

Idempotency now includes parser format as well as engine, byte checksum, Company and dates: identical bytes interpreted as CSV versus XLSX cannot reuse incompatible validation evidence. A source exceeding the actual byte cap is rejected without retaining a checksum of a prefix. Native File can transcode unsupported text; checksum and measured size describe actual managed bytes. The snapshot flags discrepancies with native File size metadata. This does not claim recovery of an original upload transport that native File has already transformed.

Duplicate diagnostics inspect at most 100 imports /8 MiB of evidence /5,000 recorded rows, with fixed, parameterized Company/period SQL for the size preflight and permission-checked source retrieval. Only explicit normalized reference/Company/date/Account/Cost Center/currency/debit/credit matches across distinct byte checksums are candidates. Newest evidence is selected per checksum/format/reporting period before excluding invalid/rejected rows; old valid evidence is not silently revived. Legacy source format comes from authorized private Company File metadata. Revalidation of the same bytes is not another transaction. No merge, posting, financial recognition or matching policy is applied.

Accounting Inspection provides source-level errors, retained rejected-source history, duplicate review, evidence links and CSV/XLSX exports. Formula-like references are escaped in both export types. No chart of accounts, financial standard or approval policy was approved. Source-reference/counterparty reconciliation, arbitrary business-semantic matching, async import jobs and per-HTTP-retry attempt logs remain incomplete. Oversized/unauthorized sources are rejected before durable evidence creation; no fake checksum or unauthorized audit write is used to claim universal attempt capture.

## Tests and review

Executed `bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_financial_import`: **12/12 PASS**, including prior eight cases plus rejected-source persistence, format-sensitive identity, duplicate/legacy history distinctions and forged-size protection. An initial encoding fixture exposed native File transcoding; the test now compares actual managed bytes, and size discrepancies are recorded rather than inventing original bytes. Accounting document/GL counts remain unchanged.

`check_import_completion.cjs` exercised actual persisted CSV/XLSX/rejected sources, normalized candidates, native Desk controls, source immutability, actual XLSX formula-cell inspection, CSV escaping, four controlled-region scans and Company/restricted/Guest denials. The initial run passed. A repeated-run fixture incorrectly tried to delete a newly uploaded alias instead of the canonical retained source after idempotent reuse; the assertion was corrected to check the actual retained File. Final rerun results and recovery are recorded below when observed.

Read-only code review found a P2 older-evidence fallback: newer invalid/rejected snapshots were skipped before selection, permitting older valid evidence. Selection was moved before eligibility filtering and scoped by format/period; new regressions pass. Reviewer confirmed resolution by inspection. This is engineering review, not independent security certification or owner acceptance.

## Migration and recovery

Prechange sealed point `aintrix-phase2-workflow.localhost-20261121_085740_700869` was externally copied and verified (8 files, 2,445,475 bytes), without deleting existing archives. Intermediate retained points remain preserved. Postchange recovery is required before the schema/file milestone is committed. Source scheduler is temporarily disabled for a quiet recovery comparison and must be re-enabled afterward. Never overwrite active or protected sites; new recovery target is `aintrix-import-lifecycle-recovery.localhost`.

### Observed closeout

The corrected repeated `check_import_completion.cjs` passed. Existing `check_financial_import.cjs` also passed after repairing a dangling native Link `aria-owns` reference in the app's source-file dialog; popup controls now reference only a connected suggestion list. No accessibility rule was suppressed. The retained submitter/time/period assertion passed its targeted Bench rerun.

Quiet postchange point `aintrix-phase2-workflow.localhost-20261121_093829_173429` was externally copied and verified: eight files /4,569,886 bytes. Restore into the new lifecycle recovery site passed **35 table snapshots /61 file hashes**, seven additional native accounting/reference tables, separate configuration and worker reads. Ten-module Desk, private source/revision checks, denied access and logout passed before and after backend/worker restart. The temporary recovery frontend was stopped; its database is retained. Source scheduler was re-enabled. Nine schemas are distinct; protected baseline profiles and absence of experimental metadata remain verified. Source GL, posted Journal Entries, Purchase Orders and Email Queue remain empty.

Reviewed finance image: `sha256:4e777ac80cc0bd6807f70c866a6bcaea642ded4bfcdb718b529e9faceec3151c`. The register now has A42/B15/C1971/D15/E60/F9/G8, total2,120; A=1.9811% of the explicit overlapping assertion/request denominator. Five narrowly evidenced staging/status/submission assertions were promoted; broader import audit and reconciliation remain partial. PostgreSQL adoption and approved finance templates explicitly await owner resolution. Four register tests pass after promotion.

Recovery: retain all archives and volumes. To reverse application code, rebuild the previous commit in isolation; preserve the additive status metadata and newer immutable records. Never restore over an active site. Historical lost original archives remain unavailable and are not replaced by these new checkpoints.

## Remaining work and continuation

After the finance milestone, proceed to explicit synthetic cash-projection foundations (`EXEC-05-006`), then resource availability/project rollups and other dependency-ready behavior. Source approval requirements remain disabled. Exact incomplete IDs, source assertions, dependencies and remaining actions are in the canonical register. No background work continues after the session ends.

This paragraph records the initial queue. Resource rollups and exact KPI comparisons were subsequently completed below; cash projection remains the next unclosed independent slice.

## Phase 14 — recorded Company/project resource rollups

Commit base ff44d4a. Existing Organization report now counts capacity once per person across projects, clips explicit daily allocations inclusively, exposes known/unknown person-days and complete-coverage state, and links effective project/allocation evidence. Corrections remain append-only; current employee departments and recorded historical departments remain distinct. Pooled period totals are counted but never prorated or mixed into person hours. Dates use ordinal sweep boundaries to support date.max. CSV/XLSX inherit Company/Administrator/read/export checks and formula escaping. No DocType/schema migration, policy or stored-report rewrite.

Executed integration harness `check_organization_bench.py`:2/2 PASS, including actual rollback-only native Employee/Project/allocation chains, transfers, zero corrections, clipping, pooled exclusion, unknown gaps and maximum-date boundary. The harness calls environment_identity before write fixtures. `check_organization.cjs` passed persisted Desk save/correction/calendar workflows, project/Company arithmetic, CSV/XLSX endpoints, actual export button download, Guest/restricted denials, keyboard drilldown and four controlled-region Axe scans at1280/320 in light/dark. The first Axe attempt failed because the old runner used implicit browser.newPage contexts; it now creates explicit isolated contexts as required by Axe. No Axe rules suppressed.

Read-only reviewer found no important issue; no independent acceptance claimed. Image7be209e6b1e37922db1c8afa1c493c638bfef0c2862fe9c730280f2cc3d2c471 rebuilt; all seven application containers match and174 app-file hashes match backend. Resource integration2/2 and protected baseline12/12 passed after recreation. Baseline not migrated. Prior finance recovery checkpoint remains retained; newer resource browser fixtures are subsequent synthetic records. Code rollback is rebuild of ff44d4a, with all records/backups retained.

Read-only `measure_resource_rollups.py`:42 employees,51 effective windows,51 projects,85,663 response bytes. First-process899.5ms/6SQL;40 warm samples p50=12.2ms,p95=18.7ms,p99=22.7ms,4SQL each. In-process local timings, no production SLA or improvement claim. Current rollup requirements EXEC-07-011/012 verified; real schedule adoption and complete resource acceptance remain partial. Next independent slice: exact selected KPI period comparison with correction provenance, explicit missing data and compatible units/direction.

## Phase 11 — exact KPI period comparison

Base772df7a. Added compare_periods/export_periods to existing KPI Portfolio. Explicit previous/current intervals must be chronological and nonoverlapping; only exact effective observation periods compare. Missing values stay unknown, equal-duration/unit/direction compatibility is required, and no normalization/cadence rule is inferred. Delta uses Decimal current-minus-previous. Each observation retains its own target snapshot. Source buttons and safe CSV/XLSX preserve correction provenance. No schema migration or rewrite.

Goal Measurement Bench2/2 PASS before and after image recreation. New check_kpi_periods.cjs PASS: actual persisted goal/original/corrected-zero/current observations, target version distinction, missing/overlap/Company checks, CSV/XLSX and formula escaping, actual export button download, keyboard drilldown/reload persistence, immutable-source rejection, four scoped1280/320 light/dark Axe scans and restricted/Guest denial. Existing check_integrated_reports.cjs PASS after recreation: corrected trend arrays, accessible SVG values/geometry, original Compare, exports, budget/native GL, operations/access/search and denial. Read-only review found no important issue, no independent acceptance claimed.

Image0c00d7b41ce673349e3fe4ae5758d35dd34dd07ab51522a370511122c5e67a47 matches seven containers and174 app hashes. Recovery impact is code-only: retain all newer observations and rebuild772df7a to roll code back. Finance restore remains a prior sealed checkpoint, not a claim that subsequent synthetic fixtures were in that archive. Current register A46/B13/C1969/D15/E60/F9/G8,2,120 assertions,2.1698% verified on overlapping source/request denominator. EXEC-06-006/009 promoted with fresh exact comparison and existing trend workflow evidence. Next: explicit synthetic cash scenario inputs, isolated from actual ledger cash and expense-accrual forecasts.

## Final batch audit and reproducible continuation

This batch does not complete all authorized engineering. The register identifies2,120 overlapping source assertions/request rows from1,257 retained source units. Classification A46 ENGINEERING VERIFIED (2.1698%); B13 implemented/missing exact verification; C1969 PARTIALLY IMPLEMENTED; D15 known NOT IMPLEMENTED/technically feasible; E60 BLOCKED BY APPROVAL; F9 external dependency; G8 INDEPENDENT REVIEW PENDING. The2,074 incomplete IDs are listed exactly in summary.incomplete_ids and each row preserves its source assertion, required test and remaining action. B/D counts do not imply all C functionality is implemented. Module foundations and structural inventory tests cannot establish full source acceptance. No whole-product completion claim.

| Phase | Current status and material remaining work |
| --- | --- |
| 0 | Prior ACCEPTED foundation retained; not newly accepted this batch. |
| 1 | Prior engineering verified; final independent security acceptance deferred and still pending. |
| 2 | Prior engineering verified; protected baseline12/12 fresh PASS; owner acceptance pending. |
| 3 | PARTIALLY IMPLEMENTED: access proposal/review foundations; permanent Company/Group business rights and delegation decisions blocked by ADR-0002/0004. |
| 4 | PARTIALLY IMPLEMENTED: scoped AURORA/dialog/Organization/KPI accessibility verified; universal screens/manual screen-reader/form/error/reflow coverage incomplete. |
| 5 | PARTIALLY IMPLEMENTED: bounded import lifecycle, source errors, duplicate candidates and native GL diagnostics verified; complete attempt history, semantic reconciliation and finance adoption/posting remain open. |
| 6 | PARTIALLY IMPLEMENTED: immutable budget/variance/version reports retained; explicit cash scenarios, broader revenue/forecast methodology and approvals incomplete. |
| 7 | PARTIALLY IMPLEMENTED: agreement revisions/review/renewal prototypes retained; approved legal templates and publishing authority pending. |
| 8 | PARTIALLY IMPLEMENTED: mock signing/receipt evidence retained; real provider, signatory authority and legal execution pending. |
| 9 | PARTIALLY IMPLEMENTED: funding readiness retained; thresholds, approvals, real transfers and native posting disabled pending owner policy. |
| 10 | PARTIALLY IMPLEMENTED: real-record Command Centre/search/drilldowns retained; full integrations and authorized production Group behavior incomplete. |
| 11 | PARTIALLY IMPLEMENTED: exact compatible KPI comparisons, corrected trends and exports verified; complete KPI catalog/strategy/portfolio business acceptance incomplete. |
| 12 | PARTIALLY IMPLEMENTED: native Task/risk/mitigation foundations retained; complete incident/escalation/product scope incomplete. |
| 13 | PARTIALLY IMPLEMENTED: native CRM/draft procurement retained; full pipeline, supplier and recognition workflows incomplete. |
| 14 | PARTIALLY IMPLEMENTED: recorded person/Company/project rollups verified; calendars/compliance/meeting/continuity foundations retained; full HR/resource/governance scope incomplete. |
| 15 | PARTIALLY IMPLEMENTED: scoped regressions/recovery/performance and review preparation; full application/container/dependency audit, independent findings disposition, UAT and release approval pending. |

PRODUCTION NO-GO. ADR-0002/0003/0004 remain pending. No architecture adoption, Company grants, finance/recognition rules, thresholds, signatories, compliance dates or independent acceptance invented. Existing Critical/High security findings remain open under the recorded policy. Chromium/PDFKit protections were not changed; no new whole-renderer/security scan claimed. Built-in MCP disabled and nine-schema preservation assertions passed after the final image. HTTP endpoints remain127.0.0.1:18087/18088; temporary recovery frontend stopped.

Changed files: completion-continuation-files-2026-11-21.txt (implementation scope from78bb357; this report and final documentation inventory added separately). Main UI routes are existing /desk/aintrix-accounting, /desk/aintrix-organization and /desk/aintrix-kpi-portfolio, plus immutable /desk/aintrix-financial-import/<name>. One additive Select status migration on source only; no baseline migration. Source text PDFs and previous acceptance evidence remain retained.

Executed reproduction commands, with Bench invoked in aintrix-phase2-backend-1 at /home/frappe/frappe-bench:

```text
bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_financial_import
bench --site aintrix-phase2-workflow.localhost run-tests --doctype "Aintrix Goal Measurement"
bench --site aintrix-phase2.localhost run-tests --doctype "Aintrix Entity Profile"
python infra/scripts/test_completion_register.py
node infra/scripts/check_import_completion.cjs
node infra/scripts/check_financial_import.cjs
node infra/scripts/check_organization.cjs
node infra/scripts/check_kpi_periods.cjs
node infra/scripts/check_integrated_reports.cjs
```

Piped into Bench env Python from its sites directory: check_organization_bench.py, check_expanded_recovery.py, check_recovered_finance.py, check_lab_boundaries.py, measure_resource_rollups.py and measure_integrated_command.py. Browser runs use private AINTRIX_PHASE2_SECRET_DIR and NODE_PATH documented in the ledger. Recovery checks selected AINTRIX_RECOVERY_SITE=aintrix-import-lifecycle-recovery.localhost and its temporary18089 route. Restore must never be rerun over an existing target. Bench/Python selected cases12import+2resource+2KPI+12baseline=28 unique cases; repeated runs/targeted assertions are not extra unique cases. Four source-register tests pass. Five workflow browser runners pass, plus restored Desk before/after restart; accessibility claims are controlled regions only.

Local milestones: ff44d4a finance/register,772df7a resource reporting,8723653 KPI comparison. No push. Read-only engineering reviewer used for each feature; review is not independent security certification. Limited changed-file secret/private-artifact pattern check passed across28 implementation/evidence paths; it is not a comprehensive secret/dependency audit.

Exact next task: EXEC-05-006, SRS§8 p10 and§28 case12. Add explicitly supplied synthetic cash-case inputs and immutable version evidence to the existing scenario workflow; unknown inputs remain unknown, and expense accrual forecasts must not be treated as cash outflows. Keep estimates separate from native posted cash and from opportunity collections. Inspect approved source before schema changes, seal a fresh backup, source-only migrate, test native persistence/Company/export/unknown/zero/negative/retry boundaries and restore into a new distinct target. Never overwrite the retained nine schemas. Remaining semantic import matching and wider source-to-ledger provenance stay partial rather than adopting unapproved recognition rules. This session leaves no background work running.

### Integrated performance and final preservation

Fresh measure_integrated_command.py completed with45 persisted Company risk rows and70 person-allocation history rows. In-process Python tracemalloc and MariaDB Questions instrumentation;100 samples per warm scenario, no concurrent workflow tests. First-process call611.8ms/47SQL/6.81MiB traced peak. These local timings do not establish full browser latency, production SLA or an improvement over older fixtures.

| Scenario | p50 / p95 / p99 ms | SQL | Response bytes | Traced peak / RSS high-water MiB |
| --- | --- | --- | --- | --- |
| Warm Company |200.8 /272.3 /315.8 |45 |5145 |6.64 /86.39 |
| Warm Group/date window |268.9 /375.5 /403.2 |45 |9133 |6.65 /86.39 |
| Company plus120 rollback-only risks |279.0 /682.6 /1440.4 |45 |5146 |17.93 /110.92 |

The120 added risks rolled back: final persisted count45. Source scheduler enabled, built-in MCP disabled, GL and Email Queue empty after the benchmark. Final register tests4/4 PASS; selected changed-file checks exclude secret-like key/token patterns and private archive artifacts, with limited scope stated above. Three feature commits and this final evidence commit remain local. Protected external backups, all nine schemas and prior image/recovery evidence are retained.
