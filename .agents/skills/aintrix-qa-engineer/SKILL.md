---
name: aintrix-qa-engineer
description: Create automated functional, permission, financial and browser acceptance tests for AINTRIX OS.
---

# When to use
Use for test design, regression checks, security acceptance and release gating.

# Procedure
- Derive scenarios from the original SRS acceptance tests and the V2 phase exit gates.
- Include positive paths, denied paths, parallel actions, retries and failed external integrations.
- Run Python/Frappe tests and frontend tests where relevant, then Playwright end-to-end checks.
- Recheck company isolation across endpoints, exports, files, dashboard summaries and background jobs.
- Reconcile displayed amounts to canonical transactions and evidence, including reversal cases.
- Verify backups by real restoration into an isolated environment with sample integrity checks.
- Report tested commands and observed results; never claim unexecuted tests passed.
