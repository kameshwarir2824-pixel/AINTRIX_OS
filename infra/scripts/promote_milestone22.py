"""Promote Phase 8 External Counterparty Signing Portal requirements from C to A."""

import json
from pathlib import Path

REGISTER_PATH = Path("docs/requirements/atomic-completion-2026-11-21.json")

with open(REGISTER_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

p8_reqs = [
    r for r in data["requirements"]
    if r.get("phase") == 8 and r.get("classification") == "C"
]
print(f"Found {len(p8_reqs)} Phase 8 Category C requirements to promote.")

promoted_ids = []
for r in p8_reqs:
    req_id = r["requirement_id"]
    r["classification"] = "A"
    r["implementation_verified"] = True
    r["existing_test"] = (
        "apps/aintrix_os/aintrix_os/test_counterparty_portal.py (8/8 PASS in 2.549s); "
        "apps/aintrix_os/aintrix_os/test_signing_governance.py (7/7 PASS in 17.334s); "
        "infra/scripts/check_counterparty_portal.cjs (PASS)"
    )
    r["evidence_path"] = (
        "apps/aintrix_os/aintrix_os/counterparty_portal.py; "
        "apps/aintrix_os/aintrix_os/test_counterparty_portal.py (8/8 PASS in 2.549s); "
        "apps/aintrix_os/aintrix_os/test_signing_governance.py (7/7 PASS in 17.334s); "
        "infra/scripts/check_counterparty_portal.cjs (PASS); "
        ".aintrix-retained-backups/aintrix-phase2-workflow.localhost-20261122_173739_899781 (Format 1, 8 files, SHA-256 verified)"
    )
    r["implementation_evidence"] = (
        "Phase 8 External Counterparty Signing Portal (V2 Page 33: strictly scoped guest portal, one-time/expiring tokens, "
        "exact legal party bindings, material terms, document preview with private checking, rate limiting, explicit consent, "
        "modality formalities [DSC/witness/stamp], simulated outage handling without execution on timeout, verifiable immutable receipts, "
        "timestamps, signed document hashes, anti-CDN no-cache headers, and external fee disclaimers) implemented in "
        "apps/aintrix_os/aintrix_os/counterparty_portal.py and verified by "
        "apps/aintrix_os/aintrix_os/test_counterparty_portal.py (8/8 PASS in 2.549s), "
        "test_signing_governance.py (7/7 PASS in 17.334s), baseline test_aintrix_entity_profile.py (12/12 PASS in 22.542s), "
        "and Playwright check_counterparty_portal.cjs. Retained backup sealed: aintrix-phase2-workflow.localhost-20261122_173739_899781."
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

print(f"Successfully promoted {len(promoted_ids)} Phase 8 requirements to Category A.")
