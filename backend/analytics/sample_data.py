"""Known sample transactions for T23. Expected figures are worked out by hand in
docs/analytics-verification.md; tests_sample.py checks the API against them."""

from datetime import date
from decimal import Decimal

# (category name, amount, day spent, description)
TRANSACTIONS = {
    date(2026, 12, 1): [
        ('Housing & Rent', '18000.00', 1, 'December rent'),
        ('Groceries', '2340.75', 1, 'Monthly groceries'),
        ('Food & Dining', '450.00', 2, 'Dinner out'),
        ('Utilities', '1499.00', 5, 'Electricity bill'),
        ('Food & Dining', '1280.50', 6, 'Team lunch'),
        ('Transport', '120.00', 6, 'Auto rickshaw'),
        ('Transport', '80.00', 9, 'Metro'),
        ('Entertainment', '649.00', 12, 'Streaming subscription'),
        ('Health', '3250.25', 14, 'Dental check-up'),
        ('Food & Dining', '99.99', 15, 'Coffee'),
    ],
    date(2026, 11, 1): [
        ('Housing & Rent', '18000.00', 1, 'November rent'),
        ('Food & Dining', '2100.00', 10, 'Restaurants'),
        ('Travel', '6400.00', 22, 'Train tickets'),
        ('Groceries', '1850.25', 30, 'Monthly groceries'),
    ],
    date(2026, 10, 1): [
        ('Housing & Rent', '18000.00', 1, 'October rent'),
        ('Food & Dining', '1500.00', 15, 'Restaurants'),
    ],
}

# December 2026 budgets: (category name, amount)
BUDGETS = [
    ('Food & Dining', '2000.00'),
    ('Groceries', '2000.00'),
    ('Entertainment', '1000.00'),
    ('Shopping', '1500.00'),
]


def load(user, categories):
    """Create the sample expenses and December budgets for `user`. `categories` maps name -> Category."""
    from expenses.models import Expense

    from .models import Budget

    for month, rows in TRANSACTIONS.items():
        for name, amount, day, description in rows:
            Expense.objects.create(
                user=user,
                category=categories[name],
                amount=Decimal(amount),
                spent_on=month.replace(day=day),
                description=description,
            )
    for name, amount in BUDGETS:
        Budget.objects.create(user=user, category=categories[name], month=date(2026, 12, 1), amount=Decimal(amount))
