"""Prediction-time features for expense anomaly detection (T24).

One expense is scored against the same user's *earlier* expenses only. The
same function is used to build the training table offline and, later, by the
backend when an expense is saved, so training and serving cannot drift apart.

Standard library only: no NumPy/pandas needed to compute features.

Leakage rules enforced here (not left to the caller):
- history is limited to the WINDOW_DAYS days *before* the expense's date;
  anything on or after that date, or older than the window, is ignored;
- same-day context only counts expenses the caller says were entered earlier.

See docs/anomaly-detection.md for the reasoning behind each feature.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

WINDOW_DAYS = 180       # look-back for a user's spending habits
MIN_HISTORY = 20        # fewer earlier expenses than this -> not scored (cold start)
SHRINK_K = 5            # pseudo-count pulling sparse category stats towards the user's overall stats
MIN_STD = 0.25          # floor on log-amount spread so tiny variance can't explode z-scores

FEATURE_NAMES = (
    'log_amount',               # ln(amount)
    'amount_z_user',            # vs all of the user's recent expenses (log scale)
    'amount_z_category',        # vs the user's recent expenses in this category (log scale, shrunk)
    'log_ratio_category_max',   # ln(amount / largest recent amount in this category)
    'category_share',           # share of recent expenses in this category (0 = not used lately)
    'log_days_since_category',  # ln(1 + days since this category was last used), capped at the window
    'payment_method_share',     # share of recent expenses paid this way
    'same_day_count',           # expenses already entered for the same day
    'same_day_duplicates',      # of those, same category and same amount
)


def _to_date(value):
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _to_amount(value):
    amount = float(Decimal(str(value)))
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError(f'amount must be a positive number, got {value!r}')
    return amount


def window_start(spent_on):
    """First day of the look-back window for an expense dated ``spent_on``."""
    return _to_date(spent_on) - timedelta(days=WINDOW_DAYS)


def in_window(spent_on, other_spent_on):
    """True if an expense dated ``other_spent_on`` counts as history."""
    d = _to_date(spent_on)
    o = _to_date(other_spent_on)
    return d - timedelta(days=WINDOW_DAYS) <= o < d


def is_scorable(history_count):
    return history_count >= MIN_HISTORY


def _prepare(row):
    """Parse one expense once: (date, amount, ln amount, category, method)."""
    amount = _to_amount(row['amount'])
    return (_to_date(row['spent_on']), amount, math.log(amount), row['category'], row['payment_method'])


def compute_features(expense, history, same_day_earlier=()):
    """Return ``{feature_name: float}`` for one expense.

    ``expense`` and each item of ``history`` / ``same_day_earlier`` are mappings
    with ``amount``, ``category``, ``payment_method`` and ``spent_on``.
    ``history`` may contain extra rows; only those inside the window are used.
    ``same_day_earlier`` must be the user's expenses for the same day that were
    entered before this one (it is filtered to the same date as a safeguard).

    Raises ValueError if the amount is not positive or there is no usable history.
    Use ``is_scorable`` to decide whether a result should be scored at all.
    """
    return _features(_prepare(expense), [_prepare(h) for h in history],
                     [_prepare(s) for s in same_day_earlier])


def _features(target, history, same_day_earlier):
    d, amount, la, category, method = target
    lo = d - timedelta(days=WINDOW_DAYS)

    n_u = s_u = q_u = 0
    n_c = s_c = q_c = 0
    max_u = max_c = None
    last_used = None
    n_m = 0
    for hd, _, hl, hc, hm in history:
        if not (lo <= hd < d):
            continue
        n_u += 1
        s_u += hl
        q_u += hl * hl
        if max_u is None or hl > max_u:
            max_u = hl
        if hm == method:
            n_m += 1
        if hc == category:
            n_c += 1
            s_c += hl
            q_c += hl * hl
            if max_c is None or hl > max_c:
                max_c = hl
            if last_used is None or hd > last_used:
                last_used = hd
    if n_u == 0:
        raise ValueError('no earlier expenses inside the look-back window')

    mean_u = s_u / n_u
    var_u = max(q_u / n_u - mean_u * mean_u, 0.0)
    if n_c:
        mean_c = s_c / n_c
        var_c = max(q_c / n_c - mean_c * mean_c, 0.0)
    else:
        mean_c = var_c = 0.0

    # Shrink category stats towards the user's overall stats when the category is sparse.
    m = (n_c * mean_c + SHRINK_K * mean_u) / (n_c + SHRINK_K)
    v = (n_c * var_c + SHRINK_K * var_u) / (n_c + SHRINK_K)

    if n_c:
        ref_max = max_c
        days_since = min((d - last_used).days, WINDOW_DAYS)
    else:
        ref_max = max_u
        days_since = WINDOW_DAYS

    same_day = [s for s in same_day_earlier if s[0] == d]
    duplicates = sum(1 for s in same_day if s[3] == category and abs(s[1] - amount) < 0.005)

    values = {
        'log_amount': la,
        'amount_z_user': (la - mean_u) / max(math.sqrt(var_u), MIN_STD),
        'amount_z_category': (la - m) / max(math.sqrt(v), MIN_STD),
        'log_ratio_category_max': la - ref_max,
        'category_share': n_c / n_u,
        'log_days_since_category': math.log1p(days_since),
        'payment_method_share': n_m / n_u,
        'same_day_count': float(len(same_day)),
        'same_day_duplicates': float(duplicates),
    }
    return {name: round(values[name], 6) for name in FEATURE_NAMES}


def _sort_key(row):
    return (_to_date(row['spent_on']), str(row.get('created_at', '')), str(row.get('expense_id', '')))


def build_feature_rows(expenses, passthrough=('is_anomaly', 'anomaly_type', 'event_type')):
    """Compute features for every expense in a dataset, user by user.

    Yields one dict per expense: ``expense_id``, ``user_id``, ``spent_on``,
    ``history_count``, ``scorable`` and either the features (scorable rows)
    or empty strings (cold-start rows). Columns named in ``passthrough`` are
    copied through for evaluation only; they are never used as features.
    """
    by_user = defaultdict(list)
    for row in expenses:
        by_user[row['user_id']].append(row)

    for user_id in sorted(by_user):
        rows = sorted(by_user[user_id], key=_sort_key)
        prepared = [_prepare(r) for r in rows]
        dates = [p[0] for p in prepared]
        for i, row in enumerate(rows):
            d = dates[i]
            lo = bisect_left(dates, d - timedelta(days=WINDOW_DAYS))
            day_start = bisect_left(dates, d)
            history_count = day_start - lo
            out = {
                'expense_id': row.get('expense_id', ''),
                'user_id': user_id,
                'spent_on': d.isoformat(),
                'history_count': history_count,
                'scorable': is_scorable(history_count),
            }
            if out['scorable']:
                out.update(_features(prepared[i], prepared[lo:day_start], prepared[day_start:i]))
            else:
                out.update({name: '' for name in FEATURE_NAMES})
            for col in passthrough:
                if col in row:
                    out[col] = row[col]
            yield out
