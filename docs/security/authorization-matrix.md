# Authorization matrix

Permissions below describe proposed capability ceilings. Actual grants require company, resource, action, state and relevant field checks. Default deny.

| Actor | Read | Write or act | Deny |
| --- | --- | --- | --- |
| Requester | Own or assigned requests | Draft and submit in scope | Approve own request, post, confirm payment |
| Finance reviewer | Assigned Company and funding evidence | Review and record scoped findings | Supply designated joint approvals by reviewer role |
| Designated Group Authority | Explicit venture grants | Individual recorded vote if eligible | Act as both signers, approve own request, gain technical administration |
| Authorized signatory | Specific agreement version | Execute agreement through approved signing channel | Rights inferred from Group visibility |
| Treasury / accountant / reconciler | Assigned account and evidence | Confirm payment / post / reconcile under separately granted rights | Approve funding by finance role alone |
| Auditor | Explicit companies and evidence classes | Export only with explicit audited privilege | Change transactions or evidence |
| Technical administrator | Operational access as required and logged | Infrastructure and controlled recovery | Grant own business authority or vote |
| Service worker / future AI | Minimum purpose-specific authorized data | Worker handles scoped processing. AI reads only | Privilege escalation, financial action, signing or approval |

Test IDs, related links, requests made directly to backend, revoked grants and metadata leakage through counts or filenames.

SRS pp. 2–3 requires both Group Authority identities to see all ventures. Provision and audit grants against the approved full venture roster, with document/action controls for signing, posting and restricted operations. Department/project restrictions apply to delegated venture access. A production setup with a narrower Group reporting scope requires requirements approval.
