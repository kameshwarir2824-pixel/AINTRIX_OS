# Open business decisions

| Decision | Proposed reviewer | Blocks |
| --- | --- | --- |
| Legal entities, data residency, Group scope, administrator trust | Legal and governance | ADR-0002 and entity/access pilot |
| Approved chart of accounts, currencies, fiscal rules and posting/reversal rights | Finance | ADR-0003 and accounting |
| Two human designations, independence, thresholds, quorum, delegation, rejection and emergencies | Governance and Finance | ADR-0004 and funding |
| Signing requirements, signatories, retention and agreement exemptions | Legal | Agreements, signing and funding |
| Intercompany classifications, rates and consolidation perimeter/eliminations | Finance and legal | Intercompany and group reporting |
| Recovery objectives, telemetry provider and incident ownership | Operations and security | Staging and production acceptance |

All rows remain pending. Approval records must include decision owner, date, approved text, scope and linked evidence. Reviewer roles here are proposals pending assignment.

## Recovery gate classification

**PASS for Phase 1 local evaluation:** [ADR-0001](ADR-0001-technology-stack.md) records the authorized decision dated 15 November 2026. Phase 0 covers documentation, architecture and requirements reconciliation. The authorized scope resolution defers the executable funding demonstration to implementation, with the integrated MVP targeted for Phase 10. Phase 1 execution awaits a separate instruction.

**BLOCKED for respective business phases:** verify corporate identities, CINs, ownership and board structures before entity onboarding (2); privileges and delegation before access rollout (3); chart, Excel standard, submission responsibility, finance classifications, approvals for cutover and posting controls before accounting (5); budget limits before budget rollout (6); template review and retention before agreement handling (7); authorized signatories and eMudhra pricing, API access, SLA and launch scope before signing (8); thresholds, emergency authority, agreement obligations and settlement rules before live funding (9); consolidation perimeter and eliminations before publishing Group balances (10); CA/CS/legal arrangements and statutory responsibility before live compliance (14). Recovery and retention policy must be approved before production use. See SRS pp. 23–24 §29 and V2 pp. 17, 25, 37.

**PASS:** both sources located and reconciled for design review. **NOT TESTED:** package installation, app workflows, recovery and UAT.

## Project governance decision

**APPROVED by the project owner on 16 November 2026.** Development-only gates apply to Phases 2–14 and final independent security review is deferred to Phase 15. The [decision record](../engineering/phase-acceptance-policy.md#project-owner-decision) records the approving identity as supplied, evidence and limits. Pending business and ADR decisions remain prerequisites for the features they govern.
