"""Upgrade the canonical register from the preserved November 21 source inventory.

Read source PDF blocks, preserve every disposition and prior requirement ID, and
never infer passing tests from source-code presence. Existing verified execution
rows retain their evidence; source assertions start conservatively unverified.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "docs/requirements/atomic-completion-2026-11-21.json"
BASE = "78bb357"
SRS_MODULE = {1:25,2:1,3:2,4:3,5:4,6:5,7:6,8:8,9:9,10:10,11:11,12:12,13:13,14:14,15:15,16:16,17:17,18:18,19:19,20:20,21:21,22:22,23:23,24:24,25:24,26:25,27:25,28:25,29:25,30:25}
PHASE = {1:2,2:3,3:10,4:11,5:11,6:5,7:9,8:6,9:7,10:8,11:12,12:12,13:13,14:13,15:14,16:12,17:14,18:14,19:3,20:14,21:7,22:15,23:14,24:15,25:15}
V2_MODULE = {3:24,4:3,6:24,8:24,9:24,11:24,12:7,14:7,15:6,17:25,18:25,19:25,20:25,22:24,23:24,24:24,25:25,26:24,27:24,29:24,31:3,33:10,34:24,35:25,36:24,37:25}
MODULE_NAMES = ["Legal entities","Roles and access","Command Centre","Strategy and goals","KPI","Finance","Funding","Budget and forecast","Agreements","Signing","Tasks","Risk and blockers","CRM and revenue","Procurement","HR","Product portfolio","Compliance","Meetings and decisions","Delegation","Continuity","Document governance","AI","Resources","Architecture and security","QA and acceptance"]
CLASS_NAMES = dict(A="Implemented and verified", B="Implemented but missing verification", C="Partially implemented", D="Not implemented, technically feasible", E="Blocked by owner decision", F="Blocked by external dependency", G="Requires independent review")
IMPLEMENTATION = {1:"doctype/aintrix_entity_profile",2:"lab_governance.py; page/aintrix_access_review",3:"page/aintrix_command",4:"doctype/aintrix_strategic_goal",5:"doctype/aintrix_goal_measurement; page/aintrix_kpi_portfolio",6:"financial_import.py; ledger_reconciliation.py; page/aintrix_accounting",7:"doctype/aintrix_funding_request; lab_governance.py",8:"doctype/aintrix_budget_scenario; page/aintrix_budget_inspection",9:"doctype/aintrix_agreement; doctype/aintrix_agreement_revision",10:"doctype/aintrix_mock_signature",11:"mitigation.py; native Task/Project",12:"doctype/aintrix_operations_issue; mitigation.py",13:"crm_audit.py; page/aintrix_crm",14:"doctype/aintrix_vendor_review; page/aintrix_procurement",15:"lab_commercial.py; page/aintrix_organization; native Employee/Department",16:"native Project; page/aintrix_operations (no complete product model)",17:"doctype/aintrix_compliance_obligation; doctype/aintrix_compliance_reminder",18:"doctype/aintrix_meeting_record (no complete decision register)",19:"lab_governance.py (deny-only, no real delegation policy)",20:"continuity.py; doctype/aintrix_continuity_record",21:"registry_files.py; registry_export.py; doctype/aintrix_agreement_revision",22:"page/aintrix_command; doctype/aintrix_summary_audit",23:"calendar_capacity.py; person_capacity.py; doctype/aintrix_capacity_allocation",24:"infra/docker; site_security.py; registry_files.py",25:"infra/scripts; apps/aintrix_os/aintrix_os/**/test_*.py"}
STATE = dict(A="ENGINEERING VERIFIED",B="NOT TESTED",C="PARTIALLY IMPLEMENTED",D="NOT IMPLEMENTED",E="BLOCKED BY APPROVAL",F="BLOCKED BY EXTERNAL DEPENDENCY",G="INDEPENDENT REVIEW PENDING")
SPLITS = {
 "SRS-CLAUSE-0005":["Corporate structure| Each venture is a separately incorporated legal entity.","Group Authority| Exactly two privileged accounts: Group CEO and Managing Director.","Group visibility| Both accounts have visibility across all ventures.","High-value approvals| Both Group Authority accounts must jointly approve transactions above a configured threshold.","Digital signing| eMudhra is the preferred provider, subject to technical and commercial verification.","Financial software| Excel initially, with a controlled central database.","Legal templates| Aintrix CEO maintains and approves templates and amendments."],
 "SRS-CLAUSE-0020":["corporate profile","statutory identifiers","directors","authorised signatories","bank accounts","financial records","agreements","compliance obligations"],
 "SRS-CLAUSE-0057":["role","department","project","legal entity"],
 "SRS-CLAUSE-0130":["financial","operational","leadership","product performance"],
 "SRS-CLAUSE-0162":["consolidated","company-level information"],
 "SRS-CLAUSE-0173":["PostgreSQL must hold the controlled records","who submitted it","when it was submitted","which period it covers","whether it was approved"],
 "SRS-CLAUSE-0329":["blocker","risk","incident"],
 "SRS-CLAUSE-0366":["booked revenue","invoiced revenue","cash received"],
 "SRS-CLAUSE-0380":["quotation comparison","approval before commitment"],
 "SRS-CLAUSE-0416":["progress","spending","business potential"],
 "SRS-CLAUSE-0438":["send reminders before due dates","escalate overdue obligations"],
 "SRS-CLAUSE-0439":["Compliance dates and requirements must be reviewed","must not independently determine that a company has no filing obligation"],
 "SRS-CLAUSE-0477":["operational approval","financial approval","legal signing authority"],
 "SRS-CLAUSE-0517":["Executed agreements","critical financial evidence"],
 "SRS-CLAUSE-0518":["data export","controlled archival"],
 "SRS-CLAUSE-0536":["data","reasoning"],
 "SRS-CLAUSE-0559":["entity-level isolation","group-level consolidation","without merging legal identities"],
 "SRS-CLAUSE-0584":["transaction imports","duplicate detection","approval thresholds","reconciliation","adjustment records"],
 "SRS-CLAUSE-0588":["authentication","authorisation","session handling","file access","common application vulnerabilities"],
 "SRS-CLAUSE-0689":["approval","execution process"],
}


def text(value):
    return " ".join(value.split())


def operands(quote):
    # Preserve complete relationships/conditions in the quoted parent. An operand
    # is a separate assertion of that parent, not a newly inferred business rule.
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])|\s*;\s*", quote)
    result = []
    for part in parts:
        if "," in part:
            result.extend(re.split(r",\s*(?:and\s+)?|\s+and\s+(?=[^,]+$)", part))
        elif " + " in part and not re.search(r"ERPNext|Frappe|MariaDB|Redis", part):
            result.extend(part.split(" + "))
        else:
            result.append(part)
    return [p.strip(" •-;.") for p in result if p.strip(" •-;.")]


def classify(quote, source, module):
    low = quote.lower()
    if re.search(r"independent.*(audit|review)|penetration|user acceptance|human uat|test the system before launch|professionally validated|ca, cs or legal professional",low):
        return "G", "Authorized independent/business reviewer evidence is required; prepare technical evidence only."
    if re.search(r"emudhra|provider.*(pricing|sla|commercial)|accredited esign|stamp duty|registration costs",low):
        return "F", "Real provider/legal arrangements are external; mock adapters remain permitted."
    if (source == "SRS" and re.search(r"§29(?:$|\.)",quote)) or re.search(r"each venture is a separately incorporated legal entity|exactly two|both accounts have|both receive group|group authority persons approve|jointly approve|configured threshold|threshold.*configured by|authorised signator|authorized signator|approves templates|publish.*approved template|approved chart|consolidation.*(approved|sign-off)|eliminate inter.company|approved budget|statutory.*responsibility",low):
        return "E", "Resolve the applicable recorded owner/ADR-0002/0003/0004/legal decision before activating this governed action. Synthetic independent interfaces remain allowed."
    if re.search(r"hiring pipeline|interview records|onboarding|performance reviews|decision id|alternatives considered|retention classification|download history|expected monthly collections|cash runway",low):
        return "D", "Dependency-ready synthetic engineering; no approved targets, statutory dates or real communications may be inferred."
    return "C", "Inspect existing module foundation, complete the source assertion and map an executed acceptance/negative test."


def main():
    raw = subprocess.check_output(["git","show",f"{BASE}:docs/requirements/atomic-completion-2026-11-21.json"],cwd=ROOT)
    old = json.loads(raw)
    current=json.loads(REGISTER.read_text(encoding="utf-8"))
    if current.get("register_milestones"):
        raise SystemExit("Reviewed milestone evidence retained; create a versioned source delta instead of regenerating this register.")
    if current.get("schema_version") != 1 and "--refresh" not in sys.argv:
        raise SystemExit("Reviewed canonical schema already upgraded; refusing to overwrite it.")
    requirements, inventory, aliases = [], [], {}

    def add(identifier, quote, operand, source, module, source_id, citation, bbox=None):
        assert operand in quote or text(operand) in text(quote), (identifier,operand)
        completion, dependency = classify(operand if len(quote)>160 and operand!=quote else quote,source,module)
        requirement = dict(requirement_id=identifier,source={"document":source,"reference":citation,"source_unit":source_id,"assertion_operand":operand},
            phase=PHASE[module],module=f"M{module:02} {MODULE_NAMES[module-1]}",
            expected_behavior=f"Verify this source assertion independently for: {operand}",
            existing_implementation=IMPLEMENTATION[module]+"; module foundation only, exact assertion verification is not inherited.",
            missing_functionality=dependency,dependency=dependency,
            authorization_requirement="Explicit Company/resource/action/state; synthetic lab only. Business and technical authority remain separate.",
            required_test="Assert the quoted behavior/operand against persisted records; include applicable denied API, export, private File and worker paths.",
            evidence_path=["docs/requirements/closure-audit-2026-11-21.json","docs/engineering/atomic-execution-2026-11-21.md"],
            classification=completion,completion_state=STATE[completion],source_review_complete=True,
            implementation_verified=False,remaining_action=dependency)
        if bbox: requirement["source"]["bbox"]=bbox
        requirements.append(requirement)
        aliases.setdefault(source_id,[]).append(identifier)

    # Preserve the source inventory with explicit context vs assertion dispositions.
    for parent in old["requirements"]:
        if not parent["requirement_id"].startswith("SRS-CLAUSE-"):continue
        identifier=parent["requirement_id"]
        context,separator,quote=parent["required_behavior"].partition(" — ")
        if not separator:quote=parent["required_behavior"];context=""
        section=re.search(r"§(\d+(?:\.\d+)*)",parent["srs_reference"]).group(1)
        module=7 if section in ("7.4","7.5") else SRS_MODULE[int(section.split(".")[0])]
        case=re.match(r"(\d+)\. ",quote)
        if case and section=="28":
            module={1:2,2:2,3:2,4:6,5:3,6:7,7:7,8:6,9:6,10:7,11:8,12:8,13:9,14:9,15:10,16:17,17:12,18:13,19:18,20:14,21:20,22:24,23:2,24:3,25:2}[int(case[1])]
        if case and section=="29":module={1:1,2:7,3:10,4:6,5:6,6:17,7:10,8:1,9:8,10:17,11:24}[int(case[1])]
        disposition="ASSERTIONS"
        reason=""
        if identifier in ("SRS-CLAUSE-0440",):
            disposition="CONTEXT";reason="Explicitly suggested cadence; no schedule or owner approval inferred. Configurable meeting data requirements remain active."
        elif len(quote)<4 or (not re.search(r"must|should|shall|cannot|never|required|support|create|verify|test|store|record",quote,re.I) and not re.match(r"(?:- |\d+\. )",quote) and identifier not in SPLITS and "|" not in quote):
            disposition="CONTEXT";reason="Heading, explanatory rationale or descriptive context; retained, not silently counted as a tested behavior."
        inventory.append(dict(source_id=identifier,document="SRS",reference=parent["srs_reference"],context=context,quote=quote,disposition=disposition,reason=reason))
        if disposition=="CONTEXT":aliases[identifier]=[];continue
        pieces=SPLITS.get(identifier)
        if not pieces:
            pieces=operands(quote)
        for index,operand in enumerate(pieces,1):
            add(f"{identifier}-A{index:02}",quote,operand,"SRS",module,identifier,parent["srs_reference"])
            if section=="29":
                requirements[-1].update(classification="E",completion_state=STATE["E"],remaining_action="Obtain the exact owner decision named by this SRS production prerequisite; do not activate it.")

    # PDF text blocks retain table cells/rows rather than treating a page as one requirement.
    diagram_pages={5,7,10,13,16,21,28,30,32}
    for page_number,page in enumerate(pymupdf.open(ROOT/"docs/reference/AINTRIX_OS_Master_Architecture_V2.pdf"),1):
        legacy=f"V2-CLAUSE-{page_number:04}"
        aliases[legacy]=[]
        if page_number in diagram_pages:
            inventory.append(dict(source_id=legacy,document="V2",reference=f"V2 p.{page_number}",quote="Conceptual diagram visually inspected from original PDF.",disposition="CONCEPTUAL",reason="V2 pp.1–2 explicitly make written controls/configuration authoritative; diagram labels/sample data are not extra production requirements. Palette illustrations are superseded by approved AURORA design-system contract.",covered_by=["V2 pp.6,8,11–15,17–20,22,27,29,31,33–36","docs/architecture/design-system-contract.md"]))
            continue
        for block_index,block in enumerate(page.get_text("blocks"),1):
            quote=text(block[4]);source_id=f"V2-P{page_number:02}-B{block_index:02}"
            disposition="ASSERTIONS";reason=""
            if block_index<=3 or quote.startswith(("AINTRIX  /","AINTRIX /","PROPOSED ARCHITECTURE")):
                disposition="CONTEXT";reason="Document header/section title."
            elif re.search(r"^(Component Required properties|Area Required behavior|Phase Modules|Module Approach Core capability|State / transition Authoritative action|Pipeline stage Required checks|Surface / role Operational register|Layer Implementation contract|Token Value Allowed usage|Journey stage Screen content|Gate Required evidence)",quote):
                disposition="CONTEXT";reason="Table column headings, not a business behavior."
            elif page_number in (1,2,37) or (len(quote.split())<7 and not re.search(r"must|never|no |≥|≤|→|≠|\d+s",quote,re.I)):
                disposition="CONTEXT";reason="Guide/reference/heading; business decision register prerequisites remain in SRS §29."
            elif page_number in (6,26,28,29) and re.search(r"#[0-9A-Fa-f]{6}|Ink/paper/brass/emerald Private palette",quote):
                disposition="SUPERSEDED";reason="Approved AURORA palette/design-system contract supersedes these proposed color choices; shared semantics/accessibility constraints remain active elsewhere."
            inventory.append(dict(source_id=source_id,document="V2",reference=f"V2 p.{page_number} block {block_index}",quote=quote,bbox=list(block[:4]),disposition=disposition,reason=reason))
            if disposition!="ASSERTIONS":continue
            for index,operand in enumerate(operands(quote),1):
                before=len(requirements)
                add(f"{source_id}-A{index:02}",quote,operand,"V2",V2_MODULE.get(page_number,25),source_id,f"V2 p.{page_number} block {block_index}",list(block[:4]))
                aliases[legacy].append(requirements[before]["requirement_id"])

    # These are independently requested implementation behaviors, not another SRS.
    scope_gaps={"EXEC-04-001":"Rejected parser/schema attempts have no durable lifecycle yet.","EXEC-04-014":"Malformed/schema/formula failure attempts are not retained yet.","EXEC-04-015":"Import status summaries omit rejected-source attempts.","EXEC-04-023":"Only exact accounting-field diagnostics exist; source reference/counterparty matching is not established."}
    for row in old["requirements"]:
        if not row["requirement_id"].startswith("EXEC-"):continue
        complete=row["verified_in_this_execution"] and row["requirement_id"] not in scope_gaps
        existing_unverified={"EXEC-05-002","EXEC-05-008","EXEC-05-009","EXEC-05-010","EXEC-05-011","EXEC-05-013","EXEC-06-003","EXEC-06-004","EXEC-06-005","EXEC-06-006","EXEC-06-007","EXEC-06-008","EXEC-06-009","EXEC-06-010","EXEC-06-012"}
        classification="A" if complete else "B" if row["requirement_id"] in existing_unverified else "C"
        row["authorization_classification"]=row["classification"]
        row.update(classification=classification,completion_state=STATE[classification],implementation_verified=complete,
            source={"document":"Prior completion request","reference":row["srs_reference"],"v2_reference":row["v2_reference"]},
            module=f"Phase {row['phase']} requested behavior",expected_behavior=row["required_behavior"],
            existing_implementation=row["implementation_location"],missing_functionality=scope_gaps.get(row["requirement_id"],"No missing behavior in the previously verified synthetic subset; wider source requirements remain separate." if complete else row["required_missing_test"]),
            dependency=row["approval_dependency"],authorization_requirement=row["authorization_boundary"],required_test=row["existing_test"] or row["required_missing_test"],evidence_path=row["current_evidence"],
            remaining_action="Preserve passing regression; business activation remains separately governed." if complete else scope_gaps.get(row["requirement_id"],"Inspect the existing implementation, implement the missing behavior and run the exact workflow/negative tests."))
        if not complete:row["verified_in_this_execution"]=False
        requirements.append(row)
    counts=Counter(row["classification"] for row in requirements)
    sources=old["sources"]
    for source in sources:assert sha256((ROOT/source["path"]).read_bytes()).hexdigest()==source["sha256"]
    result=dict(schema_version=2,date="2026-11-21",canonical=True,register_milestones=[],
        prior_register={"git_revision":BASE,"path":REGISTER.relative_to(ROOT).as_posix(),"sha256":sha256(raw).hexdigest()},
        sources=sources,classification_scheme=CLASS_NAMES,
        coverage="All 24 SRS pages and 37 V2 pages captured. SRS compound clauses and V2 PDF blocks decomposed into separate quoted assertions/operands. Relational/cardinality/workflow constraints retain their full quoted conditions. Conceptual diagrams, explicit context and approved palette supersessions are retained with reasons, outside the active assertion denominator. This is source coverage, not independent business acceptance or product completion.",
        source_inventory=inventory,legacy_source_map=aliases,requirements=requirements,
        summary={"requirement_assertions":len(requirements),"source_units":len(inventory),"classifications":dict(sorted(counts.items())),"verified_percent":round(counts["A"]/len(requirements)*100,4),
                 "denominator":"Every active source assertion plus 280 prior requested behaviors; overlapping source obligations are not unique product features.",
                 "incomplete_ids":[r["requirement_id"] for r in requirements if r["classification"]!="A"],
                 "owner_approval_ids":[r["requirement_id"] for r in requirements if r["classification"]=="E"]},
        dependency_ready_queue=[{"requirement_id":"EXEC-04-014","action":"Retain rejected-source validation evidence without posting or weakening File authorization."},
                                {"requirement_id":"EXEC-04-009","action":"Bounded normalized cross-file duplicate-candidate diagnostics and authorized export."},
                                {"requirement_id":"EXEC-05-006","action":"Explicit synthetic cash forecast inputs, provenance and actual/estimate separation."}],
        previous_runtime_evidence=old["final_runtime"],production_promotion="NO-GO",independent_review="PENDING")
    REGISTER.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"]|{"incomplete_ids":"in register","owner_approval_ids":"in register"}))


if __name__=="__main__":main()
