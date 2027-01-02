import copy
import json
from pathlib import Path
import tempfile
import unittest

from validate_vitamin_documentation import metadata_errors, validate


class VitaminDescriptionTests(unittest.TestCase):
    def catalog(self):
        return {
            "meta": {"scriptGit": "https://example.com/generator.git", "scriptFile": "part.groovy", "shaft": "true",
                     "diameter": "Outside diameter in millimetres.", "drive_depth": "Depth of the drive recess in millimetres."},
            "plain": {"diameter": 4},
            "driven": {"diameter": 5, "drive_depth": 2},
        }

    def test_union_includes_parameters_unique_to_later_sizes(self):
        catalog = self.catalog()
        self.assertEqual(metadata_errors(catalog), [])
        del catalog["meta"]["drive_depth"]
        self.assertTrue(metadata_errors(catalog))

    def test_descriptions_use_exact_keys_and_nonempty_strings(self):
        for replacement in ("", "  ", 12, True, {"description": "depth"}):
            catalog = self.catalog()
            catalog["meta"]["drive_depth"] = replacement
            with self.subTest(replacement=replacement):
                self.assertTrue(metadata_errors(catalog))
        catalog = self.catalog()
        catalog["meta"]["driveDepth"] = catalog["meta"].pop("drive_depth")
        self.assertEqual(len(metadata_errors(catalog)), 2)

    def test_reserved_controls_are_not_treated_as_measurements(self):
        catalog = self.catalog()
        before = copy.deepcopy(catalog)
        self.assertEqual(metadata_errors(catalog), [])
        self.assertEqual(catalog, before)
        catalog["meta"]["obsoleteDimension"] = "Removed parameter"
        self.assertTrue(metadata_errors(catalog))

    def test_baseline_detects_changed_size_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "json").mkdir()
            original = self.catalog()
            baseline = root / "baseline.json"
            baseline.write_text(json.dumps({"part.json": original}))
            changed = copy.deepcopy(original)
            changed["plain"]["diameter"] = 10
            (root / "json/part.json").write_text(json.dumps(changed))
            report = validate(root, baseline)
            self.assertTrue(any("size values changed" in error for error in report["errors"]))

    def test_missing_meta_is_reported_instead_of_crashing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "json").mkdir()
            (root / "json/broken.json").write_text('{"size": {"diameter": 3}}')
            self.assertTrue(validate(root)["errors"])

    def test_entire_shipped_catalog_and_four_view_assets_are_complete(self):
        report = validate(Path(__file__).resolve().parents[1])
        self.assertEqual(report["errors"], [])
        self.assertGreater(report["parameter_descriptions"], 0)
        self.assertEqual(report["images"], report["types"] * 4)


if __name__ == "__main__":
    unittest.main()
