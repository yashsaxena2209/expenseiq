# ExpenseIQ

ExpenseIQ is a personal expense-tracking application with a financial analytics layer and an ML-powered transaction anomaly detection feature.

> **MVP target:** a working end-to-end application in seven days. The first version is an educational portfolio project, not a banking or fraud-prevention product.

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
|---|---|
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
│   ├── preprocessing/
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
- Node.js LTS and npm
- PostgreSQL
- VS Code or another editor
- Postman (or an equivalent API client)

## Local setup

The exact commands and dependency versions will be finalized during Day 1 setup. The intended workflow is:

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd expenseiq
```

### 2. Configure environment variables

Copy `.env.example` to the appropriate local environment file(s), then fill in local development values. Never commit real `.env` files.

### 3. Start PostgreSQL

Create a local database and database user for ExpenseIQ. Keep credentials in environment variables.

### 4. Start the backend

Create and activate a Python virtual environment, install `backend/requirements.txt`, run Django migrations, and start the development server.

### 5. Start the frontend

Install frontend dependencies with npm and start the Vite development server.

> Setup commands will be added here once the actual project configuration and dependency versions have been created and tested. Do not assume this scaffold is already a runnable application.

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

## Seven-day delivery plan

See [`TASKS.md`](TASKS.md) for the task-by-task checklist.

| Day | Milestone |
|---|---|
| 1 | Requirements, repository, frontend/backend/database setup |
| 2 | Database schema, authentication and expense APIs |
| 3 | Frontend screens and API integration |
| 4 | Analytics, budgets and dashboard |
| 5 | Dataset preparation, EDA and anomaly model |
| 6 | ML API integration and end-to-end testing |
| 7 | UI polish, security checks, deployment and documentation |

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
