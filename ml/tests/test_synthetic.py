"""Tests for the synthetic dataset generator (T25). Run from ml/: python -m unittest discover -s tests -t ."""

import ast
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from synthetic.generate import (
    ANOMALY_TYPES, CATEGORIES, COLUMNS, END, INJECT_AFTER_DAYS, PAYMENT_METHODS, START, generate, write_csv,
)

BACKEND = Path(__file__).resolve().parents[2] / 'backend' / 'expenses'


class MatchesBackend(unittest.TestCase):
    """The dataset must use the same categories and payment methods as the app."""

    def test_categories_match_default_categories(self):
        tree = ast.parse((BACKEND / 'migrations' / '0002_default_categories.py').read_text(encoding='utf-8'))
        names = next(ast.literal_eval(n.value) for n in tree.body
                     if isinstance(n, ast.Assign) and n.targets[0].id == 'DEFAULT_CATEGORIES')
        self.assertEqual(set(CATEGORIES), set(names))

    def test_payment_methods_match_model_choices(self):
        source = (BACKEND / 'models.py').read_text(encoding='utf-8')
        block = source.split('class PaymentMethod')[1].split('user =')[0]
        self.assertEqual(set(PAYMENT_METHODS), set(re.findall(r"=\s*'(\w+)',", block)))


class Dataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = generate(users=30, seed=3)

    def test_reproducible(self):
        self.assertEqual(generate(users=5, seed=9), generate(users=5, seed=9))
        self.assertNotEqual(generate(users=5, seed=9), generate(users=5, seed=10))

    def test_csv_is_byte_identical_for_same_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, 'a.csv'), Path(tmp, 'b.csv')
            write_csv(generate(users=3, seed=1), a)
            write_csv(generate(users=3, seed=1), b)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertEqual(a.read_text(encoding='utf-8').splitlines()[0], ','.join(COLUMNS))

    def test_schema_and_values(self):
        ids = [r['expense_id'] for r in self.rows]
        self.assertEqual(ids, list(range(1, len(ids) + 1)))
        self.assertEqual({r['user_id'] for r in self.rows}, {f'u{i:04d}' for i in range(1, 31)})
        for r in self.rows:
            self.assertEqual(set(r), set(COLUMNS))
            self.assertIn(r['category'], CATEGORIES)
            self.assertIn(r['payment_method'], PAYMENT_METHODS)
            amount = Decimal(r['amount'])
            self.assertGreater(amount, 0)
            self.assertEqual(amount.as_tuple().exponent, -2)
            self.assertLess(amount, Decimal('1e10'))  # fits decimal(12,2)
            spent = date.fromisoformat(r['spent_on'])
            self.assertTrue(START <= spent <= END)
            created = datetime.fromisoformat(r['created_at'])
            self.assertIsNotNone(created.tzinfo)
            self.assertGreaterEqual(created.date(), spent)
            self.assertTrue(r['description'])

    def test_rows_sorted_for_feature_building(self):
        keys = [(r['user_id'], r['spent_on'], r['created_at']) for r in self.rows]
        self.assertEqual(keys, sorted(keys))

    def test_labels(self):
        anomalies = [r for r in self.rows if r['is_anomaly']]
        rate = len(anomalies) / len(self.rows)
        self.assertTrue(0.005 < rate < 0.04, rate)
        self.assertEqual({r['anomaly_type'] for r in anomalies}, {t for t, _ in ANOMALY_TYPES})
        first = START + timedelta(days=INJECT_AFTER_DAYS)
        for r in anomalies:
            self.assertGreaterEqual(date.fromisoformat(r['spent_on']), first)
            self.assertEqual(r['event_type'], '')
        for r in self.rows:
            if not r['is_anomaly']:
                self.assertEqual(r['anomaly_type'], '')

    def test_includes_legitimate_large_events(self):
        events = [r for r in self.rows if r['event_type']]
        self.assertTrue(events)
        self.assertTrue(all(r['event_type'] == 'planned_large' and r['is_anomaly'] == 0 for r in events))

    def test_every_user_has_recurring_bills_and_varied_habits(self):
        for uid in {r['user_id'] for r in self.rows}:
            mine = [r for r in self.rows if r['user_id'] == uid]
            mobile = [r for r in mine if r['description'] == 'Mobile recharge']
            self.assertEqual(len(mobile), 12)
            self.assertGreater(len(mine), 150)
        per_user = {}
        for r in self.rows:
            per_user[r['user_id']] = per_user.get(r['user_id'], 0) + 1
        self.assertGreater(max(per_user.values()) / min(per_user.values()), 1.3)


if __name__ == '__main__':
    unittest.main()
