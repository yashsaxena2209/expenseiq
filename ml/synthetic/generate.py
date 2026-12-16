"""Generate a synthetic, labelled expense dataset for the first anomaly experiment (T25).

Everything here is invented: no real people, merchants or transactions.
The output is reproducible: the same seed and arguments give a byte-identical CSV.

Usage (from the ml/ folder):
    python -m synthetic.generate                       # 200 users -> data/synthetic_expenses.csv
    python -m synthetic.generate --users 50 --seed 7 --out data/small.csv

Each simulated user gets their own income level, habits and payment preferences,
so "normal" differs between users. Three kinds of rows are produced:
- ordinary spending (recurring bills plus everyday purchases);
- legitimate large events (laptop, hospital bill, trip, fees, insurance):
  rare and big but *not* anomalies (event_type=planned_large, is_anomaly=0).
  They are the realistic false-positive traps for evaluation;
- injected anomalies (is_anomaly=1, anomaly_type set), used only to evaluate.

See docs/anomaly-detection.md for the dataset card.
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
START = date(2025, 12, 1)
END = date(2026, 11, 30)          # inclusive: 12 full months
INJECT_AFTER_DAYS = 60            # anomalies only once users have some history
ANOMALY_RATE = 0.015

# Must match backend/expenses (default categories and Expense.PaymentMethod).
CATEGORIES = (
    'Food & Dining', 'Groceries', 'Transport', 'Housing & Rent', 'Utilities', 'Health',
    'Shopping', 'Entertainment', 'Education', 'Travel', 'Other',
)
PAYMENT_METHODS = ('upi', 'card', 'cash', 'bank_transfer', 'other')

COLUMNS = (
    'expense_id', 'user_id', 'spent_on', 'created_at', 'category', 'amount',
    'payment_method', 'description', 'is_anomaly', 'anomaly_type', 'event_type',
)

# Everyday categories: (purchases per month, median INR at scale 1, log-spread,
# income elasticity, share of users who spend in this category at all)
EVERYDAY = {
    'Food & Dining': (10, 350, 0.60, 0.8, 1.00),
    'Groceries': (6, 900, 0.50, 0.5, 1.00),
    'Transport': (14, 150, 0.70, 0.7, 1.00),
    'Health': (1, 600, 0.80, 0.4, 0.90),
    'Shopping': (2, 1500, 0.80, 1.0, 1.00),
    'Entertainment': (3, 500, 0.60, 0.9, 0.85),
    'Education': (0.5, 2000, 0.70, 0.8, 0.35),
    'Travel': (0.4, 3000, 0.80, 1.0, 0.70),
    'Other': (1, 400, 0.90, 0.7, 1.00),
}

# Month multipliers on purchase frequency (festive shopping, holiday travel).
SEASON = {
    'Shopping': {10: 2.0, 11: 1.8},
    'Travel': {5: 2.0, 12: 2.0},
}

DESCRIPTIONS = {
    'Food & Dining': ('Lunch', 'Dinner out', 'Coffee', 'Food delivery', 'Snacks'),
    'Groceries': ('Groceries', 'Vegetables and fruit', 'Monthly provisions', 'Milk and bread'),
    'Transport': ('Auto ride', 'Cab ride', 'Metro card top-up', 'Fuel', 'Bus fare'),
    'Housing & Rent': ('Rent',),
    'Utilities': ('Electricity bill', 'Mobile recharge', 'Internet bill'),
    'Health': ('Pharmacy', 'Doctor visit', 'Lab test'),
    'Shopping': ('Clothes', 'Household items', 'Online order', 'Shoes'),
    'Entertainment': ('Movie tickets', 'Streaming subscription', 'Concert', 'Games'),
    'Education': ('Books', 'Online course', 'Stationery'),
    'Travel': ('Train tickets', 'Bus tickets', 'Hotel stay', 'Flight'),
    'Other': ('Gift', 'Donation', 'Miscellaneous'),
}

# Legitimate large one-off events: (category, low, high, income elasticity, description)
LARGE_EVENTS = (
    ('Shopping', 15000, 70000, 1.0, 'New laptop'),
    ('Health', 8000, 40000, 0.5, 'Hospital bill'),
    ('Travel', 12000, 50000, 1.0, 'Holiday trip'),
    ('Education', 15000, 60000, 0.8, 'Course fees'),
    ('Other', 10000, 35000, 0.6, 'Annual insurance premium'),
)

ANOMALY_TYPES = (
    ('amount_spike', 0.30),
    ('decimal_slip', 0.20),
    ('duplicate_burst', 0.20),
    ('rare_category_large', 0.15),
    ('odd_payment_large', 0.15),
)


def _poisson(rng, lam):
    """Knuth's method; fine for the small rates used here."""
    if lam <= 0:
        return 0
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def _weighted(rng, weights):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


def _money(value, rng, whole_share=0.7):
    value = max(value, 1.0)
    if rng.random() < whole_share:
        return f'{round(value):.2f}'
    return f'{value:.2f}'


def _days():
    d = START
    while d <= END:
        yield d
        d += timedelta(days=1)


def _created_at(rng, spent_on):
    """When the expense was entered: usually the same day, sometimes logged late."""
    lag = 0 if rng.random() < 0.9 else rng.randint(1, 3)
    minutes = rng.randint(7 * 60, 23 * 60 + 30)
    stamp = datetime.combine(spent_on + timedelta(days=lag), time(), IST) + timedelta(
        minutes=minutes, seconds=rng.randint(0, 59))
    return stamp


def make_profile(rng, index):
    scale = min(max(rng.lognormvariate(0, 0.45), 0.4), 3.0)
    base = {
        'upi': rng.gammavariate(5.5, 1), 'card': rng.gammavariate(2, 1),
        'cash': rng.gammavariate(1.5, 1), 'bank_transfer': rng.gammavariate(0.5, 1),
        'other': rng.gammavariate(0.3, 1),
    }
    habits = {}
    for cat, (per_month, median, spread, elasticity, share) in EVERYDAY.items():
        if rng.random() >= share:
            continue
        habits[cat] = {
            'per_month': per_month * rng.gammavariate(2, 0.5),
            'median': median * scale ** elasticity * rng.lognormvariate(0, 0.25),
            'spread': spread,
        }
    has_rent = rng.random() < 0.75
    return {
        'user_id': f'u{index:04d}',
        'scale': scale,
        'methods': base,
        'habits': habits,
        'rent': round(rng.uniform(8000, 35000) * scale ** 0.8, -2) if has_rent else None,
        'rent_day': rng.randint(1, 5),
        'rent_method': rng.choice(('bank_transfer', 'upi')),
        'bill_method': rng.choice(('upi', 'card', 'bank_transfer')),
        'electricity': 1200 * scale ** 0.5 * rng.lognormvariate(0, 0.2),
        'mobile': rng.choice((299, 399, 599)),
        'internet': rng.choice((None, 799, 999)) if rng.random() < 0.8 else None,
    }


def _row(rng, profile, spent_on, category, amount, method, description=None, **labels):
    return {
        'user_id': profile['user_id'],
        'spent_on': spent_on,
        'created_at': _created_at(rng, spent_on),
        'category': category,
        'amount': amount,
        'payment_method': method,
        'description': description or rng.choice(DESCRIPTIONS[category]),
        'is_anomaly': labels.get('is_anomaly', 0),
        'anomaly_type': labels.get('anomaly_type', ''),
        'event_type': labels.get('event_type', ''),
    }


def ordinary_rows(rng, profile):
    rows = []
    for d in _days():
        if profile['rent'] and d.day == profile['rent_day']:
            rows.append(_row(rng, profile, d, 'Housing & Rent', f"{profile['rent']:.2f}",
                             profile['rent_method'], 'Rent'))
        if d.day == 10:
            summer = 1.5 if d.month in (4, 5, 6) else 1.0
            amount = profile['electricity'] * summer * rng.lognormvariate(0, 0.25)
            rows.append(_row(rng, profile, d, 'Utilities', _money(amount, rng, 0.3),
                             profile['bill_method'], 'Electricity bill'))
        if d.day == 20:
            rows.append(_row(rng, profile, d, 'Utilities', f"{profile['mobile']:.2f}",
                             profile['bill_method'], 'Mobile recharge'))
        if profile['internet'] and d.day == 25:
            rows.append(_row(rng, profile, d, 'Utilities', f"{profile['internet']:.2f}",
                             profile['bill_method'], 'Internet bill'))
        for cat, habit in profile['habits'].items():
            lam = habit['per_month'] * SEASON.get(cat, {}).get(d.month, 1.0) / 30.4
            for _ in range(_poisson(rng, lam)):
                amount = habit['median'] * rng.lognormvariate(0, habit['spread'])
                rows.append(_row(rng, profile, d, cat, _money(amount, rng),
                                 _weighted(rng, profile['methods'])))
    return rows


def large_event_rows(rng, profile):
    rows = []
    span = (END - START).days
    for _ in range(_poisson(rng, 1.5)):
        cat, low, high, elasticity, description = rng.choice(LARGE_EVENTS)
        if cat == 'Education' and 'Education' not in profile['habits']:
            cat, description = 'Shopping', 'New phone'
        d = START + timedelta(days=rng.randint(0, span))
        amount = rng.uniform(low, high) * profile['scale'] ** elasticity
        method = rng.choice(('card', 'bank_transfer', 'upi'))
        rows.append(_row(rng, profile, d, cat, f'{round(amount, -2):.2f}', method,
                         description, event_type='planned_large'))
    return rows


def _category_median(rows, category):
    amounts = sorted(float(r['amount']) for r in rows if r['category'] == category)
    return amounts[len(amounts) // 2] if amounts else None


def inject_anomalies(rng, profile, rows):
    """Return (rows, injected) with anomalies added or applied in place."""
    first = START + timedelta(days=INJECT_AFTER_DAYS)
    late = [r for r in rows if r['spent_on'] >= first and not r['event_type']]
    if not late:
        return rows, 0
    counts = {}
    for r in rows:
        counts[r['category']] = counts.get(r['category'], 0) + 1
    rarest_method = min(profile['methods'], key=profile['methods'].get)
    unused = [c for c in CATEGORIES if c not in counts] or [min(counts, key=counts.get)]
    span = (END - first).days
    types = dict(ANOMALY_TYPES)
    target = _poisson(rng, len(rows) * ANOMALY_RATE)
    added, injected = [], 0

    for _ in range(target):
        kind = _weighted(rng, types)
        base = rng.choice(late)
        d = first + timedelta(days=rng.randint(0, span))
        if kind == 'amount_spike':
            median = _category_median(rows, base['category'])
            amount = median * rng.uniform(8, 25)
            added.append(_row(rng, profile, d, base['category'], _money(amount, rng),
                              _weighted(rng, profile['methods']),
                              is_anomaly=1, anomaly_type=kind))
            injected += 1
        elif kind == 'decimal_slip':
            if base['is_anomaly']:
                continue
            factor = rng.choice((10, 100))
            base['amount'] = f"{float(base['amount']) * factor:.2f}"
            base['is_anomaly'], base['anomaly_type'] = 1, kind
            injected += 1
        elif kind == 'duplicate_burst':
            if base['category'] in ('Housing & Rent', 'Utilities'):
                continue
            for k in range(rng.randint(2, 4)):
                copy = dict(base, is_anomaly=1, anomaly_type=kind)
                copy['created_at'] = base['created_at'] + timedelta(minutes=k + 1, seconds=rng.randint(0, 50))
                added.append(copy)
                injected += 1
        elif kind == 'rare_category_large':
            cat = rng.choice(unused)
            amount = rng.uniform(5000, 30000) * profile['scale']
            added.append(_row(rng, profile, d, cat, _money(amount, rng),
                              _weighted(rng, profile['methods']),
                              is_anomaly=1, anomaly_type=kind))
            injected += 1
        elif kind == 'odd_payment_large':
            median = _category_median(rows, base['category'])
            amount = median * rng.uniform(4, 8)
            added.append(_row(rng, profile, d, base['category'], _money(amount, rng),
                              rarest_method, is_anomaly=1, anomaly_type=kind))
            injected += 1
    return rows + added, injected


def generate(users=200, seed=42):
    """Return the dataset as a list of dicts, sorted and with expense ids."""
    rng = random.Random(seed)
    rows = []
    for index in range(1, users + 1):
        profile = make_profile(rng, index)
        user_rows = ordinary_rows(rng, profile) + large_event_rows(rng, profile)
        user_rows, _ = inject_anomalies(rng, profile, user_rows)
        rows.extend(user_rows)
    rows.sort(key=lambda r: (r['user_id'], r['spent_on'], r['created_at']))
    for i, r in enumerate(rows, start=1):
        r['expense_id'] = i
        r['spent_on'] = r['spent_on'].isoformat()
        r['created_at'] = r['created_at'].isoformat()
    return rows


def write_csv(rows, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def summarise(rows):
    total = len(rows)
    anomalies = [r for r in rows if r['is_anomaly']]
    by_type = {}
    for r in anomalies:
        by_type[r['anomaly_type']] = by_type.get(r['anomaly_type'], 0) + 1
    lines = [
        f"rows: {total}  users: {len({r['user_id'] for r in rows})}  "
        f"dates: {min(r['spent_on'] for r in rows)} .. {max(r['spent_on'] for r in rows)}",
        f"injected anomalies: {len(anomalies)} ({len(anomalies) / total:.2%})",
        *(f'  {k}: {v}' for k, v in sorted(by_type.items())),
        f"legitimate large events: {sum(1 for r in rows if r['event_type'])}",
    ]
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--users', type=int, default=200)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--out', default=str(Path(__file__).resolve().parents[1] / 'data' / 'synthetic_expenses.csv'))
    args = parser.parse_args(argv)
    rows = generate(args.users, args.seed)
    write_csv(rows, args.out)
    print(f'wrote {args.out}')
    print(summarise(rows))


if __name__ == '__main__':
    main()
