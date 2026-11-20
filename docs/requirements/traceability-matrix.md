# Requirements traceability

[SRS v1.2](../reference/AINTRIX_OS_SRS_v1.2.pdf) governs business requirements. [V2](../reference/AINTRIX_OS_Master_Architecture_V2.pdf) proposes implementation. Page references below use physical PDF numbering. Module IDs match V2 pp. 19–20; phase numbers refer to the [16-phase roadmap](../roadmap/16-phase-roadmap.md). Tests are planned.

| V2 owning module | SRS page and section | V2 pages | Phase | Business requirement and acceptance scenario | Open question or dependency |
| --- | --- | --- | --- | --- | --- |
| 01 Legal entities | 2–3 §2–2.1, 23 §28 | 19 | 2 | Distinguish verified entities from brands; prove every scoped record resolves to the correct Company | Corporate register, CINs, board and ownership |
| 02 Roles and access | 2–3 §3, 20 §25, 23 §28 | 19 | 3 | Exactly CEO and MD hold Group business authority with visibility across all ventures; deny venture cross-access, restrict HR and log developer maintenance | Named accounts and grants |
| 03 Command Centre | 3–5 §4, 23 §28 | 19 | 10 | Open Group users on five-panel Command Centre; drill down consolidated figures; keep critical risks visible and authorize exports | Health scoring and metric definitions |
| 04 Strategy and goals | 5–6 §5 | 19 | 11 | Cascade annual through daily priorities, with entity, owner, budget and evidence | Goal owners |
| 05 KPI management | 6 §6 | 19 | 11 | Recompute formula and detect missed/exceeded/missing targets with historical evidence | KPI catalog |
| 06 Financial management | 6–8 §7.1–7.3, 23 §28 | 19 | 5 | Reject bad and duplicate Excel rows; retain original submitter, period, approval and workbook version; reconcile ledgers and reversals by company; track debt and repayments | Workbook standard, submitter, accounts and finance baseline |
| 07 Inter-company funding | 8–9 §7.4–7.5, 23 §28 | 19 | 9 | Validate classification, joint approval above threshold, no self-vote, signed instrument, bank proof, posting, repayment and reconciliation | Thresholds, policy, classification and signatories |
| 08 Budget/forecasting | 9–10 §8, 23 §28 | 19 | 6 | Compare approved and revised budgets by company and period to actuals; flag overspend; show scenario forecasts as estimates | Budget limits and forecast methodology |
| 09 Agreement management | 10 §9–9.1, 23 §28 | 19 | 7 | Only Aintrix CEO approves and publishes template versions; edits preserve historical versions and legal review evidence | Template owner identity and legal review arrangements |
| 10 Digital signing | 10–11 §10, 23 §28 | 19, 33 | 8 | Verify authorized signatory, ordered execution, version/hash, final PDF and provider or physical evidence; reject unverifiable execution | eMudhra pricing, SLA, credentials, launch requirement and legal formalities |
| 11 Task management | 11–12 §11, 23 §28 | 19 | 12 | Track scoped dependencies and evidence; escalate overdue tasks | Escalation timings |
| 12 Risk and blockers | 12 §12, 23 §28 | 19 | 12 | Exercise four escalation levels; distinguish risk, blocker and incident | Severity and escalation policy |
| 13 CRM/revenue | 12–13 §13, 23 §28 | 19 | 13 | A lead contributes no collections; trace booked, invoiced and received amounts separately | Revenue recognition policy |
| 14 Vendor procurement | 13–14 §14, 23 §28 | 20 | 13 | Compare quotations and require relevant approval before commitment; uploaded invoice carries no approval | Procurement authority |
| 15 HR and leadership | 14 §15, 23 §28 | 20 | 14 | Restrict compensation and recruitment records in lists, exports and APIs | HR access rules |
| 16 Product portfolio | 14–15 §16 | 20 | 12 | Compare company-linked portfolio budget, milestones, testing, validation and launch | Product ownership and scope |
| 17 Compliance calendar | 15–16 §17, 23 §28 | 20 | 14 | Generate reminders and overdue escalation from professionally reviewed obligations; retain completion evidence | CA/CS/legal review and compliance owners |
| 18 Meetings/decisions | 16 §18–18.1, 23 §28 | 20 | 14 | Capture minutes and approvals; record decision owner, implementation deadline and outcome | Cadence and reviewers |
| 19 Delegation of authority | 16–17 §19, 8–9 §7.5 | 20 | 3, 9 | Separate request, review, recommendation, approval, joint approval, signing and fund release; test scoped delegation | Delegation, emergency rules and policy criteria |
| 20 Business continuity | 17–18 §20, 23 §28 | 20 | 14 | Escalate critical incidents and trace recovery owner, funding, continuity plan and closure evidence | Continuity owners |
| 21 Document governance | 18 §21, 23 §28 | 20 | 7 | Prevent silent overwrite, log downloads and test authorized archival and export | Retention, holds and closure handling |
| 22 AI executive intelligence | 18–19 §22 | 20 | 15 | Show source and reasoning; deny prohibited changes and unauthorized data | Optional launch scope and evaluation |
| 23 Resource allocation | 19–20 §23 | 20 | 14 | Compare requested, allocated and used resources and measured return; prohibit automatic bank transfer | Allocation reviewers and outcome metrics |
| 24 Architecture/security | 20–21 §24–25 | 20, 22 | 1, 3, 15 | Check MFA, encryption, backup, revocation, API scope, INR, IST and responsive dashboards; measure suggested 3s and qualified 99.9% targets | Stack, private object storage and recovery policy |
| 25 Testing/QA | 21–23 §26–28 | 20, 25 | All, release at 15 | Run 25 SRS acceptance scenarios, security, signature and restored evidence tests; record Group Authority and venture CEO UAT | Authorized UAT sign-off |

## Omissions recovered from the existing foundation

SRS p. 23 §28 release checklist maps to the owning V2 modules below. Phase leads must retain individual test evidence.

| SRS test numbers | Owning modules |
| --- | --- |
| 1–3, 23, 25 | 02 roles and access, 24 architecture/security |
| 4, 8–9 | 06 finance |
| 5 | 03 Command Centre, 06 finance |
| 6–7, 10 | 07 funding, 19 delegation |
| 11–12 | 08 budgets and forecasting |
| 13–15 | 09 agreements, 10 signing, 21 document governance |
| 16 | 17 compliance |
| 17 | 11 tasks, 12 risks and blockers |
| 18 | 13 CRM and revenue |
| 19 | 18 meetings and decisions |
| 20 | 14 procurement |
| 21 | 20 continuity |
| 22 | 24 architecture/security |
| 24 | 02 roles and access, 03 Command Centre, 06 finance, 21 document governance |

- SRS pp. 1–3 assigns Group CEO and Managing Director visibility across all ventures. Explicit grants enforce the authorized roster. A restricted subset for either authority would need a requirements decision.
- SRS pp. 10–11 assigns Aintrix CEO template approval and names eMudhra as preferred subject to verification. Preserve both in Phases 7–8.
- SRS pp. 16, 23 requires a decision register and implementation deadlines. Phase 14 owns the business register; the Phase 0 decision register tracks engineering approvals.
- SRS pp. 20–21 specifies private object storage, privileged MFA, encryption, INR initially and IST schedules. Confirm production object storage and recovery before release. V2 p. 11 permits local private storage as a candidate, which can be evaluated with synthetic data.
- Roadmaps use different phase numbers. SRS pp. 21–23 and V2 pp. 16–18 remain coverage sources. The requested breakdown schedules Command Centre after access and keeps agreements and signing ahead of live funding.

## Conflicts and V2 additions

- SRS pp. 7, 20 names PostgreSQL for controlled records. V2 pp. 3, 8, 23 proposes MariaDB and an ERPNext ledger. [ADR-0001](../decisions/ADR-0001-technology-stack.md) is approved for Phase 1 local evaluation. [ADR-0003](../decisions/ADR-0003-financial-system-of-record.md) remains pending for finance adoption.
- V2 p. 12 snapshots policy at submission and p. 14 resolves routing after Finance review. The proposed design preserves both checkpoints and prevents retroactive changes. V2 p. 14 uses short endpoint aliases and omits a separate posting state. [Funding workflow](../workflows/funding-state-machine.md).
- V2 pp. 23, 27–36 adds policy simulation, audit explorer, exception inbox, change timeline, import preview, access review, restore verification and scoped Private styling. Treat these as proposals. Attach policy simulation and access review to Phases 3/9, import preview to 5, audit and exception views to 9/10, restore evidence to 1/15 and Private validation to 4/8/10.
- V2 p. 35 describes Venture CEOs simulating high-value decisions in a study. Use an isolated prototype with synthetic identities. SRS pp. 2–3, 8–9 reserves actual high-value joint approvals to Group Authority.

