import copy
import json
from pathlib import Path
import tempfile
import unittest

from budget_estimates import budget_candidate
from price_validation import EvidenceError
from update_prices import audit


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "json").mkdir()
        self.path = self.root / "json" / "nut.json"
        self.original = {"meta": {"scriptFile": "nut.groovy"}, "M3": {"diameter": 3, "price": 0.01, "source": "https://commonwealthrobotics.com"}, "M4": {"diameter": 4}}
        self.path.write_text(json.dumps(self.original))
        self.write("price_sources.json", [])
        self.record = {"file": "nut.json", "option": "M3", "source": "https://www.mcmaster.com/hex-nuts/", "source_kind": "category", "price": 0.25, "currency": "USD", "price_kind": "estimate", "unit": "one nut", "basis": "Planning allowance, not a supplier quote", "assumptions": "M3 coarse-thread steel hex nut; select final finish and package", "checked_at": "2027-01-02T00:00:00+00:00"}

    def write(self, filename, value):
        (self.root / filename).write_text(json.dumps(value))

    def records(self, record):
        return [(record, "budget_test.json[0]")]

    def test_explicit_budget_schema(self):
        candidate = budget_candidate(self.records(self.record))
        self.assertEqual(candidate["price"], 0.25)
        self.assertEqual(candidate["price_kind"], "estimate")
        self.assertEqual(candidate["source_kind"], "category")

    def test_invalid_estimates_rejected(self):
        changes = [{"price": p} for p in (True, 0, -1, float("nan"), float("inf"), "$1")]
        changes += [{"currency": "EUR"}, {"price_kind": "verified"}, {"source_kind": "unknown"}, {"source": "https://commonwealthrobotics.com"}, {"source": "https://www.commonwealthrobotics.com"}, {"source": "https://https://example.com"}, {"checked_at": "2027-01-02"}]
        changes += [{field: " "} for field in ("unit", "basis", "assumptions", "checked_at")]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(EvidenceError):
                budget_candidate(self.records({**self.record, **change}))

    def test_duplicate_estimates_rejected(self):
        with self.assertRaises(EvidenceError):
            budget_candidate(self.records(self.record) * 2)

    def test_estimates_require_opt_in_and_dry_run_does_not_write(self):
        self.write("budget_test.json", [self.record])
        report = audit(self.root, apply=True)
        self.assertEqual(report["summary"]["changed_options"], 0)
        self.assertEqual(json.loads(self.path.read_text()), self.original)
        report = audit(self.root, include_estimates=True)
        self.assertEqual(report["summary"]["estimated_prices"], 1)
        self.assertEqual(report["summary"]["changed_options"], 1)
        self.assertEqual(json.loads(self.path.read_text()), self.original)

    def test_apply_preserves_geometry_and_meta(self):
        self.write("budget_test.json", [self.record])
        report = audit(self.root, apply=True, include_estimates=True)
        expected = copy.deepcopy(self.original)
        expected["M3"].update(source=self.record["source"], price=self.record["price"])
        self.assertEqual(json.loads(self.path.read_text()), expected)
        entry = report["options"][0]
        self.assertEqual(entry["price_status"], "estimate")
        self.assertEqual(entry["source_kind"], "category")
        self.assertEqual(entry["budget"]["unit"], "one nut")
        self.assertEqual(report["summary"]["unverified_prices"], 2)
        self.assertEqual(report["summary"]["unclassified_prices"], 1)

    def test_missing_source_and_price_filled(self):
        self.record["option"] = "M4"
        self.write("budget_test.json", [self.record])
        audit(self.root, apply=True, include_estimates=True)
        after = json.loads(self.path.read_text())
        self.assertEqual(after["M4"]["price"], 0.25)
        self.assertEqual(after["M4"]["source"], self.record["source"])
        self.assertEqual(after["M4"]["diameter"], 4)

    def test_rerun_retains_estimate_label_without_opt_in(self):
        self.write("budget_test.json", [self.record])
        audit(self.root, apply=True, include_estimates=True)
        report = audit(self.root)
        self.assertEqual(report["summary"]["changed_options"], 0)
        self.assertEqual(report["summary"]["estimated_prices"], 1)
        self.assertEqual(report["options"][0]["budget_status"], "retained_estimate")

    def test_manual_change_is_not_mislabeled_as_curated_estimate(self):
        self.write("budget_test.json", [self.record])
        audit(self.root, apply=True, include_estimates=True)
        data = json.loads(self.path.read_text())
        data["M3"]["price"] = 2
        self.path.write_text(json.dumps(data))
        report = audit(self.root)
        self.assertEqual(report["summary"]["estimated_prices"], 0)
        self.assertEqual(report["options"][0]["price_status"], "unverified")

    def test_estimate_never_replaces_verified_history(self):
        self.write("budget_test.json", [self.record])
        history = {"file": "nut.json", "option": "M3", "status": "verified", "price_verified": True, "price": 3, "checked_at": self.record["checked_at"], "notes": "Historical supplier observation", "evidence_url": "https://example.com/part"}
        self.write("research_test.json", [history])
        report = audit(self.root, apply=True, include_estimates=True)
        self.assertEqual(json.loads(self.path.read_text()), self.original)
        self.assertEqual(report["options"][0]["budget_status"], "not_applicable_verified_product")
        report = audit(self.root, apply=True, include_estimates=True, use_research=True)
        self.assertEqual(json.loads(self.path.read_text())["M3"]["price"], 3)
        self.assertEqual(report["summary"]["estimated_prices"], 0)

    def test_estimate_never_replaces_failed_live_mapping(self):
        self.write("budget_test.json", [self.record])
        mapping = {"file": "nut.json", "option": "M3", "provider": "pololu", "url": "https://www.pololu.com/product/42", "product_id": 42, "currency": "USD", "pack_quantity": 1}
        self.write("price_sources.json", [mapping])
        def fail(url):
            raise OSError("blocked")
        report = audit(self.root, apply=True, include_estimates=True, fetch=fail)
        self.assertEqual(json.loads(self.path.read_text()), self.original)
        self.assertEqual(report["summary"]["options_with_errors"], 1)
        self.assertEqual(report["summary"]["estimated_prices"], 0)

    def test_invalid_budget_cannot_write(self):
        self.write("budget_test.json", [{**self.record, "basis": ""}])
        report = audit(self.root, apply=True, include_estimates=True)
        self.assertEqual(json.loads(self.path.read_text()), self.original)
        self.assertEqual(report["summary"]["options_with_errors"], 1)

    def test_unknown_budget_option_is_reported(self):
        self.write("budget_test.json", [{**self.record, "option": "nonexistent"}])
        report = audit(self.root, apply=True, include_estimates=True)
        self.assertTrue(report["errors"])
        self.assertEqual(json.loads(self.path.read_text()), self.original)

    def test_conflicting_verified_source_keeps_price(self):
        self.write("budget_test.json", [self.record])
        history = {"file": "nut.json", "option": "M3", "status": "verified", "source_verified": True, "source": "https://example.com/exact-part", "checked_at": self.record["checked_at"], "notes": "Exact product link", "evidence_url": "https://example.com/exact-part"}
        self.write("research_test.json", [history])
        report = audit(self.root, apply=True, include_estimates=True)
        self.assertEqual(json.loads(self.path.read_text())["M3"]["price"], 0.01)
        self.assertEqual(report["summary"]["options_with_errors"], 1)


if __name__ == "__main__":
    unittest.main()
