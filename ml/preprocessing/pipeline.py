"""Preprocessing and model pipeline (T27).

    expense + history --features.py--> 9 numbers --preprocess--> model --> score

``features.py`` turns one expense into the nine prediction-time features. The scikit-learn
pipeline built here then:

1. selects the feature columns **by name** (a DataFrame with a missing column fails; column
   order in the input doesn't matter);
2. rejects NaN or infinite values (scikit-learn's input validation raises; no silent imputing:
   a missing value at inference means a bug upstream);
3. clips each feature to fixed, documented bounds, so one absurd entry (a ₹10 crore typo)
   can't distort the model's view of the range. The bounds are domain limits, not learned
   from data, so they're the same for training and serving and leak nothing.

No scaling: Isolation Forest splits on per-feature thresholds, so linear scaling changes nothing.

The fitted pipeline references only scikit-learn and NumPy objects, so loading a saved
model doesn't need this module on the import path.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from preprocessing.features import FEATURE_NAMES, WINDOW_DAYS

FEATURE_COLUMNS = list(FEATURE_NAMES)

# (lower, upper) per feature. Generous: ordinary data sits far inside these.
CLIP_BOUNDS = {
    'log_amount': (0.0, math.log(1e10)),          # ₹1 .. ₹1,000 crore (the DB limit)
    'amount_z_user': (-10.0, 10.0),
    'amount_z_category': (-10.0, 10.0),
    'log_ratio_category_max': (-10.0, 10.0),       # 1/22,000× .. 22,000× the category max
    'category_share': (0.0, 1.0),
    'log_days_since_category': (0.0, math.log1p(WINDOW_DAYS)),
    'payment_method_share': (0.0, 1.0),
    'same_day_count': (0.0, 20.0),
    'same_day_duplicates': (0.0, 20.0),
}

DEFAULT_MODEL_PARAMS = {
    'n_estimators': 300,
    'max_samples': 256,
    'contamination': 'auto',   # we pick our own threshold (T28); 'auto' keeps score_samples unshifted
    'random_state': 42,
    'n_jobs': -1,
}


def make_preprocessor(columns=None):
    columns = list(columns or FEATURE_COLUMNS)
    lows = np.array([CLIP_BOUNDS[c][0] for c in columns])
    highs = np.array([CLIP_BOUNDS[c][1] for c in columns])
    clip = FunctionTransformer(np.clip, kw_args={'a_min': lows, 'a_max': highs},
                               validate=True, feature_names_out='one-to-one')
    return ColumnTransformer([('clip', clip, columns)], remainder='drop', verbose_feature_names_out=False)


def make_pipeline(columns=None, **model_params):
    params = {**DEFAULT_MODEL_PARAMS, **model_params}
    return Pipeline([('preprocess', make_preprocessor(columns)), ('model', IsolationForest(**params))])


def to_frame(features):
    """One feature dict (from compute_features) or a list of them -> DataFrame for the pipeline."""
    rows = [features] if isinstance(features, dict) else list(features)
    return pd.DataFrame(rows)


def anomaly_scores(pipeline, frame):
    """Higher = more unusual. (Negated ``score_samples``, which is lower-is-more-unusual.)"""
    return -pipeline.score_samples(frame)
