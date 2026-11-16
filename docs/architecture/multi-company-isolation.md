# Multi-company isolation

Proposed shared site with per-Company enforcement. Every scoped document resolves to its owning Company via an explicit link or validated parent. Cross-company records carry both links and require action-specific grants. Shared reference data requires an explicit allowlist. Unknown scope denies access.

Combine native permissions with centrally maintained business checks. Frappe list-query conditions and document permission hooks must work together. Review reporting SQL, direct data access, background jobs, cache keys, autocomplete, counts and file delivery separately. Re-evaluate actor grants before executing queued reads or writes. Cache and invalidate by actor, scope and authorization version. Group visibility intersects assigned scope and action permissions. Technical administration uses separate accounts and audited privileged access.

Test list and direct lookups, writes with mismatched parent links, reports, exports, attachments, queued jobs and dashboard totals with two synthetic companies and a revoked grant. If native permissions and operational controls cannot meet the agreed confidentiality boundary, reopen [ADR-0002](../decisions/ADR-0002-multi-company-isolation.md) before adding shared-site modules.
