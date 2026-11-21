"""Reproducible conservative source inventory; never promotes inherited PASS claims.

Usage: python infra/scripts/expand_atomic_requirements.py --request <completion-request.txt>
Requires PyMuPDF. Review compound source clauses before claiming full atomic coverage.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "docs/requirements/closure-audit-2026-11-21.json"
OUTPUT = ROOT / "docs/requirements/atomic-completion-2026-11-21.json"
MODULE = {1: 25, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 8, 9: 9, 10: 10,
          11: 11, 12: 12, 13: 13, 14: 14, 15: 15, 16: 16, 17: 17, 18: 18,
          19: 19, 20: 20, 21: 21, 22: 22, 23: 23, 24: 24, 25: 24, 26: 25, 27: 25, 28: 25, 29: 25, 30: 25}
PHASE = {1: 2, 2: 3, 3: 10, 4: 11, 5: 11, 6: 5, 7: 9, 8: 6, 9: 7, 10: 8, 11: 12,
         12: 12, 13: 13, 14: 13, 15: 14, 16: 12, 17: 14, 18: 14, 19: 3, 20: 14,
         21: 7, 22: 15, 23: 14, 24: 15, 25: 15}
LOCATIONS = {2: "lab_governance.py", 3: "aintrix_os/page/aintrix_command", 5: "aintrix_os/page/aintrix_kpi_portfolio",
             6: "financial_import.py; ledger_reconciliation.py", 8: "aintrix_os/page/aintrix_budget_inspection",
             13: "crm_audit.py", 14: "aintrix_os/page/aintrix_procurement", 23: "calendar_capacity.py; person_capacity.py"}


def source_units(path, srs=False):
    section, context = "0", ""
    for page_number, page in enumerate(pymupdf.open(path), 1):
        text = page.get_text().replace("\r", "")
        for paragraph in re.split(r"\n\s*\n", text):
            lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
            if not lines:
                continue
            joined = " ".join(lines)
            heading = re.match(r"^(\d+(?:\.\d+)*)\.?\s+([A-Z].*)$", joined)
            if srs and heading and len(joined) < 110 and not joined.endswith("."):
                section, context = heading.group(1), joined
                continue
            if joined.endswith(":"):
                context = joined
                continue
            if joined in ("---", "AINTRIX OS") or srs and section == "0":
                continue
            # Preserve wrapped sentences; split only explicit list boundaries.
            groups = re.split(r"\n(?=(?:- |\d+\. ))", "\n".join(lines))
            for group in groups:
                value = " ".join(group.split())
                if len(value) > 3:
                    yield page_number, section, context, value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    previous = json.loads(AUDIT.read_text(encoding="utf-8"))
    modules = {int(row["requirement_id"].split("M")[-1]): row for row in previous["module_groups"]} if "module_groups" in previous else {}
    if not modules:
        for value in previous.values():
            if isinstance(value, list):
                for row in value:
                    if isinstance(row, dict) and re.fullmatch(r"V2-M\d+", row.get("requirement_id", "")):
                        modules[int(row["requirement_id"].split("M")[-1])] = row
    rows, sources = [], []

    def add(identifier, behavior, srs_ref, v2_ref, module, kind, source_pointer):
        parent = modules.get(module, {})
        rows.append(dict(requirement_id=identifier, srs_reference=srs_ref, v2_reference=v2_ref,
            business_purpose=parent.get("expected_behavior", "Source requirement review"), required_behavior=behavior,
            implementation_location=LOCATIONS.get(module, "See inherited module evidence; exact implementation mapping pending"),
            related_data_model="Native ERPNext and existing AINTRIX records; exact per-clause mapping pending",
            ui_route="Exact route mapping pending", validation="Behavior-specific acceptance and negative test required",
            authorization_boundary="Explicit Company/resource/action/state; disposable synthetic Administrator only where implemented",
            integration_dependencies=parent.get("remaining", "Source and dependency review"), existing_test=None,
            required_missing_test="Individually map and execute this behavior; do not inherit module-wide PASS",
            current_evidence=[source_pointer, "docs/engineering/engineering-closeout-2026-11-21.md", f"docs/requirements/closure-audit-2026-11-21.json#V2-M{module:02}"],
            approval_dependency=parent.get("owner_decision", "Per-action owner dependency review required"),
            actual_status="PARTIALLY IMPLEMENTED", classification="A", classification_review_required=True,
            phase=PHASE.get(module, 15), decomposition_kind=kind,
            source_review_complete=False, verified_in_this_execution=False))

    for name, key in [("AINTRIX_OS_SRS_v1.2.pdf", "SRS"), ("AINTRIX_OS_Master_Architecture_V2.pdf", "V2")]:
        path = ROOT / "docs/reference" / name
        sources.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=sha256(path.read_bytes()).hexdigest()))
        for index, (page, section, context, value) in enumerate(source_units(path, key == "SRS"), 1):
            module = MODULE.get(int(section.split(".")[0]), 25) if key == "SRS" else 25
            add(f"{key}-CLAUSE-{index:04}", (context + " — " if context else "") + value,
                f"SRS v1.2 p.{page} §{section}" if key == "SRS" else "Pending exact SRS cross-reference",
                f"V2 p.{page}" if key == "V2" else f"V2 module {module:02}, p.{19 if module <= 13 else 20}",
                module, "source clause; compound behavior and normative applicability require review", f"docs/reference/{name}#page={page}")
    request = args.request.read_text(encoding="utf-8-sig")
    section, subheading, count = 0, "", Counter()
    # The requested implementation bullets supplement the original source inventory.
    section_module = {4: 6, 5: 8, 6: 5, 7: 23, 8: 13, 9: 12, 10: 2, 11: 24, 12: 9, 13: 3, 14: 17, 15: 22, 16: 24, 17: 25}
    for line in request.splitlines():
        match = re.match(r"# (\d+)\.", line)
        if match:
            section = int(match.group(1))
            subheading = line.lstrip("# ")
        elif line.startswith("## "):
            subheading = line.lstrip("# ")
        elif section in section_module and re.match(r"- \S", line):
            count[section] += 1
            module = section_module[section]
            if section == 8 and "Procurement" in subheading:
                module = 14
            if section == 12:
                module = 10 if "signing" in subheading else 7 if "Funding" in subheading else 9
            parent = modules.get(module, {})
            identifier = f"EXEC-{section:02}-{count[section]:03}"
            add(identifier, line[2:].rstrip("."), parent.get("source", {}).get("srs", "See source clause inventory"),
                f"V2 module {module:02}", module, "requested independently testable behavior", f"completion request §{section}: {subheading}")
    document = dict(schema_version=1, date="2026-11-21", previous_audit=dict(path=AUDIT.relative_to(ROOT).as_posix(), sha256=sha256(AUDIT.read_bytes()).hexdigest()),
        sources=sources, request_sha256=sha256(args.request.read_bytes()).hexdigest(),
        coverage="Original PDF source-clause inventory plus requested behavior expansion. Compound clauses, V2 normative applicability, exact implementation/test mapping and owner dependencies still require review. This is NOT a completed atomic audit or a completion percentage for the product.",
        status_enum=["IMPLEMENTED AND VERIFIED", "PARTIALLY IMPLEMENTED", "BLOCKED BY OWNER APPROVAL", "BLOCKED BY EXTERNAL DEPENDENCY", "NOT IMPLEMENTED", "NOT APPLICABLE WITH EVIDENCE"],
        requirements=rows, summary=dict(row_count=len(rows), verified_count=0, verified_percent=0,
            statuses=dict(Counter(row["actual_status"] for row in rows)), unverified_ids=[row["requirement_id"] for row in rows],
            owner_approval_ids="Per-action review incomplete; do not interpret as no dependencies"))
    if OUTPUT.exists():
        raise SystemExit("Existing reviewed matrix retained. Generate to a new versioned output before merging fresh source inventories.")
    OUTPUT.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(dict(rows=len(rows), kinds=dict(Counter(row["decomposition_kind"] for row in rows)))))


if __name__ == "__main__":
    main()
