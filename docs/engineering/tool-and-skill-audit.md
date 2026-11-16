# Tool and skill audit

## Plugin capabilities

GitHub, Build Web Apps and Codex Security appear in the local curated plugin cache. Cache presence indicates local artifacts. GitHub exposed a working session identity connector. Build Web Apps exposed frontend skills, with browser tooling independently verified below. Codex Security exposed security tools and skills; a scanner run was untested because there is no app or commit to scan. The defensive design review used the AINTRIX security skill. Context7's standalone MCP resolved and queried official Frappe Docker documentation. Its app connector was discoverable but separately untested. A full CLI plugin inventory was unavailable from the attempted plugin command.

## MCP

The six servers are enabled in `codex mcp list`. CLI registration is a separate surface from session tool exposure. Configured OAuth or bearer modes in that listing establish neither a valid CLI token nor project access.

| Server | Session probe | Connection and authentication | Project use |
| --- | --- | --- | --- |
| Playwright | browser_tabs list | PASS, blank page returned, authentication not applicable | NOT TESTED, app absent |
| Chrome DevTools | list_pages | PASS, blank page returned, authentication not applicable | NOT TESTED, app absent |
| Context7 | resolve_library_id and query_docs | PASS, returned Frappe sources, credential identity untested | Official Frappe Docker guidance consulted |
| GitHub | get_user_login | PASS, session authenticated; CLI bearer credential untested | NOT TESTED, repository has no remote |
| Figma | whoami | PASS, session authenticated; CLI OAuth untested | NOT TESTED, approved design file absent |
| Sentry | whoami | PASS, session authenticated; CLI OAuth untested | NOT TESTED, AINTRIX monitoring project unspecified |

Probes used read-only identity and tool checks. No production projects, credential values or design files were accessed.

## AINTRIX skills

Each local skill has YAML frontmatter with the matching name and a nonempty description. All six bodies were reviewed and used in Phase 0. Their instructions are usable as written.

| Skill | Phase selection after Phase 0 | Guidance applied |
| --- | --- | --- |
| aintrix-erpnext-engineer | 1–15 where Frappe data or native modules are touched | Native reuse, separate app and release compatibility |
| aintrix-security-auditor | 1–15 for authorization, private data and integrations | Default-deny company isolation and distinct administrator identity |
| aintrix-finance-engineer | 5, 6, 9, 10, 13, 15 for financial records or reports | Independent events, native postings and corrections |
| aintrix-frontend-engineer | 2–15 for UI changes, primary in 4 and 10 | Shared accessible themes and provenance |
| aintrix-qa-engineer | 1–15 | Negative paths, concurrency and acceptance gates |
| aintrix-devops-engineer | 1 and 15, plus releases and migrations in any phase | Pin versions, separate secrets, restore data and files together |

## Recovery evidence

The prior read-only MCP results above describe Phase 0 discovery. Recovery used Context7 again for matching v16 custom-image guidance and consulted the official Frappe installation, Docker and license references. Browser, design, monitoring and GitHub project checks remain out of scope for this documentation pass. All six skill headers and bodies were preserved.

## Closure configuration recheck

On 15 November 2026, `codex mcp list --json` confirmed Playwright, Chrome DevTools, Context7, GitHub, Figma and Sentry remain enabled. This was a registration check. The connection evidence above comes from the earlier probes. All six AINTRIX skill bodies and YAML metadata were rechecked.

