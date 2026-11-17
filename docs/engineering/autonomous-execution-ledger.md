# Autonomous execution ledger

## 17 November 2026

Starting checkpoint `ecc3941`. Verified 160 tracked files at entry, a clean tree, and no remotes. Docker Desktop was stopped. Starting it brought up the existing Phase 2 Compose services. Only the frontend publishes a host port, on loopback port 18087.

| Phase | Work and evidence | Status |
| --- | --- | --- |
| 0 | Existing source reconciliation and architecture foundation. | ACCEPTED |
| 1 | Existing isolated infrastructure engineering evidence. | ENGINEERING PASS |
| 2 | Expanded the [ADR-0002 owner packet](../decisions/phase-2-adr-0002-decision-request.md) with shared, separate and hybrid options and explicit approval fields. Reran the 12-case registry suite and the baseline Desk runner. Prior disposable create/edit, queued export and recovery results remain recorded in the [Phase 2 acceptance evidence](phase-2-acceptance.md). | ENGINEERING PASS. ACCEPTANCE BLOCKED. |
| 3 | Added `infra/scripts/check_phase3_session.cjs` for the existing lab's native session behavior. Verified restricted sign-in, HttpOnly session, CSRF-protected logout, invalidation and continued registry denial. | SESSION REGRESSION PASS. COMPANY ACCESS AND DELEGATION BLOCKED. |
| 4–15 | Each phase in the [roadmap](../roadmap/16-phase-roadmap.md) depends directly or transitively on Phase 3. Company-scoped integration and phase acceptance remain pending. | IMPLEMENTATION NOT STARTED. INDEPENDENT REVIEW DEFERRED TO PHASE 15. |

Implementation and owner-packet commit `726ba22`. No application, schema, authorization grant or site configuration changes were made. The first session test used GET for logout and received HTTP 403. The installed endpoint requires POST. The test now sends a CSRF-protected POST and exits zero.

Commands executed from the repository root. Set `AINTRIX_PHASE2_SECRET_DIR` to the private lab credential directory and `NODE_PATH` to the local Playwright package directory before running the Node checks.

```powershell
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2.localhost run-tests --doctype "Aintrix Entity Profile"
node infra/scripts/check_phase2_desk.cjs
node infra/scripts/check_phase3_session.cjs
node --check infra/scripts/check_phase3_session.cjs
git diff --cached --check
```

Next execution step after an authorized ADR-0002 disposition. Record the approved topology and trust boundaries, obtain company-grant and revocation rules, and implement one synthetic grant-and-revoke slice using native Frappe identities and ERPNext Company links. Test denial after revocation across REST, search, private files, exports and jobs before extending grants to more resources. Delegation and financial approvals also require the applicable authority and policy decisions in the [open decisions register](../decisions/open-business-decisions.md). Production promotion remains NO-GO.

## Recovery implementation checkpoint

Commit `2a335e9` adds two standard DocTypes and two Playwright runners. Both prototypes are limited to the Administrator of the disposable site and use its existing synthetic Company and user. Native Frappe Version records capture edits. The prototypes have no application role grants.

| Phase and requirements | Implemented and tested | Remaining |
| --- | --- | --- |
| 3, delegation of authority, SRS §19 and V2 p. 20 | `Aintrix Access Proposal` stores Company, principal, purpose and validity dates. Desk withdrawal persists, creates history, and prevents subsequent edits. Invalid dates, REST list and detail denial, and unchanged registry denial passed. | Access-review reports, role and delegation policy models, expiry evaluation, and broader permission-surface coverage. Grant activation remains pending ADR-0002 and delegation policy approval. |
| 11, strategy and KPI, SRS §§5–6 and V2 p. 19 | `Aintrix Strategic Goal` stores Company, owner, metric, target, period and latest measurement. Playwright verified date validation, a Desk measurement edit, reload, Version timeline and denial to the named owner and Guest. | Cascading goals, scheduled updates, KPI formulas, evidence, target evaluation and dashboards. Owner and company-scoped authorization remain pending. |
| 4–10 and 12–15 | No implementation in this checkpoint. | Start the next independent module without enabling access or workflows governed by pending ADRs. |

The disposable site is available at `http://127.0.0.1:18088`. Its NGINX frontend pins `aintrix-phase2-workflow.localhost` with a database distinct from the baseline. The controllers and metadata are under `apps/aintrix_os/aintrix_os/aintrix_os/doctype/`. Source was copied into the existing backend for this check. Bench `migrate` synchronized Access Proposal and `reload-doc aintrix_os doctype aintrix_strategic_goal` synchronized Strategic Goal on the disposable site. The baseline retains its three profiles and neither new DocType. All 12 baseline Bench tests passed.

For a reproducible install after container recreation, build the app image from the commit, attach the disposable site to that backend, and run `bench --site aintrix-phase2-workflow.localhost migrate`. Keep the baseline on its own site and database. With the same private Playwright environment defined above, run `node infra/scripts/check_access_proposal.cjs` and `node infra/scripts/check_strategic_goal.cjs`. Both passed. For rollback, use the prior image and retain the disposable database as evidence. No baseline schema rollback is needed.

Next independent implementation step. Add a synthetic Agreement register linked to native Company with revision and ownership history. Establish private File behavior and test authorization before adding documents to it. Keep publishing and signing disabled pending the applicable legal and governance decisions.

## Agreement and workspace continuation

| Workstream | Implementation and evidence | Open work |
| --- | --- | --- |
| Phase 7 · SRS §§9–9.1 and §28, V2 p. 19 | `Aintrix Agreement` Desk register captures category, Company, responsible owner, counterparty, dates, renewal review, draft/archive and review state, and notes. Native Version records capture edits. Playwright verified create via an authenticated browser request, Desk edit and reopen, timeline, date validation, private upload and metadata, direct download, link search, CSV export, PDF, and Guest/restricted denial. Mobile focus was verified on the notes field. | Document revision lineage, renewal reminders, interactive upload and Agreement list search/filter coverage. Publishing and legal approval await policy. |
| Phase 3 · SRS §19, V2 p. 20 | Access Proposal has a Desk review status, server-set timestamp, immutable reviewed details, withdrawal, and Pending Review and Expired list filters. The inclusive boundary passed in Bench. Playwright verified review, withdrawal, denial of changes to reviewed data, and exclusion of expired proposals from the pending queue. | Dedicated report and scheduler. Expiry is evaluated on demand and no grant is provisioned. |
| Phase 11 · SRS §§5–6, V2 p. 19 | Strategic Goal now accepts a same-Company parent at creation, with immutable Company and parent to prevent later rewiring and cycles. Opt-in synthetic progress uses actual / positive target × 100, uncapped. Playwright verified same-Company hierarchy, cross-Company and cycle rejection, edits, history, calculated progress, and owner/Guest denial. Bench verified progress above 100%. | Periodic measurement records, KPI definitions, reporting dashboard and company-scoped roles. |
| Phase 4 | Native AINTRIX Home page links the four available registers and shows live counts and the latest update time for each. Administrator and site checks run before queries. Playwright verified API denial, matching counts, mobile and desktop reflow, keyboard navigation, and computed AURORA colors in both themes. | Workspace sidebar placement, unavailable-module indicators, and broader accessibility and search coverage. |
| Phase 12 | No Operations implementation in this checkpoint. | Confirm native Task and assignment reuse, then add the company-linked blocker/risk slice. |

Commits `cc14c5c` and `c819ae3`. Agreement DocType, the Access Proposal and Strategic Goal field changes, and the Home Page were synchronized only on the disposable database using Bench `reload-doc`, followed by full `migrate` and backend restart. Persisted Agreement notes, reviewed and withdrawn proposals, and goal progress were confirmed after restart. The Phase 2 baseline retained its three profiles, existing schema and disabled MCP. Its 12 Bench tests and Desk browser runner passed. The disposable Bench suites passed four tests after excluding unused upstream Company/User test fixture generation, which had hit a conflicting fiscal year. PDFKit and Chromium containment checks passed.

The first Agreement File guard rejected public File metadata after native Frappe had written bytes. Three synthetic files were identified by their exact fixture content and moved to the disposable site's private evidence directory. The fix checks upload requests before temporary files are written and checks the native File insertion path before writing final bytes. A retest passed for v1 and v2 public-upload refusal and Guest HTTP 404 on the corresponding public path. The disposable public files directory contained zero Agreement fixture files after retesting.

Open `http://127.0.0.1:18088/desk/aintrix-home` as the synthetic Administrator. After backend recreation, rebuild the Phase 2 app image from these commits, attach the existing disposable site and its fixed loopback frontend, and run `bench --site aintrix-phase2-workflow.localhost migrate` on that site only. Run `node infra/scripts/check_agreement.cjs`, `node infra/scripts/check_access_proposal.cjs`, `node infra/scripts/check_strategic_goal.cjs` and `node infra/scripts/check_aintrix_home.cjs` with the private Playwright environment above. With the disposable site's `allow_tests` flag enabled, run `bench --site aintrix-phase2-workflow.localhost run-tests --doctype` separately for each of the three DocTypes. Reverting the application image preserves the disposable schema and evidence. Remove the disposable frontend from service if rolling back the Agreement privacy guard.

Next implementation step. Add append-only periodic goal measurements with dates inside the goal's reporting period, then verify latest-measurement selection and dashboard consistency. ADR-0002 through ADR-0004 remain pending.

## Periodic measurements and operations wave

Starting checkpoint `98a7039`. The existing port 18088 frontend pinned the disposable site and its database name differed from the protected port 18087 database. Installed apps were Frappe 16.56.0, ERPNext 16.55.0, and AINTRIX OS 0.1.0. Before browser writes, each runner checked the authenticated Desk boot site.

| Phase and source | Verified capability | Remaining |
| --- | --- | --- |
| 11 · SRS §§5–6, V2 p. 19 | `Aintrix Goal Measurement` stores immutable event records with Company, dates, value, unit, evidence, native owner and creation timestamp. A unique event key allows one original per exact goal period and one successor per event. Corrections preserve the original and inherit target and calculation snapshots. The goal form links to entry and filtered history and shows the latest period with a comparable earlier, non-overlapping period in the same unit. Bench and Playwright passed date, Company, duplicate, immutability, correction, summary and authorization checks. | Cross-goal KPI dashboard, governed unit catalog and richer trend reporting. |
| 7 · SRS §§9–9.1, 21, V2 pp. 19–20 | `Aintrix Agreement Revision` records a chain of immutable text/PDF revisions with native author and timestamp, a unique File reference and SHA-256. Desk shows current revision and history. Playwright passed hash, concurrent successor, immutability, private downloads, search/CSV/PDF, public-upload residue and authorization checks. Agreement renewal owner, notice interval, derived due date and upcoming/overdue filters are operational. `Aintrix Renewal Reminder` recorded one event per Agreement review date in two real long-queue runs, with unchanged Email Queue. | Legal publishing and signing remain governed. Download audit reporting and broader document-type support remain open. |
| 3 · SRS §19, V2 p. 20 | `Aintrix Proposal Expiry` records expired, non-withdrawn proposals once. Native scheduled queue execution and repeat runs passed. Permission state stayed unchanged. Expired date edits are rejected, and Desk now offers Pending Review, Expired and Withdrawn filters. | Dedicated review dashboard and outcome reasons. Company grant execution remains disabled pending ADR-0002. |
| 4 | Native AINTRIX sidebar discovers the existing Home Page. Playwright clicked it and verified six live links and counts, activity, theme colors, keyboard focus, mobile reflow and unprivileged API denial. | Broader AURORA accessibility coverage and a unified workspace search. |
| 12 · SRS §§11–12, V2 p. 19 | `Aintrix Operations Issue` records synthetic risks and blockers, reusing native ERPNext Task and validating linked Task and Project Company. Bench and Playwright passed resolution notes, immutable resolved history, cross-Company rejection, mobile focus, search/CSV and denial. Home links the register. | Task and assignment dashboards, dependency workflow verification, escalation and company-scoped reports. |
| 6 · SRS §8, V2 p. 19 | `Aintrix Budget Scenario` links enabled leaf ERPNext Cost Centers and derives Company currency. Immutable scenario versions show forecast minus budget with field precision. Bench confirmed no GL Entries were added. Playwright verified versioning, variance, cross-Company rejection, Desk reopen and export denial. Home links the register. | Forecast dashboards, ledger actuals, approved budgets and governed finance integration. |

Local source commits `07fdc6b` (goal measurements), `dbd97bd` (Agreement and Access Governance), and `acafa34` (Operations, Budget and Home). Source was copied into the existing lab containers for verification. Bench `reload-doc` and full `migrate` ran only on `aintrix-phase2-workflow.localhost`; the backend and long worker were restarted as needed. Final restart checks found persisted rows in all six new DocTypes and confirmed the baseline still has exactly DMA, DMB and DMG with none of the six new DocTypes. Production-style restore was not rerun.

Reproduce with the app image built from these commits, the disposable site's existing pinned loopback frontend and private test environment from the earlier checkpoint. Run `bench --site aintrix-phase2-workflow.localhost migrate` on that site only, then execute these checks from the repository root:

```powershell
node infra/scripts/check_strategic_goal.cjs
node infra/scripts/check_agreement.cjs
node infra/scripts/check_access_proposal.cjs
node infra/scripts/check_operations_issue.cjs
node infra/scripts/check_budget_scenario.cjs
node infra/scripts/check_aintrix_home.cjs
Get-Content -Raw infra/scripts/check_proposal_expiry.py | docker exec -i -w /home/frappe/frappe-bench/sites aintrix-phase2-backend-1 /home/frappe/frappe-bench/env/bin/python -
```

Disposable Bench `run-tests --doctype` passed for Aintrix Goal Measurement, Aintrix Agreement, Aintrix Access Proposal, Aintrix Operations Issue, and Aintrix Budget Scenario. The Operations test initially reused a document with a stale in-memory timestamp after a rejected save. Reloading it before retry corrected the test. The protected baseline's 12-case Bench suite and Desk Playwright runner passed. PDFKit, Chromium containment, disabled MCP, Compose port policy and public Agreement file absence passed. The expanded privacy guard covers the new lab registers without changing the existing Entity Profile publication check.

Phases 5, 8–10 and 13–15 received no new module implementation in this wave. Next independent slice is a synthetic ERPNext-native lead and opportunity pipeline with permission-aware reporting. Keep outbound communications and commercial transactions disabled. ADR-0002, ADR-0003 and ADR-0004 remain pending. Independent review stays deferred to Phase 15. Production promotion remains NO-GO.

## Commercial, governance and command-centre continuation

Starting checkpoint `1096ab4`. Verified a clean tree, separate database identities and fixed loopback routing. All new workflows use the authenticated Administrator of `aintrix-phase2-workflow.localhost`. No additions were installed on the protected Phase 2 database.

| Phase and source | Working capability and UI | Remaining |
| --- | --- | --- |
| 3 | Existing proposals, expiry events and review queues remain available. Company-filtered pending review count and list drill-down added in Command Centre. | Dedicated review reports and lifecycle analytics. Provisioning remains approval-dependent. |
| 4 | `/desk/aintrix-home` has 16 links, including native register counts and three pages. The Home runner passed sidebar access, two themes, desktop/mobile and keyboard checks. | Unified search and broader accessibility verification. |
| 5 · SRS §7, V2 p. 19 | `/desk/aintrix-accounting` checks five native Company links, shows Account, Cost Center and active GL counts, and opens native General Ledger and Trial Balance. Bench and Playwright proved read-only behavior, Company scope and denial. | Reconciliation tooling, detailed GL analysis and governed accounting policies. |
| 6–7 | Existing Budget Scenario and Agreement workflows are linked from Command Centre, with Company-filtered counts for scenario versions and due renewals. | Actual-versus-budget ledger mapping, forecast dashboards, and legal workflow approval. |
| 8 · SRS §10, V2 pp. 19, 33 | `Aintrix Mock Signature` Desk actions verify Agreement Revision bytes, enforce request order and expiry, and record mock completion or cancellation. Same-action replay returns the same receipt. Browser denied restricted actions with a valid CSRF token. | Provider onboarding, legal authority and real signing remain disabled. |
| 9 · SRS §§7.4–7.5, V2 p. 19 | `Aintrix Funding Request` validates different Companies, positive currency amount and evidence. Desk intake stops at Ready for Review and preserves its history. Bench verified the GL count did not change. | Approval, fund movement and posting require ADR-0003 and ADR-0004. |
| 10 · SRS §4, V2 p. 19 | `/desk/aintrix-command` shows 12 Company-filtered indicators, recent activity and filtered Desk drill-downs. Browser verified count consistency, Company boundaries and 390px keyboard navigation. | Group-level access model and aggregation, financial totals, and richer panels. |
| 11–12 | Existing measurement, risk and blocker registers are linked to Company-filtered Command Centre indicators. | Cross-goal KPI portfolio, project and assignment dashboards, and mitigation matrix. |
| 13 · SRS §§13–14, V2 pp. 19–20 | `/desk/aintrix-crm` covers native Lead qualification and mapping to native Opportunity, validates Company and probability, and displays per-record weighted estimates. Native Supplier, Item and Material Request were exercised through `Aintrix Vendor Review`. Cross-Company links and duplicate reviews were rejected. Native purchase request submission was refused. | CRM assignment/follow-up reporting, quotation comparison and governed purchase approval. |
| 14 · SRS §§17–18, 20, 23, V2 p. 20 | `Aintrix Compliance Obligation`, `Aintrix Meeting Record`, `Aintrix Capacity Allocation` and `Aintrix Continuity Record` support overdue review, minutes with native Task follow-up, native Project capacity and overlap checks, and exercise history. Bench and Playwright verified history, calculations, private evidence, and denial to named participants. | Compliance reminders, detailed meeting actions, cross-project capacity reconciliation and HR workflows. |
| 15 · SRS §§22, 24–25, V2 pp. 20, 22 | Command Centre offers a deterministic local mock summary over authorized aggregate counts. `Aintrix Summary Audit` preserves the exact source counts and output. Playwright and Bench verified source consistency, immutable history, and authorization. The local 20-call Command Centre sample measured p50 146.9 ms and p95 250.8 ms. | Broader benchmarks, workload optimization, a restore rehearsal and independent review. |

Implementation commits `edd53af` (CRM and procurement), `e6ba33a` (governance and resources), `a4237fb` (mock signatures, funding and accounting) and `f4558db` (Command Centre, Home and local mock analytics). The first CRM drill-down run timed out after duplicate Company selection events replaced the focused link. Deduplicating Company selection and using the native form route fixed it. Source was copied into existing lab containers and `bench --site aintrix-phase2-workflow.localhost migrate` applied eight new DocTypes and three native Pages. Restart checks confirmed all eight DocTypes held records and the baseline still held exactly DMA, DMB and DMG without the new DocTypes. The lab had zero Email Queue, Purchase Order and GL Entry records.

Eight disposable Bench tests passed across `Aintrix Vendor Review`, `Aintrix Meeting Record`, `Aintrix Capacity Allocation`, `Aintrix Funding Request` and `Aintrix Summary Audit`. The protected baseline's 12 Bench tests, Desk runner and session invalidation runner passed. Chromium containment, PDFKit protections, disabled MCP and loopback-only publication passed. The authorization runner verified restricted and Guest denial across 12 native and custom types, including direct resources, search, synchronous export and queued-export initiation. Agreement, compliance and meeting fixtures left no public bytes. Disposable backup `20261117_114921` was created with files. Its archives contained all eight new tables and private Agreement, compliance and meeting evidence. No restore was run for this checkpoint.

To reproduce, build the app image from the commits above, reuse the pinned disposable site/frontend and run `bench --site aintrix-phase2-workflow.localhost migrate` there only. Use the private Playwright environment documented earlier, then run from the repository root:

```powershell
node infra/scripts/check_commercial_lab.cjs
node infra/scripts/check_governance_lab.cjs
node infra/scripts/check_capacity_command.cjs
node infra/scripts/check_mock_funding.cjs
node infra/scripts/check_accounting_lab.cjs
node infra/scripts/check_aintrix_home.cjs
node infra/scripts/check_wave_authorization.cjs
```

Next independent slice. Add the scoped access-review and cross-goal KPI reports using native report pages and compare their outputs against existing proposal and measurement events. Preserve the disposable volume and backup on rollback. Keep commercial, approval, real signing, transfer and posting integrations disabled. ADR-0002 through ADR-0004 remain pending. Independent review remains deferred and production promotion remains NO-GO.
