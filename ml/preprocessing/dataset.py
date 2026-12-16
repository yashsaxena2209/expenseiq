"""Load the synthetic dataset, build the feature table and split it by time (T26–T29).

Needs pandas (ml/requirements.txt). Feature values come from preprocessing.features,
the same code the backend will use, so the table here is exactly what the model sees.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import pandas as pd

from preprocessing.features import FEATURE_NAMES, build_feature_rows

ML_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ML_DIR / 'data'
RAW_CSV = DATA_DIR / 'synthetic_expenses.csv'
FEATURES_CSV = DATA_DIR / 'features.csv'

# Time-based split: train on the past, tune on the next period, report on the last.
# No row of a later period is ever used to fit or tune anything for an earlier one.
TRAIN_END = '2026-08-01'   # train: spent_on <  2026-08-01 (Dec 2025 – Jul 2026, 8 months)
VALID_END = '2026-10-01'   # valid: Aug – Sep 2026;  test: Oct – Nov 2026


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load_raw(path=RAW_CSV):
    if not Path(path).exists():
        raise FileNotFoundError(f'{path} not found. Run: python -m synthetic.generate')
    df = pd.read_csv(path, dtype={'user_id': str, 'anomaly_type': str, 'event_type': str},
                     keep_default_na=False)
    df['spent_on'] = pd.to_datetime(df['spent_on'])
    df['amount'] = df['amount'].astype(float)
    return df


def build_feature_table(raw_path=RAW_CSV, out_path=FEATURES_CSV, force=False):
    """Compute features for every expense once and cache them next to the raw CSV.

    The cache is rebuilt when the raw file changes (its hash is stored alongside).
    """
    raw_path, out_path = Path(raw_path), Path(out_path)
    stamp = out_path.with_suffix('.sha256')
    raw_hash = file_sha256(raw_path)
    if not force and out_path.exists() and stamp.exists() and stamp.read_text().strip() == raw_hash:
        return load_feature_table(out_path)

    with raw_path.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    table = pd.DataFrame(build_feature_rows(rows))
    table.to_csv(out_path, index=False)
    stamp.write_text(raw_hash)
    return load_feature_table(out_path)


def load_feature_table(path=FEATURES_CSV):
    df = pd.read_csv(path, dtype={'user_id': str, 'anomaly_type': str, 'event_type': str},
                     keep_default_na=False)
    df['spent_on'] = pd.to_datetime(df['spent_on'])
    df['scorable'] = df['scorable'].astype(str) == 'True'
    df['is_anomaly'] = df['is_anomaly'].astype(int)
    for name in FEATURE_NAMES:
        df[name] = pd.to_numeric(df[name], errors='coerce')
    return df


def split_by_time(table):
    """Return (train, valid, test) of scorable rows only, split on spent_on."""
    scorable = table[table['scorable']]
    train = scorable[scorable['spent_on'] < TRAIN_END]
    valid = scorable[(scorable['spent_on'] >= TRAIN_END) & (scorable['spent_on'] < VALID_END)]
    test = scorable[scorable['spent_on'] >= VALID_END]
    return train, valid, test
