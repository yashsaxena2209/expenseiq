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

## T26 — Exploratory data analysis

To reproduce, run `.venv/Scripts/python eda.py` from `ml/`. It takes about 40 s, of which about 30 s is building the feature table once; that table is cached in `ml/data/features.csv`. The figures are in [figures/eda/](figures/eda/), and the numbers below come from `ml/data/eda_summary.json`.

### Data quality

- **No missing values.** All 97,630 rows have every column filled, and every feature can be computed for every scorable row: zero NaN or infinite values.
- **Exact duplicates.** There are 830 rows with the same user, day, category, amount and method as another row. 819 of them are the injected `duplicate_burst` copies. The other **11 are genuine**, for example two ₹100 auto rides on the same day. Real data will have more of these, so `same_day_duplicates` will produce some false positives.
- **Late logging.** 9.9% of expenses were entered 1–3 days after `spent_on`. This is why history is defined by `spent_on` and not `created_at`.
- **Cold start.** 4,150 rows (4.3%) have fewer than 20 earlier expenses in the window, so they're not scored. That is each user's first few weeks.

### Amounts

![Amount distribution](figures/eda/01-amount-distribution.png)

- Ordinary amounts run from ₹4 to ₹61,500, with a median of ₹366, 90th percentile ₹1,583 and 99th percentile ₹20,800. That spread comes mostly from rent.
- The raw amounts are heavily right-skewed (skewness 8.6). On a log scale the skewness is 0.57, which is roughly symmetric. **This supports comparing amounts on the log scale.**

### Categories

![Categories](figures/eda/02-categories.png)

- **Very unbalanced.** Transport has 33,037 rows and Education 427, a 77× difference.
- **Typical amounts differ by more than 100×.** The median Transport expense is ₹146 and the median rent is ₹21,200.
- An absolute amount threshold would therefore flag every rent payment and miss a ₹3,000 auto ride. **The per-category relative features (`amount_z_category`, `log_ratio_category_max`) carry the main signal; `log_amount` alone does not.**

### Users and time

![Users](figures/eda/04-users.png)
![Monthly volume](figures/eda/03-monthly-volume.png)

- **Users differ a lot.** Expenses per user range from 169 to 1,053 a year, with a median of 461. Average monthly spend ranges from ₹11k to ₹392k, a 35× range. This is why every feature is relative to the user's own history, and why one global model can work.
- **Volume is steady**, at 7,500–8,700 expenses a month. The October peak comes from festive shopping. There is no drift that would need reweighting. Seasonality does mean the October–November test period has more Shopping spend than training saw.
- **Payment methods:** UPI 53%, card 23%, cash 13%, bank transfer 7%, other 4%.

### Splits (time-based, scorable rows only)

| Split | Months | Rows | Injected anomalies | Rate | Legitimate large |
|---|---|---|---|---|---|
| Train | Dec 2025 – Jul 2026 | 60,113 | 1,147 | 1.91% | 175 |
| Valid | Aug – Sep 2026 | 16,288 | 365 | 2.24% | 59 |
| Test | Oct – Nov 2026 | 17,079 | 436 | 2.55% | 53 |

The rate rises over time because anomalies are injected only after each user's first 60 days. The training data contains anomalies, as real data would. Isolation Forest is unsupervised and doesn't need clean training data, but it does need anomalies to be rare.

### Features

![Feature distributions](figures/eda/05-feature-distributions.png)

- **Each injected type separates on the feature designed for it.** Spikes and ×10 typos show up on `amount_z_category` (median 3.6 and 4.3 against 0.0 for normal rows). Duplicates show up only on `same_day_duplicates`. Odd payments show up on `payment_method_share` (median 0.01 against 0.41). Rare-category spends show up on `category_share = 0` and `log_days_since_category` at its 180-day cap.
- **Duplicate bursts look completely normal on every amount feature.** Only one of the nine features can find them, and Isolation Forest picks a feature at random for each split, so it may rank them low. T29 checks this.
- **Legitimate large purchases look like anomalies** on the amount features (median `amount_z_category` 3.5). Some of them will be flagged, and the evaluation should report that honestly, not tune it away.

![Feature correlation](figures/eda/06-feature-correlation.png)

- **Redundant features.** `log_amount` and `amount_z_user` have a Spearman correlation of 0.93, and `amount_z_user` and `amount_z_category` 0.78. Four of the nine features mostly measure "the amount is large", so in a forest that picks features at random they get about four-ninths of the splits. T29 tries dropping some of them.
- `category_share` and `log_days_since_category` are moderately related (−0.65), as expected: a category you rarely use is one you haven't used recently.

### Decisions for preprocessing (T27)

1. **Keep the features as computed.** No extra scaling: Isolation Forest splits on thresholds, so linear scaling doesn't change it. The log transforms are already built into the features.
2. **Clip extreme values** to fixed, documented bounds, so that a single absurd entry (a ₹10 crore typo) can't stretch a feature's range and squeeze every other split. (T27 changed this: the bounds are fixed domain limits, not learned from training data.)
3. **Fail loudly on bad input.** Missing or non-finite values must raise an error, not be silently imputed. EDA found none, so any that appear at inference time point to a bug.
4. **Split by time.** Fit on Train, choose the threshold and any feature changes on Valid, and report on Test once.

## T27 — Preprocessing pipeline

The code is in `ml/preprocessing/`:

| Step | Where | What |
|---|---|---|
| Features | `features.py` | expense plus the user's earlier expenses → 9 numbers (T24). Standard library only, and shared with the backend |
| Dataset | `dataset.py` | loads the CSV, builds and caches the feature table (rebuilt when the CSV's hash changes), time-based split |
| Pipeline | `pipeline.py` | scikit-learn `Pipeline`: `ColumnTransformer` (select features by name, check values, clip) → `IsolationForest` |

**What the preprocessing step does**
1. **Selects the 9 feature columns by name.** A missing column raises an error. Extra columns, such as labels, are dropped, so labels can't leak into the model even if they're passed in by mistake.
2. **Validates values.** NaN or infinite values raise an error. Nothing is imputed: a missing feature at scoring time means a bug.
3. **Clips to fixed bounds.** The bounds are generous domain limits that ordinary data sits far inside:

| Feature | Bounds |
|---|---|
| `log_amount` | 0 to ln(10¹⁰), i.e. ₹1 to the database's maximum |
| `amount_z_user`, `amount_z_category`, `log_ratio_category_max` | −10 to 10 |
| `category_share`, `payment_method_share` | 0 to 1 |
| `log_days_since_category` | 0 to ln(181) |
| `same_day_count`, `same_day_duplicates` | 0 to 20 |

**What it doesn't do**
- **No scaling or encoding.** Isolation Forest splits on per-feature thresholds, so scaling has no effect. The log transforms and per-user normalisation are already in the features.
- **No custom classes.** The fitted pipeline uses only scikit-learn and NumPy objects, so a saved model loads without this repo's code on the Python path. A test checks this by recording every class the unpickler loads.

**Tests** (`ml/tests/test_pipeline.py`) check:
- the time split is disjoint, in date order, and contains scorable rows only;
- values are clipped to the documented bounds;
- columns are selected by name, regardless of order or extra columns;
- a missing column, NaN or infinity fails loudly;
- training is reproducible with a fixed seed;
- the saved pipeline needs only library code to load.

To run them: `.venv/Scripts/python -m unittest discover -s tests -t .` from `ml/`. Without pandas or scikit-learn the pipeline tests are skipped and the standard-library tests still run.

## T28 — Isolation Forest baseline

To reproduce, run `.venv/Scripts/python train.py` from `ml/`. Fitting takes about 6 s, and the report is written to `ml/data/train_report.json`.

| Setting | Value | Why |
|---|---|---|
| Model | `IsolationForest(n_estimators=300, max_samples=256, random_state=42)` | standard sub-sample size; 300 trees make scores stable |
| Training data | the Train split, 60,113 scorable expenses | labels are never used to fit |
| Threshold | anomaly score ≥ **0.5882** | the score of the most unusual **2%** of training expenses: about 1 in 50 flagged, a review load a user can handle. It is chosen **without labels**, as it would have to be on real data |
| Score | `−score_samples`; higher means more unusual, roughly 0.35–0.80 | |

### Validation results (Aug – Sep 2026)

These numbers are only possible because the labels are synthetic.

| Metric | Value |
|---|---|
| Expenses flagged | 316 of 16,288 (1.94%) |
| Precision (flags that are injected anomalies) | 0.42 |
| Recall (injected anomalies flagged) | 0.37 |
| ROC-AUC | 0.95 |
| Average precision | 0.35, against a 2.2% base rate (16× better than random) |
| Legitimate large purchases flagged | 48 of 59 |

| Injected type | Recall |
|---|---|
| `rare_category_large` | 0.80 |
| `decimal_slip` | 0.46 |
| `duplicate_burst` | 0.35 |
| `amount_spike` | 0.26 |
| `odd_payment_large` | 0.03 |

**Reading it**
- **The ranking is good** (ROC-AUC 0.95). The 2% cut-off is the bottleneck: there are more injected anomalies (2.2%) than flags, and the genuine large purchases use up 48 of the 316 flags.
- **Large payments made an unusual way are almost never caught.** They are only 4–8× the category median, and the payment method is one feature out of nine.
- **Duplicate bursts are caught only a third of the time.** As T26 predicted, only one feature sees them.
- **Train and validation numbers are close** (precision 0.41 against 0.42), so there is no sign of overfitting to the training months.

T29 tries feature changes on the validation split, then evaluates once on Test.
