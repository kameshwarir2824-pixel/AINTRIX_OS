# Phase 2 requirements and acceptance

The project owner approved the development-only phase gates on 16 November 2026. The policy records the owner's self-identified authority and the approval message. It records no personal name or signature. SRS v1.2 remains authoritative. ADR-0001 approves the Phase 1 evaluation stack. ADR-0002 through ADR-0004 remain pending.

| Requirement and source | Implementation or decision | Acceptance evidence needed |
| --- | --- | --- |
| Separate incorporated entities from brands, products and departments (SRS §2.1) | ERPNext Company remains canonical. A one-to-one technical profile stores registry facts. Model internal units only after agreeing the native mapping. | Two distinct Companies, duplicate profile denial, and no Company created for the demo operational unit. |
| Corporate profiles and statutory identifiers (SRS §2.1 and §29) | Optional registered name and registration reference preserve unknown facts. Real entity roster, legal names, CINs and incorporation status require verification. | Validate onboarding evidence, field formats for approved jurisdictions, and unique Company/profile mapping. |
| Company lifecycle and validated links (engineering roadmap Phase 2) | A registry-only inactive flag and immutable identifiers. Retain records and use Frappe change tracking. | Verify tracked updates, deletion denial, stable references and eligibility rules after lifecycle policy approval. |
| Reporting hierarchy (roadmap Phase 2, V2 pp. 8, 11–12) | Use native Company hierarchy subject to approved entity mapping. Corporate control, ownership and consolidation remain separate decisions. | Verify valid parents, cycle denial, traceable moves and absence of unintended accounting changes. |
| Group-wide visibility and venture isolation (SRS §§3, 24, 28) | Profile declares no ordinary-user permissions. Synthetic technical evaluation only. ADR-0002 still needs decisions on scope, administrator trust, residency and deployment topology. | Exercise read and write permissions via Desk, REST, direct routes, links, export, reports, PDF, files and jobs before enabling access. |
| Entity-specific directors, signatories, accounts, agreements and compliance (SRS §2.1) | Governed by later phase scopes and pending ownership, signatory, finance and compliance decisions. | Verify stable Company linkage when the respective modules are approved. |
| Registry UI and history (engineering roadmap Phase 2) | Native DocType metadata supplies form/list definitions and change tracking. Dedicated Desk navigation and browser validation are pending. | Browser creation/edit, hierarchy, filters, authorization and accessibility checks. |
| Development gate (approved phase acceptance policy) | Preserve Phase 1 environments, controls and evidence. | Fresh install, repeat migration, restart, backup/restore, security and functional regressions. |

## Technical field dictionary

| Field | Purpose and constraint |
| --- | --- |
| Company | Required unique native Company link, immutable after creation. |
| Entity Code | Unique technical identifier and document name, immutable after creation. |
| Registered Name | Optional recorded legal name. |
| Registration Reference | Optional text for a recorded registration reference. |
| Inactive Registry Profile | Technical flag for the profile only. Company lifecycle and transaction eligibility remain governed separately. |

The DocType uses native creation and modification metadata and Version tracking. It adds no fields to Company and posts no ledger entries. No registry grants or lifecycle migration for existing Companies are installed. The schema must be tested on an isolated site before use. Preserve existing Phase 1 sites and restore the isolated site's own pre-migration backup if migration rollback becomes necessary.


## Isolated development environment

The Compose project is **aintrix-phase2**, with separate site, database and queue volumes. Its frontend is available at http://127.0.0.1:18087. The Dockerfile inherits the Phase 1 PDFKit image inspected at sha256:8f5d306746fa9e6e6c7f24a45cd99531400d2769c4e1269763889d4865d81430. The baseline contains Frappe 16.56.0, ERPNext 16.55.0, Bench 5.31.1 and uv 0.13.5. Phase 1 containers and volumes were preserved.

From a PowerShell session at the repository root:

```powershell
$env:AINTRIX_PHASE2_DB_SECRET_FILE = "$env:LOCALAPPDATA/AINTRIX/phase2/db-root"
$env:AINTRIX_DB_SECRET_FILE = $env:AINTRIX_PHASE2_DB_SECRET_FILE
python infra/scripts/init_secrets.py
docker compose -f infra/docker/compose.yaml -f infra/docker/compose.phase2.yaml up -d --build
docker exec -it aintrix-phase2-backend-1 bench new-site aintrix-phase2.localhost --db-host db --mariadb-user-host-login-scope '%' --install-app erpnext --install-app aintrix_os
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2.localhost migrate
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2.localhost execute aintrix_os.phase2_demo.seed
```

Run new-site only for a fresh site. Supply generated secrets privately. Stop with the same Compose files and the stop subcommand. Restart with up -d. Preserve the named volumes. For rollback, stop the Phase 2 project and recover into a separate site from the recorded backup with the corresponding image. Restore database and both archives and preserve the original site configuration privately for recovery metadata. Keep the destination site's independent database credentials.

## Registry and hierarchy

The native ERPNext Company tree holds Demo Group as a group node and Demo Venture Alpha and Beta as its non-group children. Their profile codes are DMG, DMA and DMB. Demo Operational Unit is a Department linked to Alpha. ERPNext Company creation uses the native defaults for this lab, including chart, warehouse, cost center and department setup. The fixture creates the native Transit warehouse type when absent, which the setup wizard would normally seed. No ownership or consolidation policy is encoded.

The registry uses native Desk List and Form, with a Company Hierarchy button for Administrator. The native Company form adds a filtered registry link for Administrator. The inactive description limits the flag to the registry profile. The shared AURORA token file was preserved. Applying and checking the token styles in Desk and adding a dedicated module shortcut remain outstanding.

| Actor | Lab grant | Evidence |
| --- | --- | --- |
| Administrator | Native Desk and registry CRUD subject to controller validation and deletion denial | Authenticated REST registry list returned three synthetic profiles. |
| Guest | No Company or profile access | Both REST list requests returned 403. Playwright redirected the direct profile route to login. |
| Synthetic restricted Desk user | No Company read or profile read/create/write grant | Bench permission checks passed. |
| System Manager, Group Authority, venture roles and workers | No new registry grants or custom endpoint | Role and channel-specific runtime coverage remains outstanding. |

## Verification and recovery

| Check | Command or observed evidence |
| --- | --- |
| Site and app installation | Bench new-site installed Frappe. App installation was interrupted by a rebuild. ERPNext registered after the retry and aintrix_os installed successfully. |
| Repeat migration | Two successful bench --site aintrix-phase2.localhost migrate runs. |
| Synthetic data | bench --site aintrix-phase2.localhost execute aintrix_os.phase2_demo.seed succeeded twice. |
| Automated integration | bench --site aintrix-phase2.localhost run-tests --doctype "Aintrix Entity Profile" passed 9 tests. Covers duplicate database identities, invalid codes and links, immutable Company, deletion denial, change history, inactive profile, invalid parent type, idempotent hierarchy and two permission contexts. |
| Browser | Playwright opened login and verified direct profile guest redirect. Administrator workflow and restricted-user browser checks remain open. |
| Containment | Existing check_pdf_options.py and check_chromium_containment.py passed on the Phase 2 backend. Frontend bound only to 127.0.0.1:18087 and DB and queue worker had no published ports. |
| Backup and restore | bench backup --with-files produced timestamp 20261116_151356. Bench restore imported the database and both file archives into aintrix-phase2-restore.localhost. list-apps reported all three apps. Bench queries confirmed Alpha and Beta profile links and Alpha's parent. Archive contents and restored configuration were not independently compared. |

## Open controls and decision

The interim lab grant depends on the isolated Administrator identity and native Frappe permission enforcement. There are no new whitelisted endpoints. Company cycle and self-parent checks, authenticated browser checks, scoped roles, search, export, attachment, print, report and worker access coverage remain open. Finish those checks before engineering acceptance. Preserve the existing Phase 1 vulnerability register and deferred reviewer dispositions.

Request the Legal and Governance owners to approve ADR-0002's shared-site or separate-site boundary, data residency and administrator trust model, the verified entity and brand/unit mapping, the company assignments and provisioning authority for the two Group identities and venture staff, and the rules for granting and revoking that access. This is required before accepting organizational access and real entity onboarding.

Phase 2 engineering and development acceptance remain BLOCKED. Final independent security review remains DEFERRED to Phase 15. Production promotion remains NO-GO.

After the image rebuild and container recreation, both sites reported three profiles. The restored Alpha parent remained Demo Group. The live ping and disabled MCP setting were checked after recreation.

## Final verification update

The nine existing integration tests and two new rollback-safe hierarchy tests passed in one Bench run. The new checks exercised native Company self-parent rejection, a two-node cycle, and valid parent reassignment while retaining the profile association. The original parent and the three profiles were confirmed after the run. The added tests are in test_aintrix_entity_profile.py. Changed governance evidence is recorded in [the ADR-0002 decision request](../decisions/phase-2-adr-0002-decision-request.md).

Local Playwright with Chrome authenticated through the native login API. The registry list, profile detail and Company tree routes all redirected to the native ERPNext setup wizard on the active lab site. Authenticated Desk acceptance is **BLOCKED** pending successful synthetic onboarding and workflow retest. Prior guest Playwright and REST results remain valid for the tested scope. Full permission surface coverage and a fresh recovery comparison with attachment hashes remain **NOT TESTED**. Phase 2 engineering, security controls and development acceptance remain **BLOCKED**.

## Setup recovery and verification update

The redirect was server-side. ERPNext was marked initialized, while Frappe setup was incomplete. On 16 November 2026, after checkpoint 20261116_163038, the native setup workflow returned status ok and frappe.is_setup_complete() returned true. The command was:

```powershell
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2.localhost execute "frappe.desk.page.setup_wizard.setup_wizard.setup_complete(dict(country='India',language='English',timezone='Asia/Kolkata',currency='INR',enable_telemetry=0))"
```

The wizard completed the remaining initialization without forcing flags or creating duplicate demo companies. The Company tree also shows unrelated synthetic ERPNext test records from previous testing. Existing records were preserved.

| Verification | Result and evidence |
| --- | --- |
| Registry and hierarchy | PASS. Bench run-tests --doctype "Aintrix Entity Profile" passed all 11 tests after setup. |
| Authenticated Desk routing | PASS. Local Playwright with Chrome verified registry list, DMA detail, and native Company tree. The routes opened after backend restart. The run reported no page exceptions. |
| Additional Desk workflows | NOT TESTED. Browser creation, editing, search, filters, navigation buttons, module shortcut, and AURORA accessibility checks remain open. |
| REST and direct routes | PASS for tested routes. Administrator could read DMA. The restricted synthetic Desk user received 403 for profile list, profile detail, and Company detail, and the direct Desk URL did not render profile fields. Earlier Guest REST and route checks remain recorded. |
| Private attachments | PASS. Administrator read the linked synthetic fixture, and Guest and the restricted user received 403. The test resolves the managed File URL through authenticated metadata. |
| Other permission surfaces | NOT TESTED. Search, link lookup, reports, exports, print/PDF access, and background-job coverage remain open. The app declares no custom whitelisted registry methods. |
| Repeat migrations | PASS on prior evidence. No schema changes in this recovery. |
| Fresh restore | PASS. Checkpoint 20261116_163445 restored into aintrix-phase2-recovery.localhost. The comparison passed again after restarting the shared backend. It matched three profiles, codes and links, inactive flags, registration fields, native hierarchy, Demo Department, one history row, linked File metadata, and two file SHA-256 hashes. Unique indexes and setup status were checked. The destination retained an operational independent credential and disabled built-in MCP. |
| Phase 1 protections | PASS for Chromium denial, PDFKit allowlist, MCP disabled, private-file denial, and loopback/unpublished database and queue ports. |

Run the repeatable Playwright check with node infra/scripts/check_phase2_desk.cjs, setting AINTRIX_PHASE2_SECRET_DIR to the private lab directory and NODE_PATH to the local Playwright install. The directory holds generated admin and restricted-user secrets. To rerun the restore comparison, pipe infra/scripts/check_phase2_recovery.py to the backend virtualenv Python with Docker working directory /home/frappe/frappe-bench/sites. These scripts are lab checks and use only loopback or the named synthetic sites. Screenshot evidence was saved under the private lab directory as phase2-desk-1.png through phase2-desk-3.png. No Phase 1 site was changed. For rollback use the pre-wizard checkpoint with the separate-site procedure above.

The setup-wizard routing blocker is resolved. The remaining Desk workflow and permission checks block lab engineering and development acceptance. ADR-0002 remains pending, final independent security review remains deferred, and production promotion remains NO-GO.

## Final UI and permission verification

The existing eleven Bench tests passed using bench --site aintrix-phase2.localhost run-tests --doctype "Aintrix Entity Profile". The existing recovery evidence remains applicable. No schema, attachment implementation, dependency, or site configuration changed.

The local Playwright and Chrome run of infra/scripts/check_phase2_desk.cjs extended the existing Administrator, Guest and restricted Desk coverage:

| Surface | Expected | Observed |
| --- | --- | --- |
| Registry and Company autocomplete | Administrator finds the synthetic record. Guest and restricted users receive denial or no rows. | PASS for both DocTypes. |
| Native report view | Administrator receives registry rows. Guest and restricted users are denied. | PASS. |
| Native registry PDF | Administrator receives a PDF. Guest and restricted users are denied. | FAIL for Administrator. The API returned HTTP 500 and the OSError indicated wkhtmltopdf ConnectionRefusedError. PASS for both denial checks. |
| Registry list, direct record and private file | Administrator allowed. Restricted users denied on tested routes. | Existing assertions continued to pass. |
| Public attachment metadata, exports and standard background export paths | Enforce the applicable native grants. | NOT TESTED. No custom report, export, job, or whitelisted registry method exists. |

The only modified code is infra/scripts/check_phase2_desk.cjs. Browser acceptance remains blocked by unfinished interactive workflows and AURORA verification. Permission acceptance remains blocked by unfinished paths and the authorized PDF rendering failure. The lab remains at http://127.0.0.1:18087. Start, stop and recovery commands above remain applicable. ADR-0002 remains pending and the existing owner decision request remains current.

## Engineering closeout update

The native document PDF HTTP 500 was reproduced against wkhtmltopdf 0.12.6.1. The print view supplies relative CSS and JavaScript asset paths. The backend could not connect to the browser loopback origin on port 18087, but the stylesheet and ping were reachable through frontend:8080. The queue container could also reach that frontend. Added the lab-only request origin hook in apps/aintrix_os/aintrix_os/lab_pdf.py and registered it in hooks.py. The Phase 2 Compose project was rebuilt and recreated. No schema or stored configuration changed.

| Check | Result |
| --- | --- |
| Registry and hierarchy | PASS. All 11 Bench tests passed after application recreation. The live registry still contained DMA, DMB, and DMG. |
| Administrator document PDF | PASS. Playwright authenticated through the loopback URL and verified HTTP 200 and PDF signature. Guest and restricted sessions were denied. |
| Worker-side rendering | PASS for a direct Python render in the short queue container using the internal frontend origin. Enqueue authorization and job results remain untested. |
| Relevant Phase 1 controls | PASS. check_pdf_options.py and check_chromium_containment.py passed, native MCP remained disabled, direct private-file checks passed, and only the loopback frontend published a port. |
| Migration, persistence and recovery | PASS on existing evidence. The request-only change did not affect schema, persisted settings or attachments. |
| Desk and permission acceptance | BLOCKED. Interactive create/edit, status filtering, search and shortcut coverage, AURORA checks, and export, public attachment metadata and standard background job checks remain incomplete. |

The authenticated renderer regression is in infra/scripts/check_phase2_desk.cjs. [PDF diagnosis and rollback](../operations/troubleshooting.md#phase-2-document-pdf-routing). Engineering and development acceptance remain blocked. ADR-0002 is pending. Final independent review remains deferred and production promotion remains NO-GO.

## UI and authorization evidence update

Ran node infra/scripts/check_phase2_desk.cjs using local Playwright and Chrome with the private lab credentials directory. The script now checks native report export and File metadata, captures the synthetic profile at desktop and mobile widths, and confirms keyboard activation of Company Hierarchy. The script and documentation changed. Application code, permissions, site settings, and persisted fixtures were untouched, so the prior Bench, migration, restore and containment evidence remains applicable.

| Surface | Result |
| --- | --- |
| Native report CSV and XLSX | PASS. Administrator received CSV containing the synthetic profile code and a ZIP-based workbook. Restricted user and Guest were denied both direct requests. |
| Private File list and linkage | PASS. Administrator resolved the linked private fixture. Restricted user and Guest received denial or no File rows from the same profile-scoped query. Content checks passed again. |
| Native Data Export tool, public File metadata and standard background export lifecycle | NOT TESTED. Framework source shows the native report exporter has a queue branch and Frappe restores the submitting identity in the worker. Runtime initiation, parameter enforcement, status and result disclosure remain open. |
| Desk | PASS for list, detail, Company-to-profile, hierarchy, and desktop keyboard focus and activation. Creation and editing on a disposable site, interactive search and status filters, profile-to-Company, module shortcut and browser change history remain open. |
| AURORA | BLOCKED. The custom action uses the native Desk button. Chrome reported rgb(23, 23, 23) on rgb(243, 243, 243), with the AURORA accent property absent. Registration Reference was visible at 1280 px and 390 px. The toolbar button had no visible width at 390 px. Dark mode, mobile action access, focus styling and validation error readability remain unverified. |

Screenshots phase2-profile-1280.png and phase2-profile-390.png are in the private lab evidence directory. Removing the test additions rolls back the harness change. The lab remains engineering BLOCKED, with ADR-0002 pending independently.

## Registry actions and AURORA integration

The profile form now renders a labeled in-form navigation region with Linked Company and Company Hierarchy buttons. The region wraps and keeps 44 px minimum action targets. The existing Company-to-profile shortcut remains available. The Desk hook loads registry.css, and the Phase 2 image derives registry-tokens.css from the shared frontend tokens with selectors scoped to the registry navigation region. Native Desk areas retain their existing styling.

Changed implementation files are the Entity Profile standard JS, app hooks, public/css/registry.css, Dockerfile.phase2 and .dockerignore. The regression harness is infra/scripts/check_phase2_desk.cjs. Rebuild the existing Phase 2 Compose project and clear the site cache to deploy or roll back. For rollback, revert these frontend changes and rebuild the app services while preserving the named volumes. No schema, stored configuration or attachment handling changed.

| Area | Evidence |
| --- | --- |
| Mobile and desktop navigation | PASS for the custom actions. Playwright verified both Company navigation directions, opened the hierarchy at 390 px, and focused and activated the hierarchy action by keyboard at 1280 px. |
| Scoped AURORA colors | PASS for all eight computed tokens and measured light/dark panel surfaces and text. Both widths showed dark text on the approved accent and a visible 44 px target. Native form theme/accessibility as a whole is outside this measurement. |
| Frappe Data Export | PASS for the native tool API in CSV and Excel. Administrator received a filtered export and both restricted user and Guest were denied. Full export form interaction and queued artifacts remain open. |
| Regressions | PASS for all 11 Bench tests, native report exports, restricted reads, autocomplete, private File metadata and content, PDF generation and denial, renderer containment and option checks, MCP disabled, and loopback/network publication checks. |
| Remaining | BLOCKED. Browser create/edit and validation on a disposable site, history, search and inactive filter interactions, and shortcut checks remain incomplete. Public File metadata and native queued export lifecycle remain unverified. |

Commands were node infra/scripts/check_phase2_desk.cjs with local Playwright and Chrome, bench --site aintrix-phase2.localhost run-tests --doctype "Aintrix Entity Profile", and the existing renderer-policy scripts. The desktop and mobile screenshots were refreshed in the private lab evidence directory. Existing migration and recovery evidence remains applicable. The lab and development acceptance remain BLOCKED and ADR-0002 remains pending.

## Registry attachment authorization update

Frappe permits reads of public File metadata before checking the attached record. The lab had zero public File records linked to registry profiles. The AINTRIX File before_validate hook now rejects publishing or saving a public File linked to an Entity Profile. It leaves general public files unchanged and keeps the existing native parent authorization. The change is in registry_files.py and hooks.py. Roll back by reverting those files, rebuilding only the Phase 2 application image and clearing the lab cache.

The Bench registry suite passed all 12 tests, including a new test that attempts to publish the private fixture and checks its URL and privacy flag. Playwright exercised the native File update with an Administrator CSRF token and verified the policy error, direct File denial for Guest and the restricted user, and existing private content and list denial. The updated full browser script passed. The recovery comparison still matched all three profiles, related Companies and Department, one history record and two attachment hashes. No attachment content or schema changed.

Installed Data Export calls DataExporter.build_response directly and returns the CSV or XLSX in the response. No queue is used by that tool. Queued lifecycle is NOT APPLICABLE to Data Export and to custom registry code. The distinct native Report Builder has an optional background branch and its runtime lifecycle remains open.

The remaining browser create/edit, search/filter, module shortcut and change-history exercises remain incomplete. Existing Bench coverage for validation and history does not establish browser acceptance. Lab engineering and development acceptance remain BLOCKED. ADR-0002 remains PENDING.

## Remaining workflow verification

Playwright clicked the AINTRIX sidebar Entity Profile shortcut, searched by ID, toggled and cleared the inactive filter, opened the existing recovery-sample Version in the form timeline, and reconfirmed the Company filter supplied by Company-to-registry navigation. The authenticated Playwright request context attempted invalid creation and both immutable-field updates. The controller rejected all three with the expected validation messages and DMA remained unchanged. Company navigation and mobile and keyboard hierarchy actions passed again. The 12-test Bench regression and the full Playwright runner exited zero.

Changed infra/scripts/check_phase2_desk.cjs and these records only. Revert the new test assertions to roll back. No migration, attachment rewrite or restore was required. Browser screenshots remain in the private lab directory.

Positive create and edit in Desk remain BLOCKED. No disposable browser-routed site was used. The current frontend pins requests to the baseline site and the registry controller intentionally disallows deletion. The existing baseline was not used for successful profile creation or editing.

Native Report Builder background export remains BLOCKED. Installed reportview.py enqueues before the worker performs the export, and desk/utils.py creates a private File and sends a download link by email. Runtime job initiation, status, and artifact tests remain incomplete. This result is separate from the tested synchronous Data Export and Report Builder downloads. Phase 2 engineering and development acceptance remain blocked and ADR-0002 remains pending.

## Isolated workflow and background export closeout

The Phase 2 synthetic lab **passes the engineering checks**. Phase 2 acceptance remains **BLOCKED** pending ADR-0002 and authorized owner review. Organizational provisioning and real entity onboarding remain outside the lab grant.

| Check | Observed result |
| --- | --- |
| Disposable site isolation | A fresh site, `aintrix-phase2-workflow.localhost`, used a database name distinct from the baseline. A separate NGINX frontend published only `127.0.0.1:18088` and pinned the Frappe site header. Playwright confirmed the Desk boot site and an empty registry before creating records. |
| Desk create and edit | Playwright saved a synthetic Company and linked profile in Desk, rejected an invalid identifier, reopened the profile, saved and reopened a registered-name edit, and verified the change in the timeline. Requests through the authenticated browser context rejected both immutable-field changes and a read confirmed the original identifiers. |
| Queue initiation | On the installed native path, the restricted user received HTTP 200 and a long-queue job was created before the worker denied it. The AINTRIX override now checks registry read and export permission before enqueue. The restricted user and Guest received HTTP 403 and the job list stayed unchanged. Administrator received the queue confirmation. |
| Queue and file | The long worker finished the Administrator job. The authorized CSV contained the selected synthetic profile and excluded a second fixture. The result was an Administrator-owned private File. Administrator read the finished job and downloaded the result. Restricted and Guest sessions were denied the job list and direct status, File metadata, and download. |
| Mail isolation | The disposable site's `mute_emails` flag was verified through Frappe. Its Email Queue stayed empty after the positive and negative requests. The private artifact URL used by native notification was exercised directly. |
| Baseline regressions | All 12 Bench tests and the existing Playwright Desk runner passed after the rebuild. PDFKit option protection, Chromium launch denial, Compose loopback publication, and the disabled built-in MCP state passed. The baseline registry still contained exactly DMA, DMB and DMG. |

The workflow runners are `infra/scripts/check_phase2_workflow.cjs` and `infra/scripts/check_phase2_background_export.cjs`. Use local Playwright and Chrome with `NODE_PATH` pointing to the Playwright install and `AINTRIX_PHASE2_SECRET_DIR` pointing to the private lab directory. The workflow expects an empty registry on the disposable site and a locally generated `workflow-admin` credential. The export check expects the saved WTV profile, an excluded WSC fixture, the restricted synthetic Desk user, and mail muted. Give any rerun of the create workflow a fresh database. Keep the baseline frontend pinned to port 18087.

The export permission change uses the existing Report Builder endpoint and retains the framework worker's permission checks. It adds no schema or stored policy. To roll back, revert the override hook and module, rebuild the Phase 2 image, recreate its application services, and clear the affected site caches. Preserve the named volumes. No restore or dependency rescan was run for this change.
