"""Tests for prediction-time features (T24). Run from ml/: python -m unittest discover -s tests -t ."""

import math
import unittest
from datetime import date, timedelta

from preprocessing.features import (
    FEATURE_NAMES, MIN_HISTORY, WINDOW_DAYS, build_feature_rows, compute_features, is_scorable,
)
from synthetic.generate import generate

D = date(2026, 6, 30)


def exp(amount, category='Food & Dining', method='upi', days_before=0, **extra):
    return {'amount': amount, 'category': category, 'payment_method': method,
            'spent_on': (D - timedelta(days=days_before)).isoformat(), **extra}


HISTORY = [exp('100.00', days_before=i) for i in range(1, 21)]


class HandComputedFeatures(unittest.TestCase):
    def test_spike_in_known_category(self):
        f = compute_features(exp('1000.00'), HISTORY)
        self.assertEqual(tuple(f), FEATURE_NAMES)
        self.assertAlmostEqual(f['log_amount'], math.log(1000), places=5)
        # history is constant, so the spread floor (0.25) applies: ln(10) / 0.25
        self.assertAlmostEqual(f['amount_z_user'], math.log(10) / 0.25, places=5)
        self.assertAlmostEqual(f['amount_z_category'], math.log(10) / 0.25, places=5)
        self.assertAlmostEqual(f['log_ratio_category_max'], math.log(10), places=5)
        self.assertEqual(f['category_share'], 1.0)
        self.assertAlmostEqual(f['log_days_since_category'], math.log1p(1), places=5)
        self.assertEqual(f['payment_method_share'], 1.0)
        self.assertEqual(f['same_day_count'], 0.0)
        self.assertEqual(f['same_day_duplicates'], 0.0)

    def test_unused_category_falls_back_to_user_stats(self):
        f = compute_features(exp('100.00', category='Groceries', method='cash'), HISTORY)
        self.assertEqual(f['amount_z_category'], 0.0)
        self.assertEqual(f['log_ratio_category_max'], 0.0)
        self.assertEqual(f['category_share'], 0.0)
        self.assertAlmostEqual(f['log_days_since_category'], math.log1p(WINDOW_DAYS), places=5)
        self.assertEqual(f['payment_method_share'], 0.0)

    def test_sparse_category_is_shrunk_towards_user(self):
        history = HISTORY + [exp('500.00', category='Health', days_before=3)]
        f = compute_features(exp('500.00', category='Health'), history)
        # one Health row: mean is pulled 5/6 of the way towards the user's mean,
        # so a repeat of that amount still reads as high but not extreme
        self.assertGreater(f['amount_z_category'], 0)
        self.assertLess(f['amount_z_category'], f['amount_z_user'])

    def test_decimal_amounts_accepted(self):
        f = compute_features(exp('99.99'), HISTORY)
        self.assertAlmostEqual(f['log_amount'], math.log(99.99), places=5)


class LeakageGuards(unittest.TestCase):
    def test_rows_outside_the_window_are_ignored(self):
        noisy = HISTORY + [
            exp('900000.00', days_before=0),               # same day: not history
            exp('900000.00', days_before=-5),              # future
            exp('900000.00', days_before=WINDOW_DAYS + 1),  # too old
        ]
        self.assertEqual(compute_features(exp('1000.00'), noisy), compute_features(exp('1000.00'), HISTORY))

    def test_window_edge_is_inclusive(self):
        edge = HISTORY + [exp('100.00', category='Travel', days_before=WINDOW_DAYS)]
        f = compute_features(exp('100.00', category='Travel'), edge)
        self.assertAlmostEqual(f['category_share'], 1 / 21, places=5)

    def test_same_day_context(self):
        same_day = [exp('1000.00'), exp('1000.00'), exp('999.00'), exp('1000.00', category='Shopping'),
                    exp('1000.00', days_before=1)]  # different day: ignored
        f = compute_features(exp('1000.00'), HISTORY, same_day)
        self.assertEqual(f['same_day_count'], 4.0)
        self.assertEqual(f['same_day_duplicates'], 2.0)

    def test_future_rows_never_change_past_features(self):
        rows = generate(users=4, seed=11)
        cutoff = '2026-06-15'
        full = {r['expense_id']: r for r in build_feature_rows(rows)}
        past = list(build_feature_rows([r for r in rows if r['spent_on'] < cutoff]))
        self.assertTrue(past)
        for r in past:
            self.assertEqual(r, full[r['expense_id']])

    def test_later_same_day_entries_never_change_earlier_ones(self):
        rows = generate(users=2, seed=5)
        full = {r['expense_id']: r for r in build_feature_rows(rows)}
        # rows are sorted by user, date, created_at: keep everything up to one
        # expense and drop all that came after it, including later same-day entries
        for target in rows[25::37]:
            prefix = [r for r in rows if r['user_id'] == target['user_id']
                      and r['expense_id'] <= target['expense_id']]
            rebuilt = {r['expense_id']: r for r in build_feature_rows(prefix)}
            self.assertEqual(rebuilt[target['expense_id']], full[target['expense_id']])


class Validation(unittest.TestCase):
    def test_non_positive_or_invalid_amounts_rejected(self):
        for bad in ('0', '-5', 'nan', 'inf'):
            with self.assertRaises(ValueError, msg=bad):
                compute_features(exp(bad), HISTORY)

    def test_no_history_rejected(self):
        with self.assertRaises(ValueError):
            compute_features(exp('100.00'), [])
        with self.assertRaises(ValueError):
            compute_features(exp('100.00'), [exp('100.00', days_before=-1)])

    def test_cold_start_threshold(self):
        self.assertFalse(is_scorable(MIN_HISTORY - 1))
        self.assertTrue(is_scorable(MIN_HISTORY))


class BatchMatchesSingle(unittest.TestCase):
    """The batch path (training) must give exactly what the single-expense path (serving) gives."""

    def test_batch_equals_compute_features(self):
        rows = generate(users=3, seed=2)
        by_id = {r['expense_id']: r for r in rows}
        batch = list(build_feature_rows(rows))
        cold = [b for b in batch if not b['scorable']]
        self.assertTrue(cold)
        for b in cold:
            self.assertLess(b['history_count'], MIN_HISTORY)
            self.assertEqual({b[n] for n in FEATURE_NAMES}, {''})
        for b in [b for b in batch if b['scorable']][::40]:
            row = by_id[b['expense_id']]
            user_rows = [r for r in rows if r['user_id'] == row['user_id']]
            history = [r for r in user_rows if r['spent_on'] < row['spent_on']]
            same_day = [r for r in user_rows
                        if r['spent_on'] == row['spent_on'] and r['expense_id'] < row['expense_id']]
            expected = compute_features(row, history, same_day)
            self.assertEqual({n: b[n] for n in FEATURE_NAMES}, expected)

    def test_labels_pass_through_but_are_not_features(self):
        for b in build_feature_rows(generate(users=1, seed=4)):
            self.assertIn('is_anomaly', b)
            self.assertNotIn('is_anomaly', FEATURE_NAMES)


if __name__ == '__main__':
    unittest.main()
