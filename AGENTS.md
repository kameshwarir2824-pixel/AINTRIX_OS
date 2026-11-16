# AINTRIX OS - Codex project rules

## Requirements authority
- AINTRIX OS SRS v1.2 is the business requirements authority.
- Master Architecture and Experience V2 is a proposed engineering blueprint; any change of stack or financial policy requires an approved architecture decision.
- Never invent missing legal entity status, approval thresholds, chart of accounts, signatory rights, compliance dates or consolidation rules.

## Architecture
- Prefer the approved ERPNext, Frappe, Python, MariaDB, Redis and Vue architecture when the decision register approves it.
- Reuse ERPNext native accounting, CRM, buying and HR features; keep custom governance logic in the AINTRIX app.
- Scope all data access to authorized companies; Group Authority business rights are separate from system administration.
- Treat requested, approved, signed, payment confirmed, posted and reconciled as separate business states.

## Security and data integrity
- Do not access production bank systems, transmit real funds, or use real employee and customer data in test fixtures.
- Never hardcode tokens, store passwords in repositories, or publish internal services.
- Test negative authorization across API, export, files, reports and background jobs.
- Preserve append-only audit evidence and immutable or reversible financial history.

## Working agreement
- Inspect current repository and code before editing. Make a minimal scoped plan.
- Work one phase and module at a time with acceptance tests and migration notes.
- Report implementation, test commands actually executed, remaining issues and decisions required.
- Do not claim deployment or acceptance until verified by tests and authorized reviewers.

## Skills
- Read the matching SKILL.md under .agents/skills before beginning a specialized task.
- Consult [tool and skill audit](docs/engineering/tool-and-skill-audit.md) for phase selection. Discover relevant MCP tools and verify project scope before use.

## Phase gates and engineering conventions
- Follow the recorded ADR scope. ADR-0001 authorizes Phase 1 local infrastructure evaluation. Company isolation, finance and approval ADRs await their authorized owners. Resolve source gaps against the original requirements and preserve citations.
- Keep company, resource, action and state authorization explicit in server commands, queries, exports, file access and background jobs. Validate related company links and deny unknown scope. Separate privileged technical and business identities.
- Require policy-versioned decisions, distinct eligible approvers and no requester self-approval. Bind signing evidence to immutable agreement revisions. Use native accounting and preserve auditable reversals or adjustments.
- Use existing naming, structure and lifecycle APIs before extending code. Keep migrations scoped, compatibility-aware and recoverable. Justify replacement of working functionality.
- Use shared UI components and semantic tokens. Verify keyboard access, labeled status and errors, contrast, reflow and reduced motion.
- Use the approved shared AURORA palette for both UI registers, following the [design system contract](docs/architecture/design-system-contract.md) and [CSS tokens](frontend/styles/tokens.css). Preserve distinct success, warning and error semantics.
- For every phase, check the current code and Git status, scope the diff, preserve unrelated changes and obtain review from the responsible owners before acceptance. Include sources, changed files, migration and recovery steps, test commands and observed results, and remaining decisions. Apply negative authorization tests and finance-specific concurrency and retry tests where relevant.
- Keep secrets out of source, fixtures, logs and build artifacts. Use synthetic data and separate local, CI, staging and production environments.

## Approved development gates

The project owner approved the [phase acceptance policy](docs/engineering/phase-acceptance-policy.md) on 16 November 2026. Apply development-only gates in Phases 2–14 and the final independent security and release gate in Phase 15. Keep development isolated with synthetic data, preserve Chromium containment and PDFKit protections, and keep built-in Frappe MCP disabled. Track Critical and High findings and resolve pending ADR and business decisions before implementing the features they govern. Production deployment, real business data and external production integrations remain outside this authorization.
