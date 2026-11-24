# UI controls, API and workflow audit — 24 November 2026

Scope: disposable synthetic site `aintrix-phase2-workflow.localhost`, served through the dedicated AURORA containers on loopback port 18088. Protected 18087 services and DMA/DMB/DMG are outside mutation scope. Existing unrelated worktree edits are excluded.

Sources and authority

Read AGENTS.md, the tool/skill audit, AURORA contract/tokens, module boundaries, integration contracts, company-isolation architecture, pending ADR-0002 and the prior redesign evidence. Applied the six local AINTRIX specialist skills (frontend, QA, ERPNext, security, finance, DevOps), systematic debugging, enterprise architecture and verification-before-completion guidance. Existing approved Frappe/ERPNext extension points and native lifecycle APIs remain in use. No framework, financial policy, authority threshold or legal execution change is introduced.

Confirmed defects and changes

1. Profile expansion resized the fixed header and covered page actions. Its panel now overlays below a stable header and closes on outside click/Escape.
2. Desktop sidebar expansion set background content inert, retained the wrong expanded state, and focused a hidden mobile control. Desktop expansion and mobile modal behavior are now separate.
3. Changing from a mobile drawer to desktop left content inert. Breakpoint changes now release the drawer state and restore usable focus.
4. Administration record routes had no active navigation label. Advanced routes now identify and expand their active section.
5. Accounting actions extended past the viewport despite a false document-overflow result. Action containers wrap within their column. Accounting now has a primary Inspect GL action and Sources, Reports and Export menus; duplicate initial empty guides were removed.
6. Five populated reports retained old company results after Company changes. Shared filter invalidation clears old results and invalidates outstanding response sequences. Repeated identical control events are coalesced so they cannot cancel a valid fresh report. Related procurement request/organization department selections reset with Company scope. Rejected proposals are included in the existing access-state filter.
7. Native Lead workflows dropped the AINTRIX shell. A restricted native-route allowlist retains the shell only when entered from AINTRIX; visiting the launcher or unrelated native screens clears the workflow context. This is a presentation preference, never an authorization grant.
8. CRM incomplete date edits sent invalid requests. Both dates are validated before querying; context-load failures receive a visible error. Its summary identifies company, period and fetch time.
9. File duplicate/history queries mixed `txn:` transaction evidence with actual staged private-file validations. The existing transaction namespace is now shared as a constant and excluded from file-validation reads. Missing or mismatched private files on genuine staged validations still deny access. No records, accounting entries or schema are migrated.
10. The expired-proposal browser check depended on another runner's data. It now owns an expired synthetic proposal. Governance readiness likewise owns its fixtures. The budget runner appends a revision to its categorized fixture instead of attempting a duplicate immutable initial scenario.
11. Two table-presence tests accidentally imported ERPNext Company accounting fixtures and failed on the lab fiscal year. Unneeded fixture dependencies are excluded. Twelve legacy registry tests explicitly require the protected baseline seed and are explicitly skipped on the workflow site; they are not counted as passes.
12. The existing access-governance test cleanup deleted every proposal, expiry and delegation record, committing those deletes. The broad audit run exercised that cleanup before it was identified. It is replaced with per-test savepoint rollback. A retained evidence sentinel verifies preservation. Earlier retained archives already showed empty access tables; no history has been invented or restored over the source. Existing archives are retained unchanged.

13. Search results could disappear on field blur after shared invalidation. Search now retains its own debounce/sequence lifecycle and clears immediately on scope changes; the blur regression passed.

Validation and coverage

- Initial control regressions reproduced all five shell failures. The fixed runner passes those interactions plus a geometry inventory of 11 pages × 5 widths (55 views), including button bounds rather than document width alone.
- Real-response delay tests pass for Operations, Budget, Access Review, KPIs and Organization: switching company clears records, and an old response cannot repaint the new scope.
- Native navigation checks pass for New Lead, Leads, reload persistence and independent native ERPNext navigation.
- Complete AINTRIX page matrix: 25 navigation routes, 110 page/width/theme combinations, no confirmed scoped Axe violations, page overflow or uncaught page errors. Accounting's final grouped controls were separately retested in 10 combinations and all 25 routes rechecked.
- Twenty representative existing workflow runners have passed across the audit and targeted reruns. Retained logs include initial failures; a rollup records the passing execution for each runner. Tests cover finance, authority, signing, agreements, funding, CRM/procurement, operations, enterprise governance, organization/capacity, KPIs, integrated reports, private-file imports, counterparty scope and background exports. This does not mean every possible path or arbitrary record has been exhaustively tested.
- Financial import regression: 14 passed, including transaction namespace separation and continued missing-file denial. Access governance regression: 19 passed, including evidence preservation.
- Full-suite final execution: 231 discovered tests, 219 passed and 12 explicitly skipped baseline-only cases. Six-table hash comparison verified all 103 pre-existing evidence rows unchanged (7 proposals, 3 expiry events, 27 financial imports, 55 agreement revisions and 11 summary audits; no pre-existing delegation rows). Snapshot hashes and final test log are retained privately.
- Real queued expiry, renewal and compliance checks passed on repeated execution with no duplicates, permission changes or outbound mail.
- The final grouped Accounting controls passed the integrated-report, financial-import and import-completion browser runners again.
- A source inventory lists 216 decorated handlers across 41 files. It is an inventory, not 216 claimed runtime endpoint passes.
- Retained backup manifest verification passed: 8 files, 4,669,152 bytes. No restore over an existing site. This is archive-integrity evidence, not a new disaster-recovery certification.

Evidence and reproduction

Private artifacts: `%LOCALAPPDATA%/AINTRIX/phase2/aurora-controls/` (control screenshots, controls.json, scope.json, native-navigation.json, api-inventory.json, workflow-rollup.json and dated workflow logs). Full accessibility rollup and additional desktop/mobile captures remain under the sibling aurora-evidence directory. Credentials and private artifacts are not committed.

Use the existing private browser-tools/node_modules as NODE_PATH and the private lab credential directory as AINTRIX_PHASE2_SECRET_DIR. New runners: check_aurora_controls.cjs, check_aurora_scope.cjs, check_aurora_native_navigation.cjs and check_aurora_workflows.cjs. The workflow runner accepts specific suite filenames for targeted retests and runs writes sequentially. Existing full-page accessibility and smoke runners remain available.

Build with `docker build -t aintrix-local/erpnext:aurora -f infra/docker/Dockerfile.phase2 .`; start only the candidate using `powershell -NoProfile -File infra/scripts/start_aurora_candidate.ps1`. Bench tests select only `aintrix-phase2-workflow.localhost`. No production deployment or push is authorized/performed.

Migration and recovery

No schema/data migration. File-validation query changes distinguish an existing key namespace. Existing transaction APIs keep their namespace and response contracts. Revert the scoped commit and rebuild the candidate to roll back code. Keep all retained backups and synthetic evidence. Do not run the legacy seed or restore over 18087. Test fixture fixes and explicit baseline-only skips should be retained even if presentation changes are rolled back.

Architecture and remaining acceptance

The current implementation remains an isolated Administrator-only evaluation, not approved multi-company production authorization. ADR-0002, finance-system-of-record and approval-policy decisions remain with their authorized owners. Native ERPNext accounting remains authoritative; no posting, bank transfer or legal execution is enabled. Shared use of Financial Import for two evidence families remains technical debt; this change safely distinguishes their current identities without introducing a new ledger or schema.

Manual screen-reader/assistive-technology review, arbitrary native form combinations, real provider integrations, full independent penetration/container/dependency review and responsible-owner acceptance are outside the passed automated scope. The developer-only gate does not replace Phase 15 security/release sign-off. No full accessibility certification or exhaustive full-system acceptance is claimed.

Final code build

Candidate image configuration: `sha256:9917a7cade53b4a1d0e65922f55be88d81a7b41978a46c8ba2ae5dfc26f3ceab`. Protected baseline identity/MCP checks passed again. No protected service/image recreation, database migration, push or production deployment. Final served-build smoke and Search-only accessibility retest are recorded with their private artifacts.

Served-build closeout: the final image passed Search blur retention and the launcher/Home/CRM/UI-CSV/profile-theme/drawer smoke runner, including six further scoped Axe/reflow checks. Search's final ten width/theme combinations and all 25 module routes passed on the final image. One earlier navigation sweep emitted an intermittent Frappe compiled-template error without a stack; an instrumented repeat did not reproduce it. The prior error remains in results.json.previous_errors. No speculative Frappe core patch was made; repeat occurrences should be investigated with the newly captured URL/stack instrumentation. This limits any blanket claim of error-free behavior beyond the observed final run.
