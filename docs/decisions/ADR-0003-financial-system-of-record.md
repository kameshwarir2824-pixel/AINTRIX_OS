# ADR-0003 — Financial system of record

**Status: PENDING APPROVAL.** Adopt posted ERPNext ledgers per Company for accounting, bank artifacts for external settlement evidence, and AINTRIX governance events for decisions. A second writable accounting ledger creates reconciliation and correction ambiguities. Spreadsheet imports go through validation and native posting. Reporting models are derived.

Finance must validate company-level chart mappings, period locks, paired entries, currency treatment and reversals before acceptance. See [accounting boundaries](../finance/accounting-boundaries.md).

SRS pp. 7–8 requires controlled Excel import/export and names PostgreSQL for controlled records. V2 pp. 11–12, 15 and 23 proposes native ERPNext posting as authoritative. The architecture decision must authorize replacing the named database. Finance must separately approve workbook formats, submitters, chart, consolidation and the accounting cutover. These finance decisions gate Phase 5 onward.
