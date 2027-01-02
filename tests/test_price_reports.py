import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from price_reports import write_csv_report
from update_prices import main


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "json").mkdir()
        (self.root / "json" / "part.json").write_text(json.dumps({"part": {"diameter": 3}}))
        (self.root / "price_sources.json").write_text("[]")

    def test_csv_keeps_estimate_units_and_quoted_notes(self):
        report = {"checked_at": "2027-01-02T00:00:00+00:00", "options": [{"file": "part.json", "option": "part", "price_status": "estimate", "source_kind": "category", "current": {}, "changes": {"source": "https://example.com/belts/", "price": 15}, "errors": [], "budget": {"unit": "1 metre, 10 mm width", "basis": 'Budget, not a "quote"', "assumptions": "Open belt\nCut length"}}]}
        path = self.root / "audit.csv"
        write_csv_report(report, path)
        with path.open(newline="") as f:
            row = list(csv.DictReader(f))[0]
        self.assertEqual(row["unit"], "1 metre, 10 mm width")
        self.assertEqual(row["price_status"], "estimate")
        self.assertEqual(row["result_price"], "15")
        self.assertEqual(row["basis"], 'Budget, not a "quote"')
        self.assertEqual(row["previous_price"], "not provided")
        self.assertNotIn(b"\r\n", path.read_bytes())

    def test_cli_exports_both_formats(self):
        json_path = self.root / "audit.json"
        csv_path = self.root / "audit.csv"
        with contextlib.redirect_stdout(io.StringIO()):
            status = main(["--root", str(self.root), "--report", str(json_path), "--csv-report", str(csv_path)])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(json_path.read_text())["summary"]["options"], 1)
        with csv_path.open(newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 1)

    def test_report_paths_cannot_overwrite_budget_inputs_or_each_other(self):
        path = self.root / "budget_test.json"
        path.write_text("[]")
        for args in (["--csv-report", str(path)], ["--report", str(path)], ["--report", str(self.root / "same.json"), "--csv-report", str(self.root / "same.json")]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["--root", str(self.root), *args])
        self.assertEqual(path.read_text(), "[]")

    def test_new_report_cannot_use_reserved_input_names(self):
        for filename in ("budget_preview.json", "research_preview.json", "json/report.json"):
            with self.subTest(filename=filename), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["--root", str(self.root), "--report", str(self.root / filename)])


if __name__ == "__main__":
    unittest.main()
