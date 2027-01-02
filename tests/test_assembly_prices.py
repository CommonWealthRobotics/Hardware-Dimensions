"""Verified assembly pricing using saved supplier responses and failure cases."""

import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest

from update_prices import EvidenceError, FetchCache, audit, live_price
from price_reports import write_csv_report

ROOT = Path(__file__).resolve().parents[1]


class AssemblyPriceTests(unittest.TestCase):
    def setUp(self):
        self.mapping = next(r for r in json.loads((ROOT / 'price_sources.json').read_text())
                            if r['file'] == 'microbit.json' and r['option'] == 'joystickBitV2Kit')
        self.kit, self.board = self.mapping['components']
        self.cart = 'https://shop.elecfreaks.com/cart.js'
        fixtures = ROOT / 'controller_reference'
        self.responses = {
            self.kit['url']: (fixtures / 'manufacturer_recommendations_public.json').read_text(),
            self.cart: (fixtures / 'manufacturer_cart_public.json').read_text(),
            self.board['url']: (fixtures / 'price_sparkfun_DEV-17287.html').read_text(),
        }

    def price(self):
        return live_price(self.mapping, FetchCache(self.responses.__getitem__))

    def product(self):
        document = json.loads(self.responses[self.kit['url']])
        product = next(p for p in document['products'] if p['id'] == self.kit['product_id'])
        return document, product

    def test_saved_evidence_complete_total(self):
        self.assertEqual(self.price(), 32.4)
        self.assertEqual(live_price(self.kit, FetchCache(self.responses.__getitem__)), 15.9)
        self.assertEqual(live_price(self.board, FetchCache(self.responses.__getitem__)), 16.5)
        evidence = json.loads((ROOT / 'controller_reference/manufacturer_kit_price_evidence.json').read_text())
        self.assertEqual(self.product()[1], evidence)

    def test_quantities_and_pack_normalization(self):
        self.kit['quantity'] = 3
        self.board['pack_quantity'] = 2
        self.mapping['pack_quantity'] = 2
        self.assertEqual(self.price(), 27.975)

    def test_report_preserves_both_component_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'json').mkdir()
            (root / 'json/microbit.json').write_text(json.dumps({'joystickBitV2Kit': {'price': 32.4}}))
            (root / 'price_sources.json').write_text(json.dumps([self.mapping]))
            report = audit(root, fetch=self.responses.__getitem__)
            self.assertEqual(report['options'][0]['source_kind'], 'assembly_reference')
            target = root / 'audit.csv'
            write_csv_report(report, target)
            with target.open(newline='') as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual(row['price_status'], 'live_verified')
            self.assertEqual(float(row['result_price']), 32.4)
            for component in self.mapping['components']:
                self.assertIn(component['url'], row['basis'])
                self.assertIn(component['name'], row['basis'])

    def test_invalid_component_and_top_level_fields(self):
        original = copy.deepcopy(self.mapping)
        cases = [('quantity', x) for x in (None, True, 0, -1, 1.5, '1')]
        cases += [('pack_quantity', x) for x in (None, True, 0, -1, 1.5, '1')]
        cases += [('name', ''), ('name', None), ('currency', 'EUR'), ('provider', 'estimate'),
                  ('provider', 'assembly'), ('url', 'relative'), ('product_id', True),
                  ('variant_id', None), ('sku', 'wrong'), ('variant_title', 'With board')]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.mapping = copy.deepcopy(original)
                self.mapping['components'][0][field] = value
                with self.assertRaises(EvidenceError):
                    self.price()
        for components in (None, [], {}, [None]):
            self.mapping = dict(original, components=components)
            with self.assertRaises(EvidenceError):
                self.price()
        for field, value in [('currency', 'EUR'), ('pack_quantity', 0)]:
            self.mapping = dict(original, **{field: value})
            with self.assertRaises(EvidenceError):
                self.price()

    def test_missing_wrong_and_duplicate_product(self):
        document, product = self.product()
        for products in ([], [dict(product, id=1)], [product, product]):
            self.responses[self.kit['url']] = json.dumps({'products': products})
            with self.assertRaises(EvidenceError):
                self.price()
        for document in ([], {}, {'products': {}}):
            self.responses[self.kit['url']] = json.dumps(document)
            with self.assertRaises(EvidenceError):
                self.price()

    def test_missing_wrong_duplicate_and_invalid_variant(self):
        document, product = self.product()
        variant = product['variants'][0]
        for variants in ([], {}, [dict(variant, id=1)], [variant, variant],
                         [dict(variant, price='1590')], [dict(variant, price=0)],
                         [dict(variant, price=True)], [dict(variant, sku='other')]):
            product['variants'] = variants
            self.responses[self.kit['url']] = json.dumps(document)
            with self.assertRaises(EvidenceError):
                self.price()

    def test_missing_wrong_currency_and_fetch_failure(self):
        for cart in ({}, {'currency': 'EUR'}, []):
            self.responses[self.cart] = json.dumps(cart)
            with self.assertRaises(EvidenceError):
                self.price()
        self.responses.pop(self.cart)
        with self.assertRaises(EvidenceError):
            self.price()

    def test_product_and_catalog_currency_mismatch(self):
        document, product = self.product()
        product['currency'] = 'EUR'
        self.responses[self.kit['url']] = json.dumps(document)
        with self.assertRaises(EvidenceError):
            self.price()
        product['currency'] = 'USD'
        document['currency'] = 'EUR'
        self.responses[self.kit['url']] = json.dumps(document)
        with self.assertRaises(EvidenceError):
            self.price()

    def test_board_identity_currency_and_fetch_failure(self):
        original = self.responses[self.board['url']]
        for response in ('', original.replace('DEV-17287', 'wrong'), original.replace('USD', 'EUR')):
            self.responses[self.board['url']] = response
            with self.assertRaises(EvidenceError):
                self.price()
        self.responses.pop(self.board['url'])
        with self.assertRaises(EvidenceError):
            self.price()

    def test_partial_failure_retains_old_price_even_with_research(self):
        self.responses.pop(self.board['url'])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'json').mkdir()
            hardware = root / 'json/microbit.json'
            hardware.write_text(json.dumps({'joystickBitV2Kit': {'price': 40}}))
            (root / 'price_sources.json').write_text(json.dumps([self.mapping]))
            record = next(r for r in json.loads((ROOT / 'research_remaining.json').read_text())
                          if r['file'] == 'microbit.json' and r['option'] == 'joystickBitV2Kit')
            (root / 'research_remaining.json').write_text(json.dumps([record]))
            for use_research in (False, True):
                report = audit(root, apply=True, use_research=use_research, fetch=self.responses.__getitem__)
                entry = report['options'][0]
                self.assertTrue(entry['errors'])
                self.assertNotIn('price', entry['changes'])
                self.assertEqual(entry['result']['price'], 40)
                self.assertEqual(json.loads(hardware.read_text())['joystickBitV2Kit']['price'], 40)


if __name__ == '__main__':
    unittest.main()
