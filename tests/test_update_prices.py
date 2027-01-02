import copy
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

import update_prices as updater


def html_product(sku="42", price="19.99", **offer_fields):
    offer = {"@type": "Offer", "price": price, "priceCurrency": "USD", **offer_fields}
    product = {"@type": "Product", "sku": sku, "offers": offer}
    return '<script type="application/ld+json">' + json.dumps(product) + '</script>'


class PriceParsingTests(unittest.TestCase):
    def test_exact_product_not_recommendation(self):
        text = html_product("wrong", "999") + html_product()
        self.assertEqual(updater.jsonld_price(text, {"field": "sku", "value": "42"}), Decimal("19.99"))

    def test_reject_ambiguous_products_and_offers(self):
        with self.assertRaises(updater.EvidenceError):
            updater.jsonld_price(html_product() * 2, {"field": "sku", "value": "42"})
        text = '<script type="application/ld+json">' + json.dumps({"@type": "Product", "sku": "42", "offers": [{"@type": "Offer", "price": "1", "priceCurrency": "USD"}] * 2}) + '</script>'
        with self.assertRaises(updater.EvidenceError):
            updater.jsonld_price(text, {"field": "sku", "value": "42"})

    def test_reject_wrong_currency_ranges_and_tiers(self):
        for fields in ({"priceCurrency": "CAD"}, {"@type": "AggregateOffer"}, {"lowPrice": "1"}, {"priceSpecification": {"price": "1"}}, {"eligibleQuantity": {"minValue": 100}}):
            with self.subTest(fields=fields), self.assertRaises(updater.EvidenceError):
                updater.jsonld_price(html_product(**fields), {"field": "sku", "value": "42"})

    def test_price_validation(self):
        for value in (True, None, -1, 0, float("nan"), float("inf"), "1-2", "$3", "1,000"):
            with self.subTest(value=value), self.assertRaises(updater.EvidenceError):
                updater.amount(value)

    def test_reject_malformed_urls(self):
        for url in ("https://https://www.vexrobotics.com/276-4840.html", "https://", "ftp://example.com/a", "https://user:password@example.com/", "https://example.com/a b", None):
            with self.subTest(url=url), self.assertRaises(updater.EvidenceError):
                updater.valid_url(url)

    def test_duplicate_json_keys(self):
        with self.assertRaises(updater.EvidenceError):
            updater.loads('{"price":1,"price":2}')

    def shopify(self, **changes):
        mapping = {"provider": "shopify", "url": "https://example.com/products/bearing.js", "product_id": 10, "variant_id": 20, "currency": "USD", "pack_quantity": 4, **changes}
        product = {"id": 10, "price": 999999, "variants": [{"id": 19, "price": 999999}, {"id": 20, "price": 1999}]}
        calls = []
        def fetch(url):
            calls.append(url)
            return json.dumps({"currency": "USD"} if url.endswith("/cart.js") else product)
        return mapping, product, updater.FetchCache(fetch), calls

    def test_shopify_exact_variant_and_pack_conversion(self):
        mapping, product, cache, calls = self.shopify()
        self.assertEqual(updater.live_price(mapping, cache), 4.9975)
        self.assertEqual(updater.live_price(mapping, cache), 4.9975)
        self.assertEqual(len(calls), 2)

    def test_shopify_wrong_product_variant_and_quantity(self):
        for changes in ({"product_id": 11}, {"variant_id": 21}, {"pack_quantity": 0}, {"pack_quantity": True}, {"currency": "EUR"}):
            mapping, product, cache, _ = self.shopify(**changes)
            with self.subTest(changes=changes), self.assertRaises(updater.EvidenceError):
                updater.live_price(mapping, cache)

    def test_shopify_currency_and_ambiguous_variant(self):
        for currency in ("CAD", "EUR"):
            mapping, product, cache, _ = self.shopify()
            product["currency"] = currency
            with self.assertRaises(updater.EvidenceError):
                updater.live_price(mapping, cache)
        mapping, product, cache, _ = self.shopify()
        product["variants"].append(product["variants"][1])
        with self.assertRaises(updater.EvidenceError):
            updater.live_price(mapping, cache)

    def test_fetch_failure_cached(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise OSError("blocked")
        cache = updater.FetchCache(fetch)
        for _ in range(2):
            with self.assertRaises(updater.EvidenceError):
                cache.get("https://example.com/product")
        self.assertEqual(len(calls), 1)

    def test_pololu_requires_matching_sku_and_url(self):
        mapping = {"provider": "pololu", "url": "https://www.pololu.com/product/42", "product_id": 42, "currency": "USD", "pack_quantity": 1}
        self.assertEqual(updater.live_price(mapping, updater.FetchCache(lambda _: html_product())), 19.99)
        mapping["product_id"] = 43
        with self.assertRaises(updater.EvidenceError):
            updater.live_price(mapping, updater.FetchCache(lambda _: html_product()))


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "json").mkdir()
        self.hardware = {"meta": {"scriptFile": "part.groovy"}, "small": {"width": 3.5, "price": 1, "source": "https://old.example/part"}, "large": {"width": 8}}
        self.path = self.root / "json" / "bearing.json"
        self.path.write_text(json.dumps(self.hardware))
        self.write("price_sources.json", [])
        self.record = {"file": "bearing.json", "option": "small", "status": "verified", "source": "https://new.example/part", "source_verified": True, "price": 2.5, "price_verified": True, "evidence_url": "https://new.example/part", "checked_at": "2027-01-02T00:00:00+00:00", "notes": "Exact matched product; one piece"}

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data))

    def test_dry_run_and_apply_preserve_other_fields(self):
        self.write("research_test.json", [self.record])
        before = self.path.read_bytes()
        report = updater.audit(self.root, use_research=True)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(report["summary"]["changed_options"], 1)
        updater.audit(self.root, apply=True, use_research=True)
        after = json.loads(self.path.read_text())
        expected = copy.deepcopy(self.hardware)
        expected["small"].update(source=self.record["source"], price=2.5)
        self.assertEqual(after, expected)

    def test_historical_price_requires_explicit_opt_in(self):
        self.write("research_test.json", [self.record])
        updater.audit(self.root, apply=True)
        self.assertEqual(json.loads(self.path.read_text())["small"]["price"], 1)

    def test_unverified_research_does_not_apply(self):
        self.record.update(source_verified=False, price_verified=False)
        self.write("research_test.json", [self.record])
        report = updater.audit(self.root, apply=True, use_research=True)
        self.assertEqual(report["summary"]["changed_options"], 0)

    def test_conflicting_research_retains_original(self):
        other = {**self.record, "price": 8}
        self.write("research_test.json", [self.record, other])
        report = updater.audit(self.root, apply=True, use_research=True)
        self.assertEqual(json.loads(self.path.read_text())["small"]["price"], 1)
        self.assertEqual(report["summary"]["options_with_errors"], 1)

    def test_missing_sources_still_reported(self):
        report = updater.audit(self.root)
        self.assertEqual(report["summary"]["options"], 2)
        large = next(r for r in report["options"] if r["option"] == "large")
        self.assertEqual(large["current"], {})
        self.assertEqual(large["changes"], {})

    def test_network_error_keeps_old_price(self):
        self.write("price_sources.json", [{"file": "bearing.json", "option": "small", "provider": "pololu", "url": "https://www.pololu.com/product/42", "product_id": 42, "currency": "USD", "pack_quantity": 1}])
        def fetch(url):
            raise OSError("HTTP 403")
        report = updater.audit(self.root, apply=True, fetch=fetch)
        self.assertEqual(json.loads(self.path.read_text()), self.hardware)
        self.assertEqual(report["summary"]["options_with_errors"], 1)

    def test_live_price_conflicts_with_historical_price(self):
        self.write("research_test.json", [self.record])
        self.write("price_sources.json", [{"file": "bearing.json", "option": "small", "provider": "pololu", "url": "https://www.pololu.com/product/42", "product_id": 42, "currency": "USD", "pack_quantity": 1}])
        report = updater.audit(self.root, apply=True, use_research=True, fetch=lambda _: html_product())
        self.assertEqual(json.loads(self.path.read_text())["small"]["price"], 1)
        self.assertEqual(report["summary"]["options_with_errors"], 1)

    def test_reject_unknown_options(self):
        self.record["option"] = "missing"
        self.write("research_test.json", [self.record])
        self.assertTrue(updater.audit(self.root)["errors"])

    def test_report_cannot_overwrite_inputs(self):
        with self.assertRaises(SystemExit):
            updater.main(["--root", str(self.root), "--report", str(self.path)])
        self.assertEqual(json.loads(self.path.read_text()), self.hardware)

    def test_empty_repository_is_error(self):
        self.path.unlink()
        self.assertTrue(updater.audit(self.root)["errors"])


if __name__ == "__main__":
    unittest.main()
