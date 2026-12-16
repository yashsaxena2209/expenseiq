# ExpenseIQ — Architecture Notes

## High-level architecture

```text
React + Vite frontend
        |
        | HTTPS / JSON API
        v
Django REST Framework backend
        |
        +---- PostgreSQL
        |
        +---- ML inference module
                    |
                    +---- preprocessing pipeline
                    +---- Isolation Forest model
```

## Responsibilities

### Frontend
- Authentication screens and session handling
- Expense and budget forms
- Dashboard and charts
- Anomaly review interface
- API error, loading and empty states

### Backend
- Authentication and authorization
- Expense and category CRUD
- Budget and analytics endpoints
- Input validation and business rules
- Calling the ML inference module
- Ensuring users can access only their own records

### Database
Initial entities to consider:
- User
- Category
- Expense
- Budget
- Anomaly assessment (optional; decide after defining inference behavior)

All user-owned records must have an explicit ownership relationship.

### ML
- Dataset exploration and preparation
- Feature engineering
- Training and evaluation
- Persisting preprocessing and model artifacts
- Producing an anomaly score/flag for backend consumption

Problem definition, prediction-time features and the synthetic dataset (T24/T25) are in [anomaly-detection.md](anomaly-detection.md). Feature code is `ml/preprocessing/features.py` (standard library only), shared by training and, later, backend inference.

## Initial API areas

Exact paths and request/response schemas will be agreed during backend implementation.

- Authentication: registration, login, current user
- Expenses: list, create, retrieve, update, delete
- Categories: list and manage defaults as appropriate
- Analytics: monthly summary and category breakdown
- Budgets: create, list and update
- Anomalies: assess a transaction or retrieve assessments

## Authentication (implemented in T9)

JWT bearer tokens via `djangorestframework-simplejwt`. Send `Authorization: Bearer <access>` on every API request. Accounts sign in with email; emails are matched without regard to case.

| Endpoint | Auth | Body | Success |
|---|---|---|---|
| `POST /api/auth/register/` | none | `email`, `password`, optional `first_name`, `last_name` | `201` `{user, access, refresh}` |
| `POST /api/auth/login/` | none | `email`, `password` | `200` `{user, access, refresh}` |
| `POST /api/auth/refresh/` | none | `refresh` | `200` `{access, refresh}` (new refresh; the old one is revoked) |
| `POST /api/auth/logout/` | access token | `refresh` | `205`; that refresh token is revoked |
| `GET /api/auth/me/` | access token | — | `200` `{id, email, first_name, last_name, date_joined}` |
| `PATCH /api/auth/me/` | access token | `first_name`, `last_name` | `200` user (other fields are ignored) |
| `POST /api/auth/email/` | access token | `new_email`, `current_password` | `200` user |
| `POST /api/auth/password/` | access token | `current_password`, `new_password` | `200` `{access, refresh}`; every other refresh token is revoked |
| `POST /api/auth/sign-out-everywhere/` | access token | — | `205`; every refresh token of the account is revoked |
| `POST /api/auth/delete-account/` | access token | `current_password` | `204`; the user and all their data are deleted |

- Access tokens last 15 minutes and refresh tokens 1 day. Refresh tokens rotate on each use and are blacklisted after rotation or logout.
- Register, login and refresh are rate-limited per client IP (`AUTH_THROTTLE_RATE`, default `10/minute`); over the limit returns `429`.
- Passwords are checked with Django's validators (minimum length, common passwords, all-numeric, similarity to email/name).
- Email, password and delete-account need the current password and have their own rate limit (`ACCOUNT_THROTTLE_RATE`, default `10/minute`). A wrong current password is a `400` field error, not `401`, so the client doesn't treat it as an expired session.
- Revoking refresh tokens (password change, sign out everywhere) can't recall access tokens already issued; those stop working within 15 minutes. Deleting the account invalidates them at once, because the user no longer exists.
- Wrong password and unknown email return the same `401` error. Register does reveal whether an email is already registered, which is accepted for the MVP.

## Expenses and categories (implemented in T10–T11)

All endpoints need `Authorization: Bearer <access>`. Every query is scoped to the signed-in user: another user's records return `404`, as if they did not exist.

| Endpoint | Purpose |
|---|---|
| `GET /api/expenses/` | List own expenses, newest first, paginated (`?page=`, `?page_size=` up to 100; 20 by default). Filters: `category=<id>`, `month=YYYY-MM`, `date_from=YYYY-MM-DD`, `date_to=YYYY-MM-DD` |
| `POST /api/expenses/` | Create: `amount`, `spent_on`, `description`, `category`, optional `payment_method` (`cash`, `card`, `upi`, `bank_transfer`, `other`; default `other`) and `notes` |
| `GET / PUT / PATCH / DELETE /api/expenses/<id>/` | Retrieve, update or delete one expense |
| `GET /api/categories/` | Default categories, then the user's own (not paginated) |
| `POST /api/categories/` | Create a custom category: `name` |
| `GET / PUT / PATCH / DELETE /api/categories/<id>/` | Manage a custom category |

Validation:
- `amount`: INR, greater than 0, at most 2 decimal places and 10 digits before the decimal point.
- `spent_on`: not after today in Indian time (`TIME_ZONE = 'Asia/Kolkata'`).
- `description`: required, at most 255 characters, surrounding spaces trimmed.
- `category`: must be a default category or one of the user's own.
- Category `name`: required, at most 50 characters, and must not match (ignoring case) another of the user's categories or a default category.
- Default categories return `403` on edit or delete. Deleting a category that expenses still use returns `409` with how many expenses use it.

## Ownership enforcement (T12)

Every view that exposes user-owned records uses `config.permissions.OwnerScopedMixin`:

- It filters every query to the signed-in user, so other users' records return `404`, as if they did not exist.
- It sets the owner from the login on create; any `user` value sent in the request is ignored.
- `IsOwner` re-checks each record as a second layer. Set `owner_field` for indirect ownership, e.g. `'expense__user'` for anomaly assessments.

Checklist for new endpoints (budgets, analytics, anomalies):

1. Use `OwnerScopedMixin` (or filter on `request.user` explicitly for aggregate endpoints).
2. Never accept `user` from the request body.
3. Validate any related id the client sends (e.g. category) against records the user can see.
4. Add cross-user tests. `config/tests.py` automatically fails if a new route is reachable without a token, unless it is added to `PUBLIC_ROUTES`.

## Analytics and budgets (T19–T21)

All amounts are INR strings with two decimals (`"5750.00"`); months are `YYYY-MM` and default to the current month in Asia/Kolkata. Every query is limited to the signed-in user.

- `GET /api/analytics/summary/?month=&months=6`: `total`, `expense_count`, `daily_average` (total ÷ days so far for the current month, ÷ days in month for past months, `null` for future months), `largest_expense`, `previous_month`, `change_percent` (`null` when the previous month had no spending), `budget` (sum of category budgets with `spent`, `remaining`, `percent_used`, `categories_over`; `null` when no budgets exist) and a zero-filled `trend` of 1–24 months, oldest first.
- `GET /api/analytics/categories/?month=`: categories with spending or a budget that month, largest spend first, each with `total`, `count`, `percent` of the month, `budget`, `remaining` and `over_budget`.
- `/api/budgets/` (CRUD, `?month=` filter, not paginated): one budget per category per month (400 on a duplicate). `spent`, `remaining` and `percent_used` are calculated from expenses on every request and never stored. Categories must be visible to the user; another user's budget returns 404.
- Dashboard (T22): hero total with change vs the previous month, tiles for count, daily average, budget used and largest expense, a 6-month column chart (select a month to view it) and category bars with dashed budget ticks. Charts are hand-written SVG/HTML (no chart library), with hover and keyboard tooltips and a "Show as table" view; the series colour `#10b981` passed the dataviz palette validator on the dark card surface.
- Verification (T23): `docs/analytics-verification.md` lists known sample transactions and the hand-worked figures the tests assert.
- Frontend: `/budgets` shows a month's budgets with usage bars (amber from 80%, red over 100%), inline edit and remove, an add form, and "copy from previous month" when a month has none.

## Frontend data flow (T14–T17)

- All HTTP goes through `frontend/src/services/api.js`: `apiRequest` attaches the in-memory access token and refreshes it once on a 401; `ApiError.fieldErrors` carries DRF field errors so forms can show them on the right input.
- Feature services wrap the endpoints: `services/auth.js` (register, login, me, logout) and `services/expenses.js` (expense CRUD with `month`, `category`, `page` filters; categories list).
- Screens: `/expenses` (list with month and category filters and pagination, all kept in the URL; delete with an inline confirm), `/expenses/new` and `/expenses/:id/edit` (shared form).
- Client checks in `utils/validation.js` mirror the backend rules (amount > 0 with at most 2 decimals, no future date in Asia/Kolkata, description and category required) for instant feedback; the backend remains the authority.
- Opening another user's expense id shows "doesn't exist or isn't yours" because the API answers 404 for it.

## Important design constraints

- The backend is the authority for authorization; hiding UI elements is not security.
- Every expense and budget query must be scoped to the authenticated user.
- Never expose database credentials, signing secrets or API keys in frontend code.
- Do not send real personal financial records to an external model without explicit informed consent.
- Treat anomaly scores as review signals, not fraud verdicts.
- Keep ordinary expense CRUD working if the ML component is unavailable.
- Avoid premature microservices. The first version can call the ML module inside the Django backend process.
