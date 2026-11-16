# ADR-0002 — Multi-company isolation

**Status: PENDING APPROVAL.** Shared Frappe site with central company checks and scoped query paths enables native multi-company workflows and cross-company reporting. Separate sites reduce blast radius but complicate synchronization, Group reporting and paired accounting. Shared infrastructure administrators retain operational access and require separate identities and audited controls.

Gate acceptance on negative tests for every access path, native endpoint review and business agreement on administrative trust and data residency. If contractual or legal segregation cannot be met, reconsider physical boundaries. See [isolation design](../architecture/multi-company-isolation.md).

SRS pp. 2–3 and 20 requires both named Group roles to see all ventures, venture roles to be scoped, and maintenance actors to remain separate. V2 pp. 8, 11–12 proposes a shared installation. Confirm the roster, brand/entity mappings, department/project privileges and administrator trust before Phases 2–3. Phase 1 may evaluate this topology with synthetic entities after the stack gate clears.
