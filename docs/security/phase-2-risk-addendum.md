# Phase 2 security risk addendum

## 20 November 2026 report extension

The continuous wave adds a fail-closed disposable identity preflight and Administrator-only mitigation commands. The command locks existing issue/Task rows, validates Company links and expected revision, and appends server-authored reopening/completion evidence. Direct resolved-record edits remain denied. Access Review search/history and GL/budget/operations/access downloads require source-site Administrator checks plus native permissions. The integration test verifies review leaves Company permission rows unchanged. Independent certification, business roles and activation decisions remain pending.

CRM, draft quotation comparison and KPI trend download endpoints reuse the source-site Administrator gate, Company scope and native export permissions. Positive CSV/XLSX downloads and restricted-user/Guest denial were exercised. Text cells beginning with spreadsheet formula markers are escaped; numeric negative values remain numeric. Downloads return directly to the authorized session and neither create public Files nor invoke email delivery. Cross-company business-role authorization remains disabled pending ADR-0002; these tests are not an independent audit.

Synthetic KPI sums are explicitly selected per request, require matching definitions, units, periods and directions, and retain measurement source references. Undefined aggregation remains unavailable. Measured goal definitions cannot be silently changed. Existing target snapshots and append-only measurement corrections remain preserved.

The isolated lab continues under the temporary Administrator-only registry policy. The authenticated restricted-user tests denied registry list and document reads, Company document read, and private attachment access. The Guest private attachment request also returned 403. The test used the managed attachment URL obtained from the authorized File record.

Required search, link, reports, export, print and background-job coverage remains open. Treat those paths as unverified until independently tested. There are no added registry whitelisted endpoints or registry background jobs. Keep the Phase 1 risk register and defer organizational provisioning until the ADR-0002 decision. The lab contains synthetic framework test companies outside the registry fixture. Preserve their provenance and limit acceptance evidence to the named fixture records.

Autocomplete and native report view now have passing Administrator, Guest and restricted-user evidence. The native PDF route denied both unprivileged sessions. The authorized render returned HTTP 500 with a renderer connection refusal. That renderer failure remains open. Export, public attachment metadata and standard background-export coverage remain unverified.

The previously failing native document PDF now returns a PDF for Administrator and denies Guest and restricted sessions. The lab-only request hook uses a fixed internal frontend origin while preserving native authorization and renderer restrictions. Standard background export and public metadata coverage remain open.

The native synchronous CSV and XLSX report export checks passed for Administrator and denied both lower-privilege sessions. The profile-scoped private File query also disclosed no rows to either lower-privilege session. Data Export tool, public attachment metadata and queued report export remain unverified.

The native Frappe Data Export API now has positive and negative evidence for CSV and XLSX. Restricted and Guest requests were denied. Public File metadata, queued job initiation and artifact access remain open. The new registry navigation uses native route targets and adds no server endpoint or role grant.

The registry File guard rejects public metadata associations on the normal document-save path. The Lab had zero existing public registry File records. Bench and the authenticated File API confirmed publication denial, and Guest and restricted direct metadata and content checks passed. The Data Export tool is synchronous. The separate native Report Builder queued lifecycle remains unverified.

The native Report Builder background lifecycle remains open. Installed source shows a queue branch distinct from synchronous Data Export, with private File creation and email delivery. The runtime initiation, status and artifact authorization paths were not verified in this run.

The isolated background-export closeout confirmed that native Report Builder accepted a restricted registry request before the long worker rejected it. AINTRIX now requires registry read and export permissions before enqueue. The native worker still checks permissions as the submitting user. The regression denied restricted and Guest initiation without creating jobs and denied their job listing, status, File metadata and download requests. The Administrator job completed and produced a private File containing the selected synthetic row. The test site's email mute stayed enabled and its Email Queue remained empty. This evidence applies to the Administrator-only lab registry policy. Business role and company assignments remain pending under ADR-0002. [Phase 2 acceptance evidence](../engineering/phase-2-acceptance.md#isolated-workflow-and-background-export-closeout)
