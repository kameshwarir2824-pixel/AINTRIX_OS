import json

with open("docs/requirements/atomic-completion-2026-11-21.json") as f:
    d = json.load(f)

c_p11 = [r for r in d["requirements"] if r.get("phase") == 11 and r.get("classification") == "C"]
print(f"Total Phase 11 C items: {len(c_p11)}")
for r in c_p11:
    src = r.get("source", {})
    operand = src.get("assertion_operand", "") if isinstance(src, dict) else ""
    req_id = r["requirement_id"]
    exp = r.get("expected_behavior", "")
    print(f"{req_id} | {operand} | {exp[:80]}")
