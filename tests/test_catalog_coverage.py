"""Consistency checks for the shipped catalog and explicit estimate manifests."""

import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from budget_estimates import budget_candidate, load_budgets
from price_validation import amount, loads, valid_url


ROOT = Path(__file__).resolve().parents[1]


class CatalogCoverageTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {
            (path.name, option): values
            for path in (ROOT / "json").glob("*.json")
            for option, values in loads(path.read_text()).items()
            if option != "meta"
        }
        self.verified = {
            (record["file"], record["option"])
            for path in ROOT.glob("research_*.json")
            for record in loads(path.read_text())
            if record.get("price_verified") is True
        }
        errors = []
        self.budgets = load_budgets(ROOT, errors)
        self.assertFalse(errors)

    def test_all_catalog_options_have_supplier_and_positive_price(self):
        self.assertTrue(self.catalog)
        for key, record in self.catalog.items():
            with self.subTest(option=key):
                valid_url(record["source"])
                self.assertNotIn("commonwealthrobotics.com", urlsplit(record["source"]).hostname)
                self.assertGreater(amount(record["price"]), 0)
                self.assertNotEqual(record["price"], 0.01)

    def test_estimates_exactly_cover_options_without_verified_prices(self):
        self.assertEqual(set(self.catalog) - self.verified, set(self.budgets))
        for key, records in self.budgets.items():
            with self.subTest(option=key):
                record = budget_candidate(records)
                self.assertEqual(self.catalog[key]["source"], record["source"])
                self.assertEqual(self.catalog[key]["price"], record["price"])

    def test_live_mappings_do_not_overlap_budget_estimates(self):
        mappings = json.loads((ROOT / "price_sources.json").read_text())
        keys = [(m["file"], m["option"]) for m in mappings]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(set(keys).issubset(self.catalog))
        self.assertFalse(set(keys) & self.budgets.keys())


if __name__ == "__main__":
    unittest.main()
