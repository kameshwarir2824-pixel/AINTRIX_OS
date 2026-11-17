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
