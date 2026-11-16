# Threat model

Phase 0 defensive design review. No running system was audited.

| Exposure | Proposed control | Verification |
| --- | --- | --- |
| Cross-company direct lookups, reports, files or aggregate disclosure | Central scope checks and private authorization-aware delivery | Cross-company matrix with synthetic tenants |
| Confused deputy in queue or integration | Scoped job context, restricted service identity, current-grant check and deduplication | Revoked grant and duplicate-event scenarios |
| Administrator or delegated identity acting as business approver | Independent role assignments, MFA, audited elevation, distinct human IDs | Technical administrator denied business command |
| Concurrent approvals or financial retries | Row locking, revision check, unique votes, idempotent postings | Concurrent workers and delayed duplicate callbacks |
| Replaced contracts or audit evidence | Versioned immutable evidence, digest verification, independently retained checkpoints | Modify test artifact and verify integrity alert |
| Sensitive records in telemetry or backups | Redaction, encrypted backups, least privilege, tested recovery | Log review and isolated restore |
| Future AI scope bypass | Permission-filtered reads, no transactional tools and provenance | Cross-company prompt and output access tests in Phase 15 |

Residual shared-site risk includes database/root operators able to read or alter data. Review operational trust and evidence anchoring in ADR-0002.
