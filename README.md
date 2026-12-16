# ExpenseIQ

ExpenseIQ is a personal expense-tracking application with a financial analytics layer and an ML-powered transaction anomaly detection feature.

> **MVP target:** a working end-to-end application in four days. The first version is an educational portfolio project, not a banking or fraud-prevention product.

## MVP goals

- User registration and login
- Create, view, update and delete personal expenses
- Organize expenses by category
- View monthly and category-wise spending analytics
- Set and monitor monthly budgets
- Flag statistically unusual transactions using an Isolation Forest model
- Review flagged transactions in the application

## Out of scope for the first version

- Bank, card or UPI integrations
- Automatic transaction imports
- Multi-currency support
- Investment or financial advice
- Advanced forecasting
- Automated financial actions

## Technology stack

| Layer | Technology |
|---|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend API | Python, Django, Django REST Framework |
| Database | PostgreSQL |
| Data analysis | Pandas, NumPy |
| Machine learning | Scikit-learn (Isolation Forest) |
| Charts | Recharts |
| API testing | Postman |
| Version control | Git and GitHub |

## Repository structure

```text
expenseiq/
├── frontend/                 # React application
│   ├── public/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       ├── hooks/
│       └── utils/
├── backend/                  # Django REST API
│   ├── config/               # Django project settings and URLs
│   ├── users/                # Authentication and user-related logic
│   ├── expenses/             # Expense and category APIs
│   ├── analytics/            # Summaries and budget APIs
│   ├── manage.py
│   └── requirements.txt
├── ml/                       # Offline ML development and inference
│   ├── data/                 # Local datasets; do not commit private data
│   ├── notebooks/            # EDA and experiments
│   ├── models/               # Saved model artifacts; review before committing
│   ├── preprocessing/        # Prediction-time features (features.py)
│   ├── synthetic/            # Reproducible synthetic dataset generator
│   ├── tests/
│   └── anomaly_detection.py
├── docs/
│   └── architecture.md
├── .env.example
├── .gitignore
├── TASKS.md
└── README.md
```

## Development principles

1. Build in small, independently testable tasks.
2. Ask the AI coding assistant to inspect the existing repository before editing.
3. Request a short implementation plan before each task.
4. Keep changes limited to the task; do not rewrite unrelated files.
5. Run the relevant tests or manual checks after every task.
6. Review the diff and understand important decisions before committing.
7. Never place secrets, real financial data or credentials in prompts, source control or screenshots.

## Prerequisites

Install these before development:

- Git
- Python (use a currently supported version compatible with the selected Django and ML dependencies)
- Node.js `^20.19.0` or `>=22.12.0` with npm (verified with Node.js 22.18.0 and npm 10.9.3)
- PostgreSQL
- VS Code or another editor
- Postman (or an equivalent API client)

## Local setup

The frontend, backend and PostgreSQL setup below is verified. Commands are shown for Windows PowerShell; macOS/Linux equivalents are noted where they differ.

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd expenseiq
```

### 2. Configure environment variables

Copy `.env.example` to `.env` in the repository root, then fill in local development values:

```powershell
Copy-Item .env.example .env   # macOS/Linux: cp .env.example .env
```

The Django backend reads this root `.env` file automatically (via `python-dotenv`). Variables already set in your shell take precedence over the file. `DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` are required; `DB_HOST` and `DB_PORT` default to `localhost` and `5432`. Never commit real `.env` files.

Generate a local secret key once the backend dependencies are installed (step 4):

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 3. Start PostgreSQL

Install PostgreSQL and make sure the server is running. Then open `psql` as the `postgres` superuser and create the ExpenseIQ user and database, using the same values as `DB_USER`, `DB_PASSWORD` and `DB_NAME` in your `.env`:

```sql
CREATE USER expenseiq_user WITH PASSWORD 'replace-me' CREATEDB;
CREATE DATABASE expenseiq OWNER expenseiq_user;
```

`CREATEDB` lets Django create and drop its temporary test database when you run `python manage.py test`.

### 4. Start the backend

From the repository root, create a virtual environment, install the pinned dependencies, apply migrations and start the development server:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/api/health/>; it should return `{"status": "ok"}`. Stop the server with `Ctrl+C`.

If a required variable is missing, Django stops with a message such as `DB_NAME environment variable is required.` If PostgreSQL is not running or the credentials are wrong, `migrate` fails with a connection error from `psycopg`.

### 5. Start the frontend

The frontend uses React 19.3.1, Vite 8.4.3, and Tailwind CSS 4.3.5.

From the repository root, install the locked dependencies and start the Vite development server:

```bash
cd frontend
npm ci
npm run dev
```

`npm ci` installs the exact dependency versions recorded in `package-lock.json`. Use `npm install` instead when you intentionally change dependencies.

Open <http://localhost:5173> in your browser and stop the development server with `Ctrl+C`.

To create a production build:

```bash
npm run build
```

Vite writes the production output to `frontend/dist/`. To preview that build locally, run `npm run preview`.

## Machine learning approach

The first anomaly-detection experiment will use **Isolation Forest** from Scikit-learn.

Planned workflow:

1. Create or obtain a suitable transaction dataset.
2. Explore distributions, missing values and category frequencies.
3. Define features using only information available at prediction time.
4. Split data appropriately and avoid data leakage.
5. Train and evaluate the model.
6. Inspect false positives and false negatives where labels are available.
7. Save the fitted preprocessing pipeline and model.
8. Expose a prediction interface through the backend.

An anomaly score is a signal for review, not proof of fraud. The model's usefulness depends on representative data, sensible features and evaluation.

## Four-day delivery plan

See [`TASKS.md`](TASKS.md) for the task-by-task checklist.

| Day | Date | Milestone |
|---|---|---|
| 1 | Tue 15 Dec 2026 | Requirements, repository, frontend/backend/database setup, database schema, authentication and expense APIs |
| 2 | Wed 16 Dec 2026 | Frontend screens and API integration |
| 3 | Thu 17 Dec 2026 | Analytics, budgets, dashboard, dataset preparation, EDA and anomaly model |
| 4 | Fri 18 Dec 2026 | ML API integration, end-to-end testing, UI polish, security checks, deployment and documentation |

## Definition of done

The MVP is considered complete when a user can:

- Register and log in.
- Create, edit, view and delete their own expenses.
- View spending summaries and category breakdowns.
- Create and view a monthly budget.
- See transactions flagged by the anomaly model.
- Understand that a flag indicates unusual activity, not confirmed fraud.

All user-specific API operations must enforce ownership on the server side.

## Project status

**Status:** Planning and scaffold stage.

No application features are implemented yet. Update this section as milestones are completed.
