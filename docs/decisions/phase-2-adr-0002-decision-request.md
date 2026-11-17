# ADR-0002 owner decision request

**Status: Decision required.** Legal and Governance own the business decisions below. The Phase 2 synthetic lab continues under its temporary Administrator-only access model.

| Decision | Options and implications | Proposed default for owner consideration |
| --- | --- | --- |
| Isolation and administrative trust | A shared site supports native Company links and group reporting but places all entities inside one operational trust boundary. Separate sites reduce shared exposure and require additional identity, transfer and reporting controls. | Consider a shared site only when contracts, residency, administrative trust and tested access paths permit it. Use separate sites where physical or contractual segregation is required. |
| Residency and recovery | Specify permitted locations for data, replicas, backups and operational access. Different restrictions may require separate sites or storage boundaries. | Record the approved locations and support jurisdiction for each verified entity before onboarding. |
| Group visibility and grants | The SRS requires both designated Group identities to see every verified venture. Choose provisioning and revocation owners, evidence requirements and effective timing. | Use explicit audited Company assignments against the verified roster and promptly revoke stale assignments. Keep business authority and technical administration separate. |
| Entity and unit mapping | Legal confirms which entities have independent incorporation and which names are brands, products or departments. Ownership and reporting links require separate evidence. | Use one canonical ERPNext Company per verified legal entity. Map internal units through native organizational records and record the approved relationships. |

## Deployment boundary comparison

| Candidate | Security and data model | Migration and operations |
| --- | --- | --- |
| Shared Frappe site | Native Company links and one identity plane. Every company-scoped path must deny access without an applicable grant. Site operators retain technical access across the site. | Lowest initial migration complexity. Requires complete grant and revocation verification across jobs, exports, files and recovery before enabling business access. |
| Separate Frappe sites | Independent databases, files and site administrators. Group visibility requires approved cross-site access or a derived reporting service. | Separate identity provisioning, upgrades and restores per site. Native Company links do not span sites. Cross-site transfers require explicit contracts and reconciliation. |
| Hybrid | Place entities with compatible trust and residency on shared sites and isolate exceptions. Site membership and Company membership are distinct. | Maintain an approved entity-to-site map. Plan moves as controlled data migrations with rollback, file reconciliation and a review of reporting continuity. |

**Engineering recommendation for owner evaluation.** Start with a shared site only for entities that can share the same residency and administrator trust boundary. Require an explicit exception decision for each entity that needs physical, contractual or jurisdictional separation. Phase 2 proves the synthetic registry and its Administrator-only lab policy. Business role provisioning and isolation remain pending.

## Owner decision record

Complete these fields in an authorized decision before enabling organizational access.

- Disposition, approving name and role, authority evidence, effective date, and approved environments.
- Chosen topology, approved Company-to-site mapping, verified legal entity roster and brand or unit mappings, with references to the underlying evidence.
- Approved storage, backup, recovery and support-access locations per entity.
- Trusted technical administrators or accountable appointing role, monitoring and review owner, and any permitted technical access exceptions.
- Visibility of each designated Group identity and the staff access rules for each Company.
- Grant and revocation owners, eligible scopes, required evidence, effective timing, and how active sessions and in-flight jobs are handled.
- Conditions, exceptions, migration and rollback owners, and links to acceptance evidence.
