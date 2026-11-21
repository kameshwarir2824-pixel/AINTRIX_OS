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
