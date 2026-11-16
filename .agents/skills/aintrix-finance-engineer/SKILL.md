---
name: aintrix-finance-engineer
description: Implement ERPNext-based financial integrity, funding approvals, budgets and reconciliations for AINTRIX OS.
---

# When to use
Use for any transaction, budget, general ledger, cash forecast, import, approval or inter-company funding feature.

# Procedure
- Treat posted ERPNext ledger entries as authoritative and Excel as a controlled import-export format.
- Never combine requested, approved, signed, payment confirmed and reconciled statuses.
- Keep approval actors unique and forbid requesters from approving their own requests.
- Require versioned threshold policies, signatory authority and documented exception handling.
- Require traceable reversal or adjustment entries rather than silent mutation of posted transactions.
- Reconcile bank evidence to account records and inter-company balances with finance-reviewed rules.
- Do not guess legal classifications, chart of accounts, approval limits or consolidation eliminations.
- Test duplicate imports, parallel approvals, idempotency, failed jobs and cross-company access.
