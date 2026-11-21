"""Source-coverage and evidence integrity checks for the one canonical register."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[2]


class RegisterCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((ROOT/"docs/requirements/atomic-completion-2026-11-21.json").read_text(encoding="utf-8"))
        raw=subprocess.check_output(["git","show","78bb357:docs/requirements/atomic-completion-2026-11-21.json"],cwd=ROOT)
        cls.previous=json.loads(raw)
        assert hashlib.sha256(raw).hexdigest()==cls.data["prior_register"]["sha256"]

    def test_all_previous_source_units_and_request_ids_remain_traceable(self):
        aliases=self.data["legacy_source_map"]
        old_sources={r["requirement_id"] for r in self.previous["requirements"] if "CLAUSE" in r["requirement_id"]}
        self.assertEqual(set(aliases)&old_sources,old_sources)
        requested={r["requirement_id"] for r in self.previous["requirements"] if r["requirement_id"].startswith("EXEC-")}
        self.assertEqual({r["requirement_id"] for r in self.data["requirements"] if r["requirement_id"].startswith("EXEC-")},requested)

    def test_source_assertions_are_covered_and_operands_are_not_invented(self):
        units={row["source_id"]:row for row in self.data["source_inventory"]}
        references=Counter()
        for row in self.data["requirements"]:
            source=row["source"]
            if "source_unit" not in source:continue
            unit=units[source["source_unit"]]
            self.assertIn(source["assertion_operand"],unit["quote"])
            references[unit["source_id"]]+=1
        for unit in units.values():
            if unit["disposition"]=="ASSERTIONS":self.assertGreater(references[unit["source_id"]],0)
            else:self.assertTrue(unit["reason"])

    def test_classes_counts_ids_and_evidence(self):
        rows=self.data["requirements"]
        self.assertEqual(len({r["requirement_id"] for r in rows}),len(rows))
        self.assertEqual(dict(sorted(Counter(r["classification"] for r in rows).items())),self.data["summary"]["classifications"])
        self.assertEqual(self.data["summary"]["requirement_assertions"],len(rows))
        for row in rows:
            self.assertIn(row["classification"],"ABCDEFG")
            for field in ("source","phase","module","expected_behavior","existing_implementation","missing_functionality","dependency","authorization_requirement","required_test","evidence_path","completion_state","remaining_action"):
                self.assertTrue(row[field],(row["requirement_id"],field))
            if row["classification"]=="A":
                self.assertTrue(row["implementation_verified"])
                self.assertTrue(row["existing_test"])
                self.assertTrue(row["evidence_path"])
        self.assertEqual(set(self.data["summary"]["incomplete_ids"]),{r["requirement_id"] for r in rows if r["classification"]!="A"})

    def test_source_hashes_and_all_document_pages(self):
        for source in self.data["sources"]:
            self.assertEqual(hashlib.sha256((ROOT/source["path"]).read_bytes()).hexdigest(),source["sha256"])
        for kind,pages in (("SRS",24),("V2",37)):
            import re
            captured={int(re.search(r"p\.(\d+)",unit["reference"])[1]) for unit in self.data["source_inventory"] if unit["document"]==kind}
            self.assertEqual(captured,set(range(1,pages+1)))


if __name__=="__main__":unittest.main(verbosity=2)
