# Analytics verification (T23)

The dashboard (T22) shows only what the analytics endpoints (T19–T21) return, so checking those endpoints against transactions with known answers checks the dashboard numbers. The dataset lives in `backend/analytics/sample_data.py`, and `backend/analytics/tests_sample.py` asserts every figure below. "Today" is fixed at 15 Dec 2026 (Asia/Kolkata).

Run: `cd backend && .venv\Scripts\python.exe manage.py test analytics`

## Sample transactions

| Month | Date | Category | Amount (₹) | Description |
|---|---|---|---:|---|
| Dec 2026 | 1 | Housing & Rent | 18,000.00 | December rent |
| | 1 | Groceries | 2,340.75 | Monthly groceries |
| | 2 | Food & Dining | 450.00 | Dinner out |
| | 5 | Utilities | 1,499.00 | Electricity bill |
| | 6 | Food & Dining | 1,280.50 | Team lunch |
| | 6 | Transport | 120.00 | Auto rickshaw |
| | 9 | Transport | 80.00 | Metro |
| | 12 | Entertainment | 649.00 | Streaming subscription |
| | 14 | Health | 3,250.25 | Dental check-up |
| | 15 | Food & Dining | 99.99 | Coffee |
| Nov 2026 | 1 | Housing & Rent | 18,000.00 | November rent |
| | 10 | Food & Dining | 2,100.00 | Restaurants |
| | 22 | Travel | 6,400.00 | Train tickets |
| | 30 | Groceries | 1,850.25 | Monthly groceries |
| Oct 2026 | 1 | Housing & Rent | 18,000.00 | October rent |
| | 15 | Food & Dining | 1,500.00 | Restaurants |

December budgets: Food & Dining ₹2,000, Groceries ₹2,000, Entertainment ₹1,000, Shopping ₹1,500.

A second user has the same transactions plus a ₹5,000 Shopping expense; none of it may appear in the first user's figures.

## Expected figures (worked by hand)

**Monthly summary, December 2026**

| Figure | Working | Expected |
|---|---|---:|
| Total | sum of the 10 December rows | ₹27,769.49 |
| Expenses | | 10 |
| Daily average | 27,769.49 ÷ 15 days so far | ₹1,851.30 |
| Previous month | 18,000 + 2,100 + 6,400 + 1,850.25 | ₹28,350.25 |
| Change | (27,769.49 − 28,350.25) ÷ 28,350.25 | −2.0% |
| Largest expense | | December rent, ₹18,000.00 |
| Trend (Oct, Nov, Dec) | | ₹19,500.00 · ₹28,350.25 · ₹27,769.49 |
| Budget total | 2,000 + 2,000 + 1,000 + 1,500 | ₹6,500.00 |
| Budget spent | 1,830.49 + 2,340.75 + 649.00 + 0 | ₹4,820.24 |
| Budget left | 6,500 − 4,820.24 | ₹1,679.76 (74.2% used, 1 category over) |

**Spending by category, December 2026** (share = category ÷ 27,769.49)

| Category | Spent | Expenses | Share | Budget | Left |
|---|---:|---:|---:|---:|---:|
| Housing & Rent | ₹18,000.00 | 1 | 64.8% | — | — |
| Health | ₹3,250.25 | 1 | 11.7% | — | — |
| Groceries | ₹2,340.75 | 1 | 8.4% | ₹2,000.00 | −₹340.75 (over) |
| Food & Dining | ₹1,830.49 | 3 | 6.6% | ₹2,000.00 | ₹169.51 |
| Utilities | ₹1,499.00 | 1 | 5.4% | — | — |
| Entertainment | ₹649.00 | 1 | 2.3% | ₹1,000.00 | ₹351.00 |
| Transport | ₹200.00 | 2 | 0.7% | — | — |
| Shopping | ₹0.00 | 0 | 0.0% | ₹1,500.00 | ₹1,500.00 |

Shares are rounded to one decimal, so they add up to 99.9% rather than 100%.

## Consistency checks

Apart from the fixed answers, the tests check that, for October, November and December:

- the summary total and count equal the sum and count of `/api/expenses/?month=` (every page);
- category totals add up to the month total and match the expense list grouped by category;
- each budget's spent, amount and remaining equal its category row, and the summary's budget totals equal the sum of the budgets;
- every trend bar equals that month's own summary total;
- figures change straight away after an expense is edited (Coffee ₹99.99 → ₹199.99 gives ₹27,869.49) or deleted (removing rent gives ₹9,869.49, with Dental check-up as the new largest expense).

Mutation check: removing the per-user filter from the category totals made 6 of the 7 tests fail.

## Checking the dashboard by hand

Add the December rows above to a fresh account. The dashboard should show the same figures, with one exception: the daily average uses the real date, so on 16 Dec it shows ₹27,769.49 ÷ 16 = ₹1,735.59.
