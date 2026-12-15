# ExpenseIQ — Database Schema (T8)

**Status:** approved 2026-12-15 and implemented as Django models and migrations.

## Entity overview

```mermaid
erDiagram
    USER ||--o{ CATEGORY : "owns (custom only)"
    USER ||--o{ EXPENSE : owns
    USER ||--o{ BUDGET : owns
    CATEGORY ||--o{ EXPENSE : classifies
    CATEGORY ||--o{ BUDGET : "limits spending in"
    EXPENSE ||--o| ANOMALY_ASSESSMENT : "is assessed by"
```

| Model | Django app | Purpose |
|---|---|---|
| `User` | `users` | Account; signs in with email |
| `Category` | `expenses` | Shared default categories plus each user's own custom categories |
| `Expense` | `expenses` | A single spending transaction |
| `Budget` | `analytics` | Spending limit for one category in one month |
| `AnomalyAssessment` | `analytics` | Isolation Forest result for one expense |

All money is in **Indian rupees (INR, ₹)**, the single app-wide currency (`CURRENCY_CODE = 'INR'` in settings; multi-currency is out of scope), stored as `DECIMAL(12, 2)`. Floats are never used for money.

## Tables

### User (`users.User`)

Custom user model extending Django's `AbstractUser`, set as `AUTH_USER_MODEL = 'users.User'`.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | auto |
| `email` | varchar(254) | **unique**, required; used as the login field (`USERNAME_FIELD`) |
| `username` | varchar(150) | kept from `AbstractUser`, optional display name, not used for login |
| `password` | varchar(128) | hashed by Django; never stored in plain text |
| `first_name`, `last_name` | varchar(150) | optional |
| `is_active`, `is_staff`, `is_superuser`, `date_joined`, `last_login` | — | standard Django fields |

Emails are lower-cased before saving so `A@x.com` and `a@x.com` cannot register twice.

### Category (`expenses.Category`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | auto |
| `user` | FK → User, **nullable** | `NULL` = shared default category (read-only for everyone); set = custom category owned by that user. `ON DELETE CASCADE` |
| `name` | varchar(50) | required, trimmed |
| `created_at` | timestamptz | auto |

Constraints:
- A user's custom category names are unique per user, ignoring case: `UNIQUE (user_id, LOWER(name)) WHERE user_id IS NOT NULL`.
- Default category names are unique, ignoring case: `UNIQUE (LOWER(name)) WHERE user_id IS NULL`.

The defaults are created by a data migration: Food & Dining, Groceries, Transport, Housing & Rent, Utilities, Health, Shopping, Entertainment, Education, Travel, Other.

A user sees the defaults plus their own categories. They can only edit or delete their own.

### Expense (`expenses.Expense`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | auto |
| `user` | FK → User | required, `ON DELETE CASCADE` |
| `category` | FK → Category | required, `ON DELETE PROTECT` |
| `amount` | decimal(12,2) | required, `CHECK (amount > 0)` |
| `spent_on` | date | required; the day the money was spent (not when it was recorded) |
| `description` | varchar(255) | required, e.g. "Lunch with team" |
| `payment_method` | varchar(20) | one of `cash`, `card`, `upi`, `bank_transfer`, `other`; default `other` |
| `notes` | text | optional |
| `created_at` | timestamptz | auto |
| `updated_at` | timestamptz | auto |

Indexes:
- `(user_id, spent_on DESC)`: the expense list and monthly summaries.
- `(user_id, category_id, spent_on)`: category breakdowns and budget usage.

Validation the database can't express (enforced in the serializer):
- `category` must be a default category or one owned by the same user.
- `spent_on` may not be in the future.

### Budget (`analytics.Budget`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | auto |
| `user` | FK → User | required, `ON DELETE CASCADE` |
| `category` | FK → Category | required, `ON DELETE CASCADE` |
| `month` | date | always the 1st of the month: `CHECK (EXTRACT(DAY FROM month) = 1)` |
| `amount` | decimal(12,2) | required, `CHECK (amount > 0)` |
| `created_at`, `updated_at` | timestamptz | auto |

Constraints: `UNIQUE (user_id, category_id, month)`, so there is one budget per category per month.

Amount spent against a budget is **calculated** from `Expense` when requested. It is not stored, so it can never drift from the real transactions. The category rule from `Expense` applies here too.

### AnomalyAssessment (`analytics.AnomalyAssessment`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | auto |
| `expense` | **one-to-one** → Expense | `ON DELETE CASCADE` |
| `score` | double precision | raw Isolation Forest score (lower = more unusual) |
| `is_flagged` | boolean | `true` if the score crosses the model's threshold |
| `model_version` | varchar(50) | which saved model produced the result |
| `assessed_at` | timestamptz | when the assessment ran |
| `dismissed_at` | timestamptz, nullable | set when the user reviews a flag and marks it as expected |

Ownership comes through `expense.user`, so every query filters on `expense__user = request.user`.

This is a separate table, not columns on `Expense`. That way expense create/update never depends on the model: if inference fails or is unavailable, the expense still saves and simply has no assessment yet. When an expense is edited, its assessment is recalculated, replacing the old row.

## Ownership and deletion rules

| Event | Result |
|---|---|
| User deleted | All their expenses, budgets, custom categories and assessments are deleted |
| Expense deleted | Its assessment is deleted |
| Category deleted while expenses use it | **Blocked** (`PROTECT`); the user must re-categorise those expenses first |
| Category deleted, no expenses | Allowed; its budgets are deleted with it |
| Default category | Cannot be edited or deleted through the API |

Every API query for expenses, budgets, custom categories and assessments is scoped to the signed-in user on the server.

## Deliberately left out of the MVP

- An overall monthly budget across all categories (the total is shown as the sum of category budgets).
- Recurring expenses, tags, receipts and attachments.
- Storing the feature values used for each assessment. Add this later if it's needed to explain individual flags.
- Soft deletes and audit history.
