"""Offline tests; runnable using stdlib unittest or the project's pytest."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
import generate_synthetic_data as g
import load_employee_data as loader

class SyntheticDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles=g.build_profiles()

    def test_exact_ids_and_contract(self):
        self.assertEqual(len(self.profiles),100)
        self.assertEqual([p["employee_id"] for p in self.profiles],g.ids(1,100))
        self.assertEqual(len({p["employee_name"] for p in self.profiles}),100)
        g.validate(self.profiles)

    def test_reproducibility(self):
        self.assertEqual(g.manifest(self.profiles),g.manifest(g.build_profiles()))

    def test_saved_snapshot(self):
        profiles,manifest=loader.read_fixture(ROOT/"data"/"synthetic")
        self.assertEqual(g.manifest(profiles),manifest)

    def test_exact_filter_sets(self):
        expected=json.loads((ROOT/"tests/fixtures/expected_cases.json").read_text())
        self.assertEqual(g.cases(self.profiles),expected)

    def test_anchor_and_gold_score_controls(self):
        self.assertTrue(g.validate_gold(self.profiles))
        self.assertEqual(len(g.EXPECTED["F01"]),8)

    def test_availability_deferred(self):
        self.assertTrue(all(p["available_capacity_pct"] is None and p["availability_as_of"] is None for p in self.profiles))

    def test_unknown_and_explicit_absence(self):
        absent=next(x for x in self.profiles[10]["skills_json"] if x["skill_code"]=="SQL")
        unknown=next(x for x in self.profiles[11]["skills_json"] if x["skill_code"]=="GENAI_KNOWLEDGE")
        self.assertEqual((absent["level"],absent["evidence_status"]),(0,"DOCUMENTED_ABSENT"))
        self.assertEqual((unknown["level"],unknown["evidence_status"],unknown["evidence_refs"]),(None,"UNKNOWN",[]))

    def reject(self, mutation):
        profiles=copy.deepcopy(self.profiles)
        mutation(profiles)
        with self.assertRaises(ValueError):
            g.validate(profiles)

    def test_duplicate_id(self):
        self.reject(lambda p:p[1].update(employee_id="EMP001"))

    def test_duplicate_skill(self):
        self.reject(lambda p:p[0]["skills_json"].append(p[0]["skills_json"][0]))

    def test_bad_status(self):
        self.reject(lambda p:p[0]["skills_json"][0].update(evidence_status="UNKNOWN"))

    def test_bad_reference(self):
        self.reject(lambda p:p[0]["skills_json"][0].update(evidence_refs=["PROJECT:P999/EVIDENCE:E999"]))

    def test_bad_skill_code(self):
        self.reject(lambda p:p[0]["skills_json"][0].update(skill_code="RANDOM_SKILL"))

    def test_wrong_source_same_type(self):
        p=copy.deepcopy(self.profiles)
        skills=p[0]["skills_json"]
        a,b=next(x for x in skills if x["skill_code"]=="SQL"),next(x for x in skills if x["skill_code"]=="FABRIC_SETUP")
        a["evidence_refs"]=b["evidence_refs"]
        with self.assertRaises(ValueError):
            g.validate(p)

    def test_boolean_is_not_integer(self):
        self.reject(lambda p:p[0].update(total_experience_months=True))

    def test_invalid_month(self):
        self.reject(lambda p:p[0]["projects_json"][0].update(start_month="2026-19"))

    def test_duration_mismatch(self):
        self.reject(lambda p:p[0]["projects_json"][0].update(duration_months=600))

    def test_invalid_availability(self):
        self.reject(lambda p:p[0].update(available_capacity_pct=100))

    def test_unknown_nested_key(self):
        self.reject(lambda p:p[0]["projects_json"][0].update(salary=100))

    def test_relational_round_trip(self):
        # Reconstruct the view contract independently in Python from the exported
        # normalized rows. This is not a SQL Server execution test.
        t=g.relational_rows(self.profiles)
        reconstructed=[]
        for master in t["emp_master"]:
            emp=master["employee_id"]
            p=dict(master)
            project_rows=[r for r in t["emp_projects"] if r["employee_id"]==emp]
            projects=[]
            for pr in project_rows:
                row={k:v for k,v in pr.items() if k!="employee_id"}
                row["evidence_items"]=[{k:v for k,v in e.items() if k not in ("employee_id","project_id")}
                    for e in t["emp_project_evidence"] if e["employee_id"]==emp and e["project_id"]==pr["project_id"]]
                projects.append(row)
            p["projects_json"]=projects
            for field,table,lnk,key in (("skills_json","emp_skills","emp_skill_evidence","skill_code"),
                ("domains_json","emp_domains","emp_domain_evidence","domain_code"),
                ("competencies_json","emp_leadership","emp_leadership_evidence","competency_code")):
                facts=[]
                for f in t[table]:
                    if f["employee_id"]!=emp: continue
                    fact={k:v for k,v in f.items() if k!="employee_id"}
                    fact["evidence_refs"]=[f"PROJECT:{r['project_id']}/EVIDENCE:{r['evidence_id']}" for r in t[lnk]
                        if r["employee_id"]==emp and r[key]==f[key]]
                    facts.append(fact)
                p[field]=facts
            reconstructed.append(p)
        g.validate(reconstructed)
        self.assertEqual(g.manifest(reconstructed),g.manifest(self.profiles))

    def test_retrieval_probe_refs_exist(self):
        by_id={p["employee_id"]:p for p in self.profiles}
        probes=json.loads((ROOT/"tests/fixtures/retrieval_probes.json").read_text())
        self.assertEqual(len(probes),10)
        for probe in probes:
            p=by_id[probe["employee_id"]]
            refs={f"PROJECT:{pr['project_id']}/EVIDENCE:{e['evidence_id']}" for pr in p["projects_json"] for e in pr["evidence_items"]}
            self.assertIn(probe["source_ref"],refs)
            self.assertEqual(probe["dataset_version"],g.VERSION)

    def test_fixture_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            g.write_json(out/"employees.json",self.profiles)
            manifest=g.manifest(self.profiles)
            manifest["snapshot_sha256"]="incorrect"
            g.write_json(out/"manifest.json",manifest)
            with self.assertRaises(loader.LoadError):
                loader.read_fixture(out)

    def test_sql_files_declare_all_objects(self):
        ddl=(ROOT/"database/schema.sql").read_text()
        for table in g.TABLE_FIELDS:
            self.assertIn(f"CREATE TABLE dbo.{table} (",ddl)
        self.assertIn("CREATE VIEW dbo.emp_normalized AS",(ROOT/"database/create_view.sql").read_text())
        self.assertNotIn("DROP TABLE",ddl.upper())

if __name__=="__main__":
    unittest.main()
