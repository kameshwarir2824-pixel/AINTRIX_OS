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
