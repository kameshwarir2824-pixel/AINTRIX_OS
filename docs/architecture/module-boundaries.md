# Module boundaries

| Boundary | Native ERPNext/Frappe candidate | AINTRIX responsibility |
| --- | --- | --- |
| Entity and access | Company, User, Role, User Permission | Entity registry extensions, company grants, joint authority and delegation |
| Finance and buying | GL, invoices, payments, buying, budgets | Evidence linkage, policy gates, funding orchestration |
| Revenue and people | ERPNext selling/CRM primitives and compatible HRMS where approved | Group dashboards, sensitive HR boundaries, workflow extensions |
| Legal and governance | Private attachments and document primitives | Agreement versions, signing evidence, authority decisions, audit journal |
| Strategy and execution | Projects and tasks where suitable | Goals, KPI definitions, blockers, risks and portfolio |
| Intelligence | Reports and authorized queries | Provenance, approved cross-company aggregation, optional read-only AI |

Use native posting and lifecycle APIs where applicable. Keep governance in the custom app. Validate native module behavior against [company isolation](multi-company-isolation.md) before exposing any entry point. Source mappings and remaining decisions are recorded in the [traceability matrix](../requirements/traceability-matrix.md).
