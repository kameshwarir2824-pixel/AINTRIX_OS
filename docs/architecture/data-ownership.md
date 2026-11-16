# Data ownership

| Record | Write owner | Scope |
| --- | --- | --- |
| Legal entity profile and accounting Company | Entity registry and finance respectively | Explicit legal entity to Company mapping |
| Chart of accounts, GL, posting and bank reconciliation | ERPNext accounting | Company, account, currency and fiscal period |
| Funding request, approval event and policy version | AINTRIX governance | Requesting and counterparty Company links, action-specific grants |
| Agreement and signature evidence | AINTRIX legal | Contract parties and explicit per-party file grants |
| HR, vendor and customer activity | Owning module | Company and sensitive field access |
| KPI and Group rollup | Owning source and derived read service | Authorized source rows and approved aggregation rules |

Server validates owner and company on create and related records on every transition. Scope changes require a governed reassignment or new record. Only the owning module writes its records. Derived views carry source identifiers, report period, currency, generation time and version. Group reporting rows convey no authority to edit source records.
