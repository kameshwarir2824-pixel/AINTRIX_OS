import json

with open("docs/requirements/atomic-completion-2026-11-21.json", encoding="utf-8") as f:
    d = json.load(f)

p12 = [r for r in d["requirements"] if r.get("phase") == 12 and r.get("classification") == "C"]
print(f"Total Phase 12 C items: {len(p12)}")
for r in p12:
    src = r.get("source", {})
    operand = src.get("assertion_operand", "") if isinstance(src, dict) else ""
    req_id = r["requirement_id"]
    exp = r.get("expected_behavior", "")
    mod = r.get("module", "")
    print(f"{req_id} | {mod} | {operand} | {exp[:60]}")
