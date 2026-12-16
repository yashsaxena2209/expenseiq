"""T23: analytics checked against known sample transactions (docs/analytics-verification.md).

Two kinds of check: (1) every figure equals the value worked out by hand, and (2) the endpoints agree with
each other and with the raw expense list, so the dashboard cannot drift from the underlying transactions.
"""

from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from expenses.models import Category, Expense

from . import sample_data

User = get_user_model()
NOW = datetime(2026, 12, 15, 6, 30, tzinfo=dt_timezone.utc)  # 12:00 IST, 15 Dec 2026


class SampleTransactionTests(APITestCase):
    def setUp(self):
        patcher = mock.patch('django.utils.timezone.now', return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = User.objects.create_user(email='sample@example.com', password='x')
        other = User.objects.create_user(email='noise@example.com', password='x')
        categories = {c.name: c for c in Category.objects.filter(user=None)}
        sample_data.load(self.user, categories)
        # Another user's data in the same months must never leak into the figures.
        sample_data.load(other, categories)
        Expense.objects.create(user=other, category=categories['Shopping'], amount=Decimal('5000'), spent_on=date(2026, 12, 3), description='x')
        self.client.force_authenticate(self.user)

    def get(self, name, **params):
        response = self.client.get(reverse(name), params)
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def expense_list(self, month):
        rows, page = [], 1
        while True:
            data = self.get('expense-list', month=month, page=page, page_size=100)
            rows += data['results']
            if not data['next']:
                return rows
            page += 1

    # --- 1. Hand-computed figures -------------------------------------------------------------

    def test_december_summary_matches_hand_calculation(self):
        s = self.get('analytics-summary', month='2026-12', months=3)
        self.assertEqual(s['total'], '27769.49')
        self.assertEqual(s['expense_count'], 10)
        self.assertEqual(s['daily_average'], '1851.30')  # 27769.49 / 15 days
        self.assertEqual(s['previous_month'], {'month': '2026-11', 'total': '28350.25'})
        self.assertEqual(s['change_percent'], -2.0)  # (27769.49 - 28350.25) / 28350.25
        self.assertEqual((s['largest_expense']['description'], s['largest_expense']['amount']), ('December rent', '18000.00'))
        self.assertEqual(
            s['budget'],
            {'total': '6500.00', 'spent': '4820.24', 'remaining': '1679.76', 'percent_used': 74.2, 'categories_over': 1},
        )
        self.assertEqual(
            [(row['month'], row['total'], row['count']) for row in s['trend']],
            [('2026-10', '19500.00', 2), ('2026-11', '28350.25', 4), ('2026-12', '27769.49', 10)],
        )

    def test_december_categories_match_hand_calculation(self):
        rows = self.get('analytics-categories', month='2026-12')['categories']
        self.assertEqual(
            [(r['category_name'], r['total'], r['count'], r['percent'], r['budget'], r['remaining'], r['over_budget']) for r in rows],
            [
                ('Housing & Rent', '18000.00', 1, 64.8, None, None, False),
                ('Health', '3250.25', 1, 11.7, None, None, False),
                ('Groceries', '2340.75', 1, 8.4, '2000.00', '-340.75', True),
                ('Food & Dining', '1830.49', 3, 6.6, '2000.00', '169.51', False),
                ('Utilities', '1499.00', 1, 5.4, None, None, False),
                ('Entertainment', '649.00', 1, 2.3, '1000.00', '351.00', False),
                ('Transport', '200.00', 2, 0.7, None, None, False),
                ('Shopping', '0.00', 0, 0.0, '1500.00', '1500.00', False),
            ],
        )

    def test_december_budgets_match_hand_calculation(self):
        budgets = self.client.get(reverse('budget-list'), {'month': '2026-12'}).data
        self.assertEqual(
            {b['category_name']: (b['spent'], b['remaining'], b['percent_used']) for b in budgets},
            {
                'Food & Dining': ('1830.49', '169.51', 91.5),
                'Groceries': ('2340.75', '-340.75', 117.0),
                'Entertainment': ('649.00', '351.00', 64.9),
                'Shopping': ('0.00', '1500.00', 0.0),
            },
        )

    # --- 2. Endpoints agree with each other and with the transactions --------------------------

    def test_figures_reconcile_with_the_expense_list(self):
        for month in ('2026-10', '2026-11', '2026-12'):
            with self.subTest(month=month):
                expenses = self.expense_list(month)
                listed_total = sum(Decimal(e['amount']) for e in expenses)
                summary = self.get('analytics-summary', month=month)
                categories = self.get('analytics-categories', month=month)

                self.assertEqual(Decimal(summary['total']), listed_total)
                self.assertEqual(summary['expense_count'], len(expenses))
                self.assertEqual(Decimal(categories['total']), listed_total)
                self.assertEqual(sum(Decimal(r['total']) for r in categories['categories']), listed_total)
                self.assertEqual(sum(r['count'] for r in categories['categories']), len(expenses))
                self.assertAlmostEqual(sum(r['percent'] for r in categories['categories']), 100.0, delta=0.05 * len(categories['categories']))

                by_category = {}
                for e in expenses:
                    by_category[e['category_name']] = by_category.get(e['category_name'], Decimal('0')) + Decimal(e['amount'])
                for row in categories['categories']:
                    self.assertEqual(Decimal(row['total']), by_category.get(row['category_name'], Decimal('0')), row['category_name'])

    def test_budgets_reconcile_with_categories_and_summary(self):
        budgets = self.client.get(reverse('budget-list'), {'month': '2026-12'}).data
        categories = {r['category_id']: r for r in self.get('analytics-categories', month='2026-12')['categories']}
        summary_budget = self.get('analytics-summary', month='2026-12')['budget']
        for budget in budgets:
            row = categories[budget['category']]
            self.assertEqual(budget['spent'], row['total'])
            self.assertEqual(budget['amount'], row['budget'])
            self.assertEqual(budget['remaining'], row['remaining'])
        self.assertEqual(Decimal(summary_budget['total']), sum(Decimal(b['amount']) for b in budgets))
        self.assertEqual(Decimal(summary_budget['spent']), sum(Decimal(b['spent']) for b in budgets))

    def test_trend_matches_each_months_summary(self):
        trend = self.get('analytics-summary', month='2026-12', months=3)['trend']
        for row in trend:
            self.assertEqual(row['total'], self.get('analytics-summary', month=row['month'])['total'], row['month'])

    def test_figures_follow_edits_and_deletes(self):
        coffee = Expense.objects.get(user=self.user, description='Coffee')
        response = self.client.patch(reverse('expense-detail', args=[coffee.pk]), {'amount': '199.99'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.get('analytics-summary', month='2026-12')['total'], '27869.49')
        food = next(r for r in self.get('analytics-categories', month='2026-12')['categories'] if r['category_name'] == 'Food & Dining')
        self.assertEqual((food['total'], food['remaining']), ('1930.49', '69.51'))

        rent = Expense.objects.get(user=self.user, description='December rent')
        self.assertEqual(self.client.delete(reverse('expense-detail', args=[rent.pk])).status_code, 204)
        summary = self.get('analytics-summary', month='2026-12')
        self.assertEqual((summary['total'], summary['expense_count']), ('9869.49', 9))
        self.assertEqual(summary['largest_expense']['description'], 'Dental check-up')
