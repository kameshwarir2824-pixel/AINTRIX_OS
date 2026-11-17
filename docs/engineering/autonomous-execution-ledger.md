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
