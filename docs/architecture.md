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

## Initial API areas

Exact paths and request/response schemas will be agreed during backend implementation.

- Authentication: registration, login, current user
- Expenses: list, create, retrieve, update, delete
- Categories: list and manage defaults as appropriate
- Analytics: monthly summary and category breakdown
- Budgets: create, list and update
- Anomalies: assess a transaction or retrieve assessments

## Important design constraints

- The backend is the authority for authorization; hiding UI elements is not security.
- Every expense and budget query must be scoped to the authenticated user.
- Never expose database credentials, signing secrets or API keys in frontend code.
- Do not send real personal financial records to an external model without explicit informed consent.
- Treat anomaly scores as review signals, not fraud verdicts.
- Keep ordinary expense CRUD working if the ML component is unavailable.
- Avoid premature microservices. The first version can call the ML module inside the Django backend process.
