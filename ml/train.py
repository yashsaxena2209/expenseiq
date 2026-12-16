"""Train the Isolation Forest baseline (T28).

Run from ml/:  .venv/Scripts/python train.py

- Fits on the Train split (Dec 2025 – Jul 2026). Labels are never used to fit.
- Picks the flag threshold without labels: the score above which the most unusual
  FLAG_RATE of *training* expenses fall. That is how it would be set on real, unlabelled data.
- Reports on the Valid split (Aug – Sep 2026) using the synthetic labels. The Test split
  is left untouched for the final evaluation (T29).
"""

from __future__ import annotations

import json
import time

import numpy as np

from preprocessing.dataset import DATA_DIR, build_feature_table, split_by_time
from preprocessing.pipeline import DEFAULT_MODEL_PARAMS, FEATURE_COLUMNS, anomaly_scores, make_pipeline

FLAG_RATE = 0.02   # flag about 1 in 50 expenses for review


def fit(train, columns=FEATURE_COLUMNS, flag_rate=FLAG_RATE, **params):
    pipeline = make_pipeline(columns, **params).fit(train[columns])
    threshold = float(np.quantile(anomaly_scores(pipeline, train[columns]), 1 - flag_rate))
    return pipeline, threshold


def describe(split, scores, threshold):
    """Label-based metrics for one split. Only possible because the data is synthetic."""
    from sklearn.metrics import average_precision_score, roc_auc_score

    y = split['is_anomaly'].to_numpy()
    flagged = scores >= threshold
    tp = int((flagged & (y == 1)).sum())
    planned = (split['event_type'] != '').to_numpy()
    by_type = {
        kind: round(float(flagged[(split['anomaly_type'] == kind).to_numpy()].mean()), 3)
        for kind in sorted(t for t in split['anomaly_type'].unique() if t)
    }
    return {
        'rows': int(len(split)),
        'anomalies': int(y.sum()),
        'flagged': int(flagged.sum()),
        'flag_rate': round(float(flagged.mean()), 4),
        'precision': round(tp / max(int(flagged.sum()), 1), 3),
        'recall': round(tp / max(int(y.sum()), 1), 3),
        'roc_auc': round(float(roc_auc_score(y, scores)), 3),
        'average_precision': round(float(average_precision_score(y, scores)), 3),
        'base_rate': round(float(y.mean()), 4),
        'recall_by_type': by_type,
        'planned_large_flagged': f'{int(flagged[planned].sum())}/{int(planned.sum())}',
    }


def main():
    table = build_feature_table()
    train, valid, _ = split_by_time(table)
    started = time.perf_counter()
    pipeline, threshold = fit(train)
    seconds = round(time.perf_counter() - started, 1)
    report = {
        'model': {k: v for k, v in DEFAULT_MODEL_PARAMS.items() if k != 'n_jobs'},
        'features': FEATURE_COLUMNS,
        'flag_rate_target': FLAG_RATE,
        'threshold': round(threshold, 6),
        'fit_seconds': seconds,
        'train': describe(train, anomaly_scores(pipeline, train[FEATURE_COLUMNS]), threshold),
        'valid': describe(valid, anomaly_scores(pipeline, valid[FEATURE_COLUMNS]), threshold),
    }
    (DATA_DIR / 'train_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return pipeline, threshold, report


if __name__ == '__main__':
    main()
