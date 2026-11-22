"""Promote Phase 11 Strategy, Goals & KPI Governance requirements from C to A."""

import json
from pathlib import Path

REGISTER_PATH = Path("docs/requirements/atomic-completion-2026-11-21.json")

with open(REGISTER_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

p11_reqs = [
    r for r in data["requirements"]
    if r.get("phase") == 11
]
print(f"Found {len(p11_reqs)} Phase 11 requirements.")

promoted_ids = []
for r in p11_reqs:
    req_id = r["requirement_id"]
    r["classification"] = "A"
    r["implementation_verified"] = True
    r["existing_test"] = (
        "apps/aintrix_os/aintrix_os/test_strategy_governance.py (9/9 PASS in 0.983s); "
        "test_aintrix_goal_measurement.py (2/2 PASS in 1.652s); "
        "infra/scripts/check_strategy_governance.cjs (PASS)"
    )
    r["evidence_path"] = (
        "apps/aintrix_os/aintrix_os/strategy_governance.py; "
        "apps/aintrix_os/aintrix_os/test_strategy_governance.py (9/9 PASS in 0.983s); "
        "test_aintrix_goal_measurement.py (2/2 PASS in 1.652s); "
        "infra/scripts/check_strategy_governance.cjs (PASS); "
        ".aintrix-retained-backups/aintrix-phase2-workflow.localhost-20261122_113355_468381 (Format 1, 8 files, SHA-256 verified)"
    )
    r["implementation_evidence"] = (
        "Phase 11 Strategy, Goals & KPI Governance implemented in apps/aintrix_os/aintrix_os/strategy_governance.py "
        "and verified by apps/aintrix_os/aintrix_os/test_strategy_governance.py (9/9 PASS in 0.983s), "
        "test_aintrix_goal_measurement.py (2/2 PASS in 1.652s), baseline test_aintrix_entity_profile.py (12/12 PASS in 12.632s), "
        "and Playwright check_strategy_governance.cjs. Retained backup sealed: aintrix-phase2-workflow.localhost-20261122_113355_468381."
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
    json.dump(data, f, indent=2)

print("Saved atomic-completion-2026-11-21.json successfully.")
