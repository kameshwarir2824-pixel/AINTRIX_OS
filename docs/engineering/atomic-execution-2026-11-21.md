# Atomic execution evidence — 21 November 2026

Entry `f256e49`, clean worktree. Overall engineering remains PARTIAL. ADR-0002/0003/0004, owner acceptance and independent security review remain pending. Production promotion remains NO-GO.

## Financial source validation

Added `aintrix_os.financial_import` and Accounting Inspection's **Validate Financial Source** dialog. The synthetic template has exactly eight columns: reference, company, posting_date, account, cost_center, currency, debit, credit. This is an evaluation format, not an owner-approved workbook standard.

Only disposable-site Administrator can validate a private local File attached to the selected Company. Maximum 2 MiB, 1,000 rows, one XLSX worksheet, bounded archive expansion. Formula/error cells, macro/external-link packages, malformed headers and excess columns are rejected. Native Account/Cost Center/Fiscal Year snapshots validate Company references, enabled leaf status, currency and reporting dates. Decimal amounts, within-source duplicates and row-specific errors are reported. SHA256 uses original bytes. Authorized CSV/XLSX templates and error exports reuse formula-safe downloads.

INVALID and VALIDATED_ONLY results always contain approved=false, posted=false, posting_enabled=false and native_accounting_validation_executed=false. No accounting document, Data Import or GL Entry is created. Balanced preview does not establish posting validity or bank reconciliation. No schema migration or new DocType.

Remaining imports: durable staging/history, cross-import/semantic duplicates, source-to-ledger matching, approved template/mapping policy, retry/concurrency history and native draft adapters. Parsing is not complete import staging.

Executed `bench --site aintrix-phase2-workflow.localhost run-tests --module aintrix_os.test_financial_import`: **5/5 PASS**. Initial negative fixture used a nonexistent Company; corrected to an existing different Company and reran. Tests cover CSV/XLSX equivalence, decimal totals, duplicates, invalid rows/amounts/dates, period/currency compatibility, formulas, extra worksheets, private/public/wrong-Company sources, Guest/restricted denial and unchanged accounting counts.

Executed `node infra/scripts/check_financial_import.cjs`: **PASS** on 18088. Exact byte checksum, duplicate/error preview, CSV/XLSX errors/templates, actual dialog workflow, private download/API denial. Four populated dialog Axe scans: 1280/320 widths × light/dark, plus reflow, forward Tab containment and Escape. Fixed confirmed accessible-name and Tab-escape defects. No universal accessibility or assistive-technology certification. Initial runner errors (Axe selector/context) were corrected without suppressing rules.

Protected baseline Entity Profile Bench **12/12 PASS** after image recreation; no migration.

## Requirements expansion

`infra/scripts/expand_atomic_requirements.py` reads both original PDFs and the completion request. `docs/requirements/atomic-completion-2026-11-21.json` retains previous audit and PDF SHA256s. There are 729 source-clause inventory rows and 280 requested behavior rows, each with evidence fields and an explicit unverified-ID inventory.

This remains a decomposition checkpoint. Compound clauses, V2 normative applicability, individual implementation/test mappings and per-action approval classification need review. Source clauses are not atomic acceptance tests. Conservative unverified status does not imply every underlying feature is absent. Original 50-row audit remains unchanged. No product completion percentage is established.

## Migration, recovery and continuation

Code-only; no migration. Existing archives/volumes retained. Browser sources are deleted after runs and Bench database fixtures roll back; native file insertion may leave synthetic filesystem artifacts after transaction rollback. No new restore executed for this milestone. Prior recovery evidence remains historical, and removed original archive bytes remain unavailable.

Rollback: build the preceding revision in an isolated checkout/image, preserve current sites and validate against a distinct recovery site. Never overwrite active or protected databases.

Continue durable import staging/history, source-to-ledger diagnostics, budget/KPI/calendar/commercial/governance/security work. Matrix rows with source_review_complete=false or classification_review_required=true need individual review; these flags never authorize governed activation. No continued background execution after the session.
