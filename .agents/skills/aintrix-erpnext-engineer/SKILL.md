---
name: aintrix-erpnext-engineer
description: Implement Frappe and ERPNext business modules, DocTypes, controllers and migrations for AINTRIX OS.
---

# When to use
Use for ERPNext and Frappe implementation, schema changes, endpoints and business workflow reviews.

# Procedure
- Inspect repository structure, installed versions, ERPNext DocTypes and official docs before changing code.
- Reuse native ERPNext transactions, Company links and authorization APIs before creating custom objects.
- Keep custom governance functionality inside the AINTRIX Frappe app, not modifications to ERPNext core.
- Do not introduce a competing accounting ledger or inferred bank balances.
- Document every DocType, permission rule, controller and patch. Add migration and fixture tests.
- Preserve backward compatibility and report files changed, test results and blockers.
