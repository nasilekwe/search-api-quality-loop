import copy
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
import quality_loop as q

class ReplayTests(unittest.TestCase):
    def test_demo_block_and_alert_classes(self):
        output = q.evaluate(q.demo())
        self.assertEqual(output["decision"], "block")
        self.assertEqual({x["check"] for x in output["alerts"]}, {
            "contract", "top3_retention", "latency", "cost"})

    def test_control_reordering_passes(self):
        self.assertEqual(q.evaluate(q.demo()[:1])["decision"], "pass")

    def test_empty_control_passes(self):
        self.assertEqual(q.evaluate(q.demo()[3:])["decision"], "pass")

    def test_quality_only_requests_review(self):
        self.assertEqual(q.evaluate(q.demo()[2:3])["decision"], "review")

    def test_fingerprint_determinism(self):
        self.assertEqual(q.evaluate(q.demo()), q.evaluate(q.demo()))
        ids = [a["id"] for a in q.evaluate(q.demo())["alerts"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_baseline_invalid_is_input_error(self):
        case = copy.deepcopy(q.demo()[0])
        case["baseline"]["response"] = {}
        with self.assertRaises(ValueError):
            q.evaluate([case])

    def test_bool_is_not_valid_position(self):
        payload = q.response("a")
        payload["organic_results"][0]["position"] = True
        self.assertTrue(q.contract(payload))

    def test_additive_fields_compatible(self):
        payload = q.response("a")
        payload["extra"] = {"new": True}
        self.assertFalse(q.contract(payload))

    def test_report_only_and_gate_exit(self):
        for args, code in [([], 2), (["--report-only"], 0)]:
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(q.main(args), code)
                self.assertEqual(json.loads(out.getvalue())["decision"], "block")

    def test_missing_fixture_returns_3(self):
        with redirect_stderr(io.StringIO()) as error:
            self.assertEqual(q.main(["--fixtures", "there-is-no-replay-file.json"]), 3)
            self.assertIn("invalid replay", error.getvalue())

if __name__ == "__main__":
    unittest.main(verbosity=2)
