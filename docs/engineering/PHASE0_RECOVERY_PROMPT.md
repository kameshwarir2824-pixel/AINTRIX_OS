# AINTRIX OS — PHASE 0 RECOVERY AND SOURCE RECONCILIATION

Execute Phase 0 recovery ONLY. Phase 1 must NOT begin until the explicit prerequisites are satisfied.

Repository: C:\Users\ashok\OneDrive\Desktop\AINTRIX_OS

Source documents, now available in docs/reference/:
- AINTRIX_OS_SRS_v1.2.pdf (24 pages; original business SRS)
- AINTRIX_OS_Master_Architecture_V2.pdf (37 pages; proposed engineering architecture and UX)

1. Locate and read BOTH PDFs completely, including tables and significant diagrams. Verify their page counts. State clearly which pages support every requirement mapping. Do not invent page numbers, quotes, or decisions. The SRS v1.2 governs business requirements; the V2 architecture is a proposal until approved.
2. Read existing AGENTS.md, all six .agents/skills/ documents, the 24 existing engineering documents, the Phase 0 acceptance report and all four ADRs. Preserve existing work; update files only where findings justify a change.
3. Reconcile SRS sections, V2 module inventory and existing 16-phase roadmap. Update docs/requirements/traceability-matrix.md with source PDF, page/section reference, business requirement, owning module, phase, acceptance test and unresolved questions. Identify omissions, conflicts and newly introduced requirements separately.
4. Fix contradictory funding-state names (including REVIEWED versus FINANCE_REVIEWED, PENDING versus AUTHORITY_PENDING) and evaluate the proposed POSTED state. Keep approval, contract execution, actual bank movement, general-ledger posting and reconciliation distinct. Do NOT finalize transaction or policy states contrary to the SRS without explicitly noting a proposal.
5. Reassess ADR-0001: original React/Node/PostgreSQL stack versus V2 Frappe/ERPNext/Python/MariaDB approach. Record benefits, shortcomings, migration implications, licensing, current package compatibility verification and a clear decision requested from the business owner. Leave it as PENDING APPROVAL unless a real authorized user has explicitly approved it.
6. Review ADR-0002, ADR-0003 and ADR-0004; clearly mark unresolved legal entities, company scoping, privileges, chart of accounts, consolidation, approval thresholds, signatory rules and emergency handling. Do not fabricate them. Identify which block Phase 1 infrastructure work versus later business-specific implementation.
7. Preserve and validate all available skills and MCP tool audit evidence. Use Context7/documentation only where relevant; do not claim MCP tests not performed. Do not access production data, perform real transfers, deploy, push or install new applications in this phase.
8. Update docs/engineering/phase-0-acceptance.md and docs/decisions/open-business-decisions.md with precise PASS / BLOCKED / NOT TESTED statuses. Run appropriate documentation links, metadata, traceability consistency, whitespace and Git checks.

STOP after reporting:
- exact changes made
- confirmed source document page counts
- important SRS/V2 differences
- ADR-0001 proposed selection and explicit approval text requested
- unresolved blockers
- whether Phase 0 is ACCEPTED, CONDITIONALLY READY or BLOCKED (based on actual sign-offs)
- whether Phase 1 can safely begin or must wait

Do not falsely self-approve architectural/business decisions. Do not begin Phase 1.
