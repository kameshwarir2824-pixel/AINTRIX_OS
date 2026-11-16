# Phase 2 security risk addendum

The isolated lab continues under the temporary Administrator-only registry policy. The authenticated restricted-user tests denied registry list and document reads, Company document read, and private attachment access. The Guest private attachment request also returned 403. The test used the managed attachment URL obtained from the authorized File record.

Required search, link, reports, export, print and background-job coverage remains open. Treat those paths as unverified until independently tested. There are no added registry whitelisted endpoints or registry background jobs. Keep the Phase 1 risk register and defer organizational provisioning until the ADR-0002 decision. The lab contains synthetic framework test companies outside the registry fixture. Preserve their provenance and limit acceptance evidence to the named fixture records.

Autocomplete and native report view now have passing Administrator, Guest and restricted-user evidence. The native PDF route denied both unprivileged sessions. The authorized render returned HTTP 500 with a renderer connection refusal. That renderer failure remains open. Export, public attachment metadata and standard background-export coverage remain unverified.

The previously failing native document PDF now returns a PDF for Administrator and denies Guest and restricted sessions. The lab-only request hook uses a fixed internal frontend origin while preserving native authorization and renderer restrictions. Standard background export and public metadata coverage remain open.

The native synchronous CSV and XLSX report export checks passed for Administrator and denied both lower-privilege sessions. The profile-scoped private File query also disclosed no rows to either lower-privilege session. Data Export tool, public attachment metadata and queued report export remain unverified.

The native Frappe Data Export API now has positive and negative evidence for CSV and XLSX. Restricted and Guest requests were denied. Public File metadata, queued job initiation and artifact access remain open. The new registry navigation uses native route targets and adds no server endpoint or role grant.

The registry File guard rejects public metadata associations on the normal document-save path. The Lab had zero existing public registry File records. Bench and the authenticated File API confirmed publication denial, and Guest and restricted direct metadata and content checks passed. The Data Export tool is synchronous. The separate native Report Builder queued lifecycle remains unverified.

The native Report Builder background lifecycle remains open. Installed source shows a queue branch distinct from synchronous Data Export, with private File creation and email delivery. The runtime initiation, status and artifact authorization paths were not verified in this run.
