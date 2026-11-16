# Dependency matrix

| Component | Local candidate | Compatibility evidence or gate |
| --- | --- | --- |
| Frappe and ERPNext | Matching v16 release family | Confirm exact compatible tags and custom app install on a fresh site |
| Database/runtime | MariaDB 11.8, Python 3.14, Node 24 | Published Frappe v16/develop requirements. Match selected images and test migrations |
| Cache/queue | Redis or Valkey per selected Compose topology | Upstream v16/develop table lists 6+. Verify selected image and workers |
| UI | Vue 3, Frappe UI and compatible Tailwind | Pin from tested dependency manifests and verify component builds and CSS tokens |
| HR | Compatible HRMS only if selected | Verify module combination before Phase 14 |
| Build and deployment | Docker Compose v2, Linux containers, custom app image | Pin Compose inputs and image digests after a clean-room Phase 1 build |
| Tests | Frappe/Python, Vue tests, Playwright | Pin with runtime and browser revisions and verify CI runs |

Sources: [Frappe installation](https://docs.frappe.io/framework/user/en/installation), [Frappe Docker](https://github.com/frappe/frappe_docker), [Frappe UI](https://github.com/frappe/frappe-ui). Exact versions, installs, migrations and rollback are untested in Phase 0.
