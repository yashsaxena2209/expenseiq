"""Tests for the dataset split and preprocessing pipeline (T27). Needs the ML environment (pandas, scikit-learn).

Run from ml/: .venv/Scripts/python -m unittest discover -s tests -t .
"""

import io
import pickle
import unittest

try:
    import numpy as np
    import pandas as pd

    from preprocessing.dataset import TRAIN_END, VALID_END, split_by_time
    from preprocessing.features import FEATURE_NAMES, build_feature_rows
    from preprocessing.pipeline import CLIP_BOUNDS, FEATURE_COLUMNS, make_pipeline, make_preprocessor, to_frame
    from synthetic.generate import generate
    HAVE_ML = True
except ImportError:  # pragma: no cover - stdlib-only environment
    HAVE_ML = False


def small_table(users=6, seed=21):
    table = pd.DataFrame(build_feature_rows(generate(users=users, seed=seed)))
    table['spent_on'] = pd.to_datetime(table['spent_on'])
    for name in FEATURE_NAMES:
        table[name] = pd.to_numeric(table[name], errors='coerce')
    return table


@unittest.skipUnless(HAVE_ML, 'needs ml/requirements.txt')
class Split(unittest.TestCase):
    def test_time_split_is_disjoint_ordered_and_scorable_only(self):
        table = small_table()
        train, valid, test = split_by_time(table)
        self.assertEqual(len(train) + len(valid) + len(test), int(table['scorable'].sum()))
        self.assertTrue(train['scorable'].all() and valid['scorable'].all() and test['scorable'].all())
        self.assertLess(train['spent_on'].max(), pd.Timestamp(TRAIN_END))
        self.assertGreaterEqual(valid['spent_on'].min(), pd.Timestamp(TRAIN_END))
        self.assertLess(valid['spent_on'].max(), pd.Timestamp(VALID_END))
        self.assertGreaterEqual(test['spent_on'].min(), pd.Timestamp(VALID_END))
        ids = [set(df['expense_id']) for df in (train, valid, test)]
        self.assertFalse(ids[0] & ids[1] or ids[0] & ids[2] or ids[1] & ids[2])


@unittest.skipUnless(HAVE_ML, 'needs ml/requirements.txt')
class Preprocessor(unittest.TestCase):
    def row(self, **overrides):
        base = {name: 0.5 for name in FEATURE_NAMES}
        base.update(overrides)
        return base

    def test_clips_to_documented_bounds(self):
        pre = make_preprocessor().fit(to_frame(self.row()))
        out = pre.transform(to_frame(self.row(amount_z_category=55.0, log_amount=40.0, same_day_count=-3.0)))
        cols = list(pre.get_feature_names_out())
        self.assertEqual(cols, FEATURE_COLUMNS)
        self.assertEqual(out[0, cols.index('amount_z_category')], CLIP_BOUNDS['amount_z_category'][1])
        self.assertEqual(out[0, cols.index('log_amount')], CLIP_BOUNDS['log_amount'][1])
        self.assertEqual(out[0, cols.index('same_day_count')], 0.0)
        self.assertEqual(out[0, cols.index('category_share')], 0.5)

    def test_selects_by_name_not_position(self):
        pre = make_preprocessor().fit(to_frame(self.row()))
        frame = to_frame(self.row(amount_z_user=3.0))
        shuffled = frame[list(reversed(frame.columns))].assign(extra_column=99)
        np.testing.assert_array_equal(pre.transform(frame), pre.transform(shuffled))

    def test_missing_column_or_bad_values_fail_loudly(self):
        pre = make_preprocessor().fit(to_frame(self.row()))
        with self.assertRaises((KeyError, ValueError)):
            pre.transform(to_frame(self.row()).drop(columns=['payment_method_share']))
        for bad in (np.nan, np.inf):
            with self.assertRaises(ValueError):
                pre.transform(to_frame(self.row(amount_z_user=bad)))

    def test_every_feature_has_bounds(self):
        self.assertEqual(set(CLIP_BOUNDS), set(FEATURE_NAMES))
        for low, high in CLIP_BOUNDS.values():
            self.assertLess(low, high)


@unittest.skipUnless(HAVE_ML, 'needs ml/requirements.txt')
class Pipeline(unittest.TestCase):
    def test_fit_and_score_real_features_reproducibly(self):
        train, _, _ = split_by_time(small_table())
        a = make_pipeline(n_estimators=50, n_jobs=1).fit(train[FEATURE_COLUMNS])
        b = make_pipeline(n_estimators=50, n_jobs=1).fit(train[FEATURE_COLUMNS])
        np.testing.assert_array_equal(a.score_samples(train[FEATURE_COLUMNS]), b.score_samples(train[FEATURE_COLUMNS]))

    def test_saved_pipeline_needs_only_library_code(self):
        """Unpickling must not import project modules, so the backend can load it on its own."""
        train, _, _ = split_by_time(small_table(users=3))
        fitted = make_pipeline(n_estimators=10, n_jobs=1).fit(train[FEATURE_COLUMNS])
        modules = set()

        class Recorder(pickle.Unpickler):
            def find_class(self, module, name):
                modules.add(module.split('.')[0])
                return super().find_class(module, name)

        Recorder(io.BytesIO(pickle.dumps(fitted))).load()
        self.assertLessEqual(modules, {'sklearn', 'numpy', 'scipy', 'builtins', 'copyreg', '_codecs', 'collections'})


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(HAVE_ML, 'needs ml/requirements.txt')
class Training(unittest.TestCase):
    def test_threshold_flags_the_target_share_of_training_rows_without_labels(self):
        from preprocessing.pipeline import anomaly_scores
        from train import fit

        train, _, _ = split_by_time(small_table())
        shuffled_labels = train.assign(is_anomaly=train['is_anomaly'].sample(frac=1, random_state=0).to_numpy())
        pipeline, threshold = fit(train, flag_rate=0.05, n_estimators=50, n_jobs=1)
        flagged = (anomaly_scores(pipeline, train[FEATURE_COLUMNS]) >= threshold).mean()
        self.assertAlmostEqual(flagged, 0.05, delta=0.01)
        # Labels play no part in fitting: changing them changes nothing.
        _, same = fit(shuffled_labels, flag_rate=0.05, n_estimators=50, n_jobs=1)
        self.assertEqual(threshold, same)
