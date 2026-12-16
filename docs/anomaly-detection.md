# Anomaly detection

Working notes for the ML track (T24–T30). This file grows as each task is done.

## T24 — Problem definition

### What we are predicting

When a user saves an expense, ExpenseIQ gives it an **anomaly score**: how unusual this expense is **for this user**, compared with their own recent spending. Expenses above a threshold are **flagged for review** in the UI. The user can then check them and dismiss them.

It is a review signal for the user's own bookkeeping. It catches things like typos (₹50,000 entered instead of ₹500), accidental duplicates, or a spend that is out of character. It is **not fraud detection**. ExpenseIQ only sees what the user typed in, not bank transactions, so it can't tell a fraudulent charge from a genuine one-off purchase. A flag never blocks, hides or changes an expense.

| | |
|---|---|
| Unit scored | one expense, at create or update time |
| Model | Isolation Forest (unsupervised), one global model for all users |
| Why unsupervised | real expenses have no anomaly labels; users won't label them |
| Why one global model | features are *relative to each user's own history*, so one model works for big and small spenders, and a new user doesn't need their own model |
| Output | raw score + boolean flag + model version (`AnomalyAssessment`, see [database-schema.md](database-schema.md)) |
| Cold start | users with fewer than **20** expenses in the look-back window are **not scored** (no assessment row), because there is no "normal" to compare against yet |
| Failure mode | if scoring fails, the expense still saves, with no assessment |

### What counts as history (leakage rules)

The features may use only what is known at the moment the expense is saved:

- **History** = the same user's *other* expenses dated in the **180 days before** this expense's `spent_on`. Expenses on the same date or later, and expenses older than 180 days, are excluded.
- **Same-day context** = the same user's expenses on the same date that were **entered earlier** (by `created_at`).
- No other users' data, no future months, no monthly totals that include days after the expense.
- Evaluation labels (`is_anomaly`, `anomaly_type`, `event_type`) are never features.

`ml/preprocessing/features.py` enforces the window itself: it filters out rows outside the window even if the caller passes them in. One function computes features for both the training table and (later, T32) the backend, so training and serving can't drift apart. Tests check that adding future rows, or later entries on the same day, never changes an earlier expense's features.

On edit, an expense is re-scored against its history with itself excluded.

### Features

All are numeric, computed per expense. "Recent" means inside the 180-day window. Amounts are compared on a log scale, because spending is multiplicative: ₹100→₹1,000 is as surprising as ₹1,000→₹10,000.

| # | Feature | Definition | Catches |
|---|---|---|---|
| 1 | `log_amount` | ln(amount) | large absolute amounts worth a second look |
| 2 | `amount_z_user` | (ln amount − mean of recent ln amounts) / max(sd, 0.25) | spend unusual for the user overall |
| 3 | `amount_z_category` | same, against recent expenses in this category; the mean and variance are shrunk towards the user's overall figures with a pseudo-count of 5, so a category used once or twice doesn't give wild values | spike within a category (₹4,000 lunch) |
| 4 | `log_ratio_category_max` | ln(amount / largest recent amount in this category); the user's overall largest if the category wasn't used | new record for the category |
| 5 | `category_share` | share of recent expenses in this category | a category the user rarely or never uses |
| 6 | `log_days_since_category` | ln(1 + days since this category was last used), capped at 180 | dormant category suddenly used |
| 7 | `payment_method_share` | share of recent expenses paid with this method | unusual payment method |
| 8 | `same_day_count` | expenses already entered for the same day | bursts |
| 9 | `same_day_duplicates` | of those, same category and same amount (to the paisa) | accidental duplicates |

The 0.25 floor on the spread stops a user with very regular amounts (for example, a fixed rent) from producing huge z-scores on a tiny difference.

**Deliberately not used**
- **Description and notes**: free text, possibly personal; not needed for the MVP.
- **User id and raw category id**: the model would learn who spends what, not what is unusual.
- **Time of day of `created_at`**: that is when the expense was typed in, not when the money was spent.
- **Budgets**: optional, and many users won't set them.
- **Day of week and day of month**: left out of the baseline to keep the feature set small. Isolation Forest weights every feature equally, so weak features dilute strong ones. Recurring bills are already handled by the per-category features. They can be tried as an ablation in T29.

Scaling and transformations are left to the preprocessing pipeline (T27).

## T25 — Dataset

There is no real labelled expense data, and real financial data must not be used (README principle 7). The first experiment therefore uses a **synthetic** dataset. Everything is invented: users are `u0001`… and descriptions are generic ("Lunch", "Cab ride").

### Reproducing it

From `ml/`, with any Python 3.11+ (standard library only):

```bash
python -m synthetic.generate                 # 200 users, seed 42 -> ml/data/synthetic_expenses.csv
python -m unittest discover -s tests -t .    # generator + feature tests
```

`ml/data/` is gitignored, so the CSV isn't committed. The same seed always gives a byte-identical file (tested), so the script is the dataset.

### Dataset card (default run: 200 users, seed 42)

| | |
|---|---|
| Rows | 97,630 expenses |
| Users | 200 |
| Dates | 2025-12-01 to 2026-11-30 (12 months) |
| Columns | `expense_id, user_id, spent_on, created_at, category, amount, payment_method, description` + evaluation-only `is_anomaly, anomaly_type, event_type` |
| Categories / methods | exactly the app's 11 default categories and 5 payment methods (tested against the backend) |
| Injected anomalies | 1,948 (2.0%), none in the first 60 days |
| Legitimate large events | 298 (`event_type=planned_large`, not anomalies) |
| Scorable rows (≥ 20 history) | 93,480; every injected anomaly is scorable |

**How "normal" is simulated.** Each user has:
- an income level (log-normal, ×0.4 to ×3);
- their own frequency and typical amount per category;
- categories some users never use (Education 35% of users, Travel 70%, Entertainment 85%);
- payment preferences (UPI-heavy on average).

Recurring bills:
- rent on a fixed day for 75% of users;
- electricity on the 10th, higher in Apr–Jun;
- mobile recharge on the 20th;
- internet on the 25th for most users.

Everyday purchases follow a Poisson process with log-normal amounts. There is seasonality (festive shopping in Oct–Nov, travel in May and Dec). 10% of expenses are logged 1–3 days late.

**Legitimate large events.** About 1.5 per user per year: a laptop or phone, a hospital bill, a holiday trip, course fees, an annual insurance premium. They are rare and big but genuine, and they look like anomalies. They are kept as normal rows so that T29 can count them as the false positives a real user would see.

**Injected anomalies** (used only for evaluation):

| Type | Count | What it is |
|---|---|---|
| `amount_spike` | 402 | 8–25× the user's median for a category they use |
| `decimal_slip` | 294 | an existing expense's amount ×10 or ×100 (typo); replaces the original |
| `duplicate_burst` | 819 | 2–4 extra copies of an expense, same day, minutes apart |
| `rare_category_large` | 217 | ₹5k–30k (income-scaled) in a category the user never uses |
| `odd_payment_large` | 216 | 4–8× category median, paid with the user's least-used method |

### First sanity check (not the EDA)

Median feature values per group, computed over the scorable rows:

| Feature | Normal | Planned large | Spike | Decimal slip | Duplicate | Odd payment | Rare category |
|---|---|---|---|---|---|---|---|
| `amount_z_category` | 0.03 | 3.52 | 3.64 | 4.29 | 0.04 | 2.40 | 3.00 |
| `category_share` | 0.26 | 0.02 | 0.26 | 0.24 | 0.29 | 0.24 | 0.00 |
| `log_days_since_category` | 1.39 | 3.33 | 1.39 | 1.39 | 1.10 | 1.39 | 5.20 |
| `payment_method_share` | 0.41 | 0.25 | 0.42 | 0.43 | 0.41 | 0.01 | 0.40 |
| `same_day_duplicates` | 0 | 0 | 0 | 0 | 2 | 0 | 0 |

Each anomaly type stands out on the feature designed for it. As expected, the legitimate large events also look unusual on amount, so some false positives are built in. Full EDA is T26.

### Limitations

- The data is synthetic, so the distributions reflect our assumptions, not real users. Results on it show the pipeline works and the features can recover known patterns; they say nothing about real-world precision.
- The anomaly types are the ones we thought of. Real unusual spending will include patterns not simulated here.
- A user with a fully regular pattern (the same bills every month) is easier than real life, and noisy real data will score worse.
- Before trusting thresholds, re-check them on real (consented, anonymised) usage once some exists.
