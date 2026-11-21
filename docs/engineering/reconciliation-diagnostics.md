# Read-only ledger reference diagnostics

SRS §§6, 26 and traceability module 06 motivate the existing accounting-readiness/native-GL gap. `/desk/aintrix-accounting` now provides Reconciliation Diagnostics, CSV/XLSX and a native Trial Balance drill-down. Company/period are explicit and the public API remains Administrator-only on the disposable source. No schema change, accounting policy or posting path is introduced.

Diagnostics inspect at most 1,000 native Company GL rows, their Account/Cost Center Company links and native voucher references, then compare period debit/credit. An unassigned Cost Center is informational; its policy is not invented. Currently disabled accounts are labeled for review without asserting historical posting invalidity. Empty data yields unknown balance, not success. `bank_reconciled` is null and bank/policy evaluation flags are false: reference validity and balanced entries do not establish bank reconciliation.

Funding Bench 4/4 PASS includes empty/unknown handling and role denial. Integrated browser PASS for the native Desk report, actual Trial Balance run response, CSV/XLSX structure and denied restricted/Guest diagnostic/export/Trial Balance requests.

The isolated third database's supported native Journal Entry harness now additionally runs installed ERPNext Trial Balance. Independent expected expense values matched **opening 5 + debit 100.10 − credit 20.05 = closing 85.05**. Period reference diagnostics found four genuine GL rows and matching debit/credit **120.15** each, with no missing references. An in-memory malformed-reference negative test created no invalid GL rows. Actual postings rolled back; zero GL/submitted Journal Entries/Email Queue remained. This is native nonzero integration evidence, not approval of a finance policy or full financial reconciliation.

Remaining: comprehensive bank/intercompany reconciliation, finance-reviewed imports/mapping/reversals and all accounting acceptance cases. ADR-0003/0004 and production approval remain pending. This code-only report change did not require another restore after the schema/config recovery; its synthetic browser fixtures are newer than the recorded snapshot.
