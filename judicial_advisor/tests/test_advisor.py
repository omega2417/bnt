import json
import re
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from advisor import conformity as cf
from advisor import experiment, report, tables, validation
from advisor.engine import CRITERIA, InputError, assess, load
from advisor.ledger import Ledger, affected, trace
from advisor.web import Handler

urlopen = build_opener(ProxyHandler({})).open


def facts(value="yes", source="арк. 1", **over):
    f = {k: {"value": value, "source": source} for k in CRITERIA}
    f.update({k: {"value": v, "source": source} for k, v in over.items()})
    return {"facts": f}


class Engine(unittest.TestCase):
    def test_signals(self):
        self.assertEqual(assess(facts())["signal"], "no_issues")
        self.assertEqual(assess({})["signal"], "evidence_gaps")
        self.assertEqual(assess(facts(R2="no"))["signal"], "defects")
        self.assertEqual(assess(facts(S1="no"))["signal"], "critical_defects")

    def test_claim_without_source_is_gap(self):
        self.assertEqual(assess(facts("no", ""))["signal"], "evidence_gaps")

    def test_combination_is_critical(self):
        r = assess(facts(R1="no", R2="no"))
        self.assertEqual(r["signal"], "critical_defects")
        self.assertIn("K1", [d["id"] for d in r["derived"]])

    def test_threshold_lowers_severity_only_when_proven(self):
        self.assertEqual(assess(facts(E1="no", S1="no"))["signal"], "defects")
        case = facts(S1="no")
        case["facts"]["E1"] = {"value": "no", "source": ""}
        self.assertEqual(assess(case)["signal"], "critical_defects")

    def test_unproven_threshold_is_not_clean(self):
        self.assertEqual(assess(facts(E1="unknown"))["signal"], "evidence_gaps")

    def test_bad_input_rejected(self):
        for bad in ([], {"facts": []}, {"facts": {"ZZ": {}}}, {"facts": {"L1": "yes"}},
                    {"facts": {"L1": {"value": "maybe"}}}, {"facts": {"L1": {"source": 5}}}):
            with self.assertRaises(InputError):
                assess(bad)

    def test_never_recommends_outcome(self):
        # Поза дисклеймером не має бути порад щодо результату справи.
        for case in load("cases"):
            r = assess(validation.case_input(case))
            r.pop("boundary")
            self.assertIsNone(re.search(r"задовольнити|відхилити|відмовити у позові",
                                        json.dumps(r, ensure_ascii=False)))


class Records(unittest.TestCase):
    def test_trace_to_approver(self):
        led = Ledger()
        led.append("system_change", version="1", approved_by="А")
        led.append("automated_operation", person_id=5, version="1", outcome="register")
        self.assertEqual(trace(led, 5)["change"]["approved_by"], "А")
        self.assertIsNone(trace(led, 6)["version"])
        self.assertEqual(affected(led, "1"), [5])

    def test_tampering(self):
        for name, (plain, anchored, total) in validation.tamper().items():
            self.assertEqual(anchored, total, name)
            if name in ("Обрізання кінця", "Повне переписування адміністратором"):
                self.assertEqual(plain, 0, name)
            else:
                self.assertEqual(plain, total, name)


class Conformity(unittest.TestCase):
    RECORD = {f: "x" for f in cf.RECORD_FIELDS} | {"author": "А", "approved_by": "Б"}

    def test_gate(self):
        self.assertTrue(cf.release_gate(self.RECORD, cf.rule_v2)["released"])
        self.assertFalse(cf.release_gate(self.RECORD, cf.rule_v1)["released"])
        self.assertFalse(cf.release_gate(self.RECORD | {"exceptions": ""}, cf.rule_v2)["released"])
        self.assertFalse(cf.release_gate(self.RECORD | {"author": "Б"}, cf.rule_v2)["released"])

    def test_all_mutants_caught(self):
        self.assertEqual(cf.mutation_score()["missed"], [])


class Validation(unittest.TestCase):
    def test_manuscript_table1(self):
        self.assertTrue(validation.table1_check()["match"])

    def test_properties(self):
        self.assertEqual(validation.properties(500)["failures"], {})

    def test_experiment_reproducible(self):
        self.assertEqual(experiment.run(), experiment.run())

    def test_kappa(self):
        a = {"L1": "yes", "L2": "no", "L3": "yes", "D1": "no"}
        self.assertEqual(validation.kappa(a, a), 1.0)
        self.assertAlmostEqual(validation.kappa(a, a | {"L1": "no"}), 0.5)

    def test_data_integrity(self):
        src, practice = load("sources"), load("practice")
        for s in src["sources"].values():
            self.assertIn(s["level"], src["levels"])
        for c in load("cases"):
            self.assertIn(c["source"], src["sources"])
            for g in c["grounds"]:
                self.assertIn(g["criterion"], CRITERIA)
                self.assertEqual(g["base"] is None,
                                 CRITERIA[g["criterion"]]["origin"] == "extension")
        for r in practice["rows"]:
            self.assertEqual(len(r["cells"]), len(practice["columns"]))
        for c in practice["columns"]:
            self.assertTrue(set(c["source"]) <= set(src["sources"]))

    def test_committed_report_is_current(self):
        path = Path(__file__).parents[1] / "reports" / "validation_report.md"
        self.assertEqual(path.read_text(encoding="utf-8"), report.markdown(validation.run_all()))

    def test_english_translation_is_complete(self):
        en = load("en")
        self.assertEqual(set(en["criteria"]), set(CRITERIA))
        self.assertEqual(set(en["mutants"]), set(cf.MUTANTS))
        self.assertEqual(set(en["scenarios"]), {s["name"] for s in cf.SCENARIOS})
        built = tables.build(validation.run_all())
        self.assertEqual(len(built), 9)
        for name, (header, rows) in built.items():
            self.assertTrue(rows, name)
            self.assertTrue(all(len(r) == len(header) for r in rows), name)
            self.assertIsNone(re.search("[а-яіїєґ]", str((header, rows)), re.I), name)

    def test_committed_tables_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            tables.write(validation.run_all(), tmp)
            committed = Path(__file__).parents[1] / "reports" / "tables"
            for f in Path(tmp).iterdir():
                self.assertEqual(f.read_bytes(), (committed / f.name).read_bytes(), f.name)


class Web(unittest.TestCase):
    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_api(self):
        body = json.dumps(facts(S1="no")).encode()
        with urlopen(self.url + "/api/assess", body) as r:
            self.assertEqual(json.load(r)["signal"], "critical_defects")
        with self.assertRaises(HTTPError) as e:
            urlopen(self.url + "/api/assess", b"{bad")
        self.assertEqual(e.exception.code, 400)
        e.exception.close()


if __name__ == "__main__":
    unittest.main()
