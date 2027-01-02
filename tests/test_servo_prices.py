"""Servo assembly costs must not charge again for supplied horns."""

import gzip
import json
from pathlib import Path
import tempfile
import unittest

from budget_estimates import budget_candidate
from update_prices import FetchCache, audit, live_price


ROOT = Path(__file__).resolve().parents[1]


class ServoPricingTests(unittest.TestCase):
    def test_catalog_horns_use_user_requested_included_cost(self):
        budgets = {(r['file'], r['option']): r for r in json.loads((ROOT / 'budget_electronics.json').read_text())}
        for name in ('hobbyServoHorn.json', 'LewanSoulHorn.json'):
            for option, part in json.loads((ROOT / 'json' / name).read_text()).items():
                if option == 'meta':
                    continue
                with self.subTest(file=name, option=option):
                    self.assertEqual(part['price'], 0.01)
                    self.assertEqual(budgets[name, option]['price_kind'], 'included_component')
                    self.assertEqual(budgets[name, option]['price'], 0.01)
                    self.assertTrue(budgets[name, option]['included_with'])

    def test_mg92b_uses_live_supplier_instead_of_legacy_estimate(self):
        key = ('hobbyServo.json', 'mg92b')
        estimates = json.loads((ROOT / 'budget_electronics.json').read_text())
        self.assertNotIn(key, {(r['file'], r['option']) for r in estimates})
        mappings = json.loads((ROOT / 'price_sources.json').read_text())
        mapping = next(r for r in mappings if (r['file'], r['option']) == key)
        self.assertEqual(mapping['provider'], 'jsonld')
        self.assertEqual(mapping['identifier'], {'field': 'sku', 'value': '2307'})
        page = gzip.decompress((ROOT / 'price_evidence/mg92b_adafruit2307.html.gz').read_bytes()).decode()
        self.assertEqual(live_price(mapping, FetchCache(lambda _: page)), 11.95)

    def test_included_cost_overrides_replacement_quotes_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'json').mkdir()
            part = root / 'json/horn.json'
            part.write_text(json.dumps({'arm': {'price': 2.0, 'diameter': 3}}))
            record = {'file': 'horn.json', 'option': 'arm', 'price': 0.01,
                      'source': 'https://example.com/servo', 'source_kind': 'reference',
                      'price_kind': 'included_component', 'currency': 'USD',
                      'included_with': 'matching servo', 'unit': 'one supplied horn',
                      'basis': 'User-requested bookkeeping cost, included in servo purchase',
                      'assumptions': 'Not a separately purchased replacement',
                      'checked_at': '2027-01-02T00:00:00+00:00'}
            (root / 'budget_parts.json').write_text(json.dumps([record]))
            (root / 'price_sources.json').write_text(json.dumps([{
                'file': 'horn.json', 'option': 'arm', 'provider': 'jsonld',
                'url': 'https://example.com/replacement-horn', 'pack_quantity': 1,
                'currency': 'USD', 'identifier': {'field': 'sku', 'value': 'horn'}
            }]))
            (root / 'research_test.json').write_text(json.dumps([{
                'file': 'horn.json', 'option': 'arm', 'price_verified': True,
                'price': 4, 'status': 'verified', 'notes': 'Separate replacement horn',
                'checked_at': record['checked_at'], 'evidence_url': 'https://example.com/replacement-horn'
            }]))
            def unexpected_fetch(url):
                self.fail('Included horn must not be repriced from a replacement listing')
            preview = audit(root, use_research=True, fetch=unexpected_fetch)
            self.assertEqual(json.loads(part.read_text())['arm']['price'], 2.0)
            self.assertEqual(preview['options'][0]['changes']['price'], 0.01)
            result = audit(root, apply=True, use_research=True, include_estimates=True, fetch=unexpected_fetch)
            self.assertEqual(json.loads(part.read_text())['arm']['price'], 0.01)
            self.assertEqual(json.loads(part.read_text())['arm']['diameter'], 3)
            self.assertEqual(result['options'][0]['price_status'], 'included_component')
            self.assertFalse(result['options'][0]['errors'])
            self.assertEqual(result['summary']['included_components'], 1)
            rerun = audit(root, fetch=unexpected_fetch)
            self.assertEqual(rerun['summary']['changed_options'], 0)
            self.assertEqual(rerun['options'][0]['price_status'], 'included_component')

    def test_included_cost_requires_parent_description(self):
        record = {'file': 'horn.json', 'option': 'arm', 'price_kind': 'included_component',
                  'price': 0.01, 'currency': 'USD', 'source_kind': 'reference',
                  'source': 'https://example.com/servo', 'unit': 'one supplied horn',
                  'basis': 'User-requested bookkeeping fee', 'assumptions': 'Included',
                  'checked_at': '2027-01-02T00:00:00+00:00'}
        with self.assertRaises(ValueError):
            budget_candidate([(record, 'test')])
        record['included_with'] = 'matching servo'
        self.assertEqual(budget_candidate([(record, 'test')])['price_kind'], 'included_component')


if __name__ == '__main__':
    unittest.main()
