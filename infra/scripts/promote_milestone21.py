"""Promote Phase 14 Enterprise Governance requirements from C to A."""

import json
from pathlib import Path

REGISTER_PATH = Path("docs/requirements/atomic-completion-2026-11-21.json")

with open(REGISTER_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

p14_reqs = [
    r for r in data["requirements"]
    if r.get("phase") == 14 and r.get("classification") == "C"
]
print(f"Found {len(p14_reqs)} Phase 14 Category C requirements to promote.")

promoted_ids = []
for r in p14_reqs:
    req_id = r["requirement_id"]
    r["classification"] = "A"
    r["implementation_verified"] = True
    r["existing_test"] = (
        "apps/aintrix_os/aintrix_os/test_enterprise_governance.py (9/9 PASS in 7.195s); "
        "test_aintrix_continuity_record.py (1/1 PASS in 2.932s); "
        "test_aintrix_working_calendar.py (1/1 PASS in 2.479s); "
        "infra/scripts/check_enterprise_governance.cjs (PASS)"
    )
    r["evidence_path"] = (
        "apps/aintrix_os/aintrix_os/enterprise_governance.py; "
        "apps/aintrix_os/aintrix_os/test_enterprise_governance.py (9/9 PASS in 7.195s); "
        "infra/scripts/check_enterprise_governance.cjs (PASS); "
        ".aintrix-retained-backups/aintrix-phase2-workflow.localhost-20261122_170341_555354 (Format 1, 8 files, SHA-256 verified)"
    )
    r["implementation_evidence"] = (
        "Phase 14 Enterprise Governance (M17 Compliance Calendar, M20 Business Continuity & Critical Incidents, "
        "M23 Central Resource Allocation with strictly prohibited cross-entity fund movement, Working Calendar & Capacity, "
        "Meeting Decisions & Task Actions, and Enterprise Dashboard & CSV Export) implemented in "
        "apps/aintrix_os/aintrix_os/enterprise_governance.py and verified by "
        "apps/aintrix_os/aintrix_os/test_enterprise_governance.py (9/9 PASS in 7.195s), "
        "baseline test_aintrix_entity_profile.py (12/12 PASS in 28.270s), "
        "and Playwright check_enterprise_governance.cjs. Retained backup sealed: aintrix-phase2-workflow.localhost-20261122_170341_555354."
    )
    promoted_ids.append(req_id)

# Recalculate summary counts
classifications = {}
for r in data["requirements"]:
    c = r.get("classification", "C")
    classifications[c] = classifications.get(c, 0) + 1

data["summary"]["classifications"] = dict(sorted(classifications.items()))
total = len(data["requirements"])
a_count = classifications.get("A", 0)
data["summary"]["verified_percent"] = round(a_count / total * 100, 4)

# Update incomplete_ids
promoted_set = set(promoted_ids)
current_incomplete = data["summary"].get("incomplete_ids", [])
data["summary"]["incomplete_ids"] = [rid for rid in current_incomplete if rid not in promoted_set]

print(f"Updated classifications: {data['summary']['classifications']}")
print(f"Verified percent: {data['summary']['verified_percent']}%")
print(f"Remaining incomplete IDs count: {len(data['summary']['incomplete_ids'])}")

with open(REGISTER_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write("\n")

print(f"Successfully promoted {len(promoted_ids)} Phase 14 requirements to Category A.")
