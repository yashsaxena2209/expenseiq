"""API tests for analytics (T19, T20) and budgets (T21), checked against known sample transactions."""

from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from expenses.models import Category, Expense

from .models import Budget

User = get_user_model()

# 06:30 UTC on 15 Dec 2026 = 12:00 IST, so "today" is 15 Dec 2026 and "this month" is 2026-12.
NOW = datetime(2026, 12, 15, 6, 30, tzinfo=dt_timezone.utc)


class AnalyticsTestCase(APITestCase):
    def setUp(self):
        patcher = mock.patch('django.utils.timezone.now', return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.asha = User.objects.create_user(email='asha@example.com', password='x')
        self.ravi = User.objects.create_user(email='ravi@example.com', password='x')
        self.food = Category.objects.get(user=None, name='Food & Dining')
        self.travel = Category.objects.get(user=None, name='Travel')
        self.groceries = Category.objects.get(user=None, name='Groceries')
        self.ravi_custom = Category.objects.create(user=self.ravi, name='Ravi only')
        self.client.force_authenticate(self.asha)

    def spend(self, amount, on, category=None, user=None, description='Item'):
        return Expense.objects.create(
            user=user or self.asha,
            category=category or self.food,
            amount=Decimal(amount),
            spent_on=on,
            description=description,
        )

    def seed(self):
        """Asha: Dec 5750.00 over 3 expenses, Nov 1000.00, Oct 200.00. Ravi's data must never appear."""
        self.spend('250.00', date(2026, 12, 1))
        self.spend('1000.00', date(2026, 12, 5))
        self.spend('4500.00', date(2026, 12, 10), self.travel, description='Flight to Goa')
        self.spend('1000.00', date(2026, 11, 30))
        self.spend('200.00', date(2026, 10, 15), self.travel)
        self.spend('9999.00', date(2026, 12, 3), user=self.ravi)
        self.spend('77.00', date(2026, 12, 3), self.ravi_custom, user=self.ravi)
        Budget.objects.create(user=self.ravi, category=self.food, month=date(2026, 12, 1), amount=Decimal('50'))


class MonthlySummaryTests(AnalyticsTestCase):
    url = reverse('analytics-summary')

    def test_summary_for_current_month(self):
        self.seed()
        data = self.client.get(self.url).data
        self.assertEqual(data['currency'], 'INR')
        self.assertEqual(data['month'], '2026-12')
        self.assertEqual(data['total'], '5750.00')
        self.assertEqual(data['expense_count'], 3)
        self.assertEqual(data['daily_average'], '383.33')  # 5750 / 15 days so far
        self.assertEqual(data['previous_month'], {'month': '2026-11', 'total': '1000.00'})
        self.assertEqual(data['change_percent'], 475.0)
        self.assertEqual(data['largest_expense']['description'], 'Flight to Goa')
        self.assertEqual(data['largest_expense']['amount'], '4500.00')
        self.assertIsNone(data['budget'])

    def test_trend_is_zero_filled_oldest_first(self):
        self.seed()
        data = self.client.get(self.url, {'months': 4}).data
        self.assertEqual(
            data['trend'],
            [
                {'month': '2026-09', 'total': '0.00', 'count': 0},
                {'month': '2026-10', 'total': '200.00', 'count': 1},
                {'month': '2026-11', 'total': '1000.00', 'count': 1},
                {'month': '2026-12', 'total': '5750.00', 'count': 3},
            ],
        )

    def test_trend_of_one_month_still_compares_with_previous(self):
        self.seed()
        data = self.client.get(self.url, {'months': 1}).data
        self.assertEqual(len(data['trend']), 1)
        self.assertEqual(data['previous_month']['total'], '1000.00')

    def test_past_month_uses_every_day_and_month_boundaries(self):
        self.seed()
        data = self.client.get(self.url, {'month': '2026-11'}).data
        self.assertEqual(data['total'], '1000.00')  # 30 Nov counted in Nov, 1 Dec not
        self.assertEqual(data['daily_average'], '33.33')  # 1000 / 30 days
        self.assertEqual(data['previous_month'], {'month': '2026-10', 'total': '200.00'})
        self.assertEqual(data['change_percent'], 400.0)

    def test_year_boundary(self):
        self.spend('100.00', date(2025, 12, 31))
        self.spend('300.00', date(2026, 1, 1))
        data = self.client.get(self.url, {'month': '2026-01', 'months': 2}).data
        self.assertEqual(data['total'], '300.00')
        self.assertEqual(data['previous_month'], {'month': '2025-12', 'total': '100.00'})
        self.assertEqual([row['month'] for row in data['trend']], ['2025-12', '2026-01'])

    def test_future_month_has_no_daily_average(self):
        data = self.client.get(self.url, {'month': '2027-02'}).data
        self.assertEqual(data['total'], '0.00')
        self.assertIsNone(data['daily_average'])

    def test_empty_account(self):
        data = self.client.get(self.url).data
        self.assertEqual(data['total'], '0.00')
        self.assertEqual(data['expense_count'], 0)
        self.assertEqual(data['daily_average'], '0.00')
        self.assertIsNone(data['change_percent'])  # no previous spending to compare with
        self.assertIsNone(data['largest_expense'])
        self.assertIsNone(data['budget'])

    def test_budget_totals(self):
        self.seed()
        dec = date(2026, 12, 1)
        Budget.objects.create(user=self.asha, category=self.food, month=dec, amount=Decimal('1000'))
        Budget.objects.create(user=self.asha, category=self.travel, month=dec, amount=Decimal('5000'))
        Budget.objects.create(user=self.asha, category=self.groceries, month=dec, amount=Decimal('2000'))
        Budget.objects.create(user=self.asha, category=self.food, month=date(2026, 11, 1), amount=Decimal('99'))
        budget = self.client.get(self.url).data['budget']
        self.assertEqual(
            budget,
            {'total': '8000.00', 'spent': '5750.00', 'remaining': '2250.00', 'percent_used': 71.9, 'categories_over': 1},
        )

    def test_invalid_params(self):
        for params in ({'month': '2026-13'}, {'month': 'Dec'}, {'month': '2026-1'}, {'months': '0'}, {'months': '25'}, {'months': 'x'}):
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)


class CategoryBreakdownTests(AnalyticsTestCase):
    url = reverse('analytics-categories')

    def test_breakdown_with_budgets(self):
        self.seed()
        dec = date(2026, 12, 1)
        Budget.objects.create(user=self.asha, category=self.food, month=dec, amount=Decimal('1000'))
        Budget.objects.create(user=self.asha, category=self.groceries, month=dec, amount=Decimal('2000'))
        data = self.client.get(self.url).data
        self.assertEqual(data['month'], '2026-12')
        self.assertEqual(data['total'], '5750.00')
        rows = [(r['category_name'], r['total'], r['count'], r['percent'], r['budget'], r['remaining'], r['over_budget']) for r in data['categories']]
        self.assertEqual(
            rows,
            [
                ('Travel', '4500.00', 1, 78.3, None, None, False),
                ('Food & Dining', '1250.00', 2, 21.7, '1000.00', '-250.00', True),
                ('Groceries', '0.00', 0, 0.0, '2000.00', '2000.00', False),
            ],
        )

    def test_other_users_categories_and_spending_excluded(self):
        self.seed()
        names = [r['category_name'] for r in self.client.get(self.url).data['categories']]
        self.assertNotIn('Ravi only', names)
        self.client.force_authenticate(self.ravi)
        data = self.client.get(self.url).data
        self.assertEqual(data['total'], '10076.00')
        self.assertEqual({r['category_name'] for r in data['categories']}, {'Food & Dining', 'Ravi only'})

    def test_custom_category_included(self):
        mine = Category.objects.create(user=self.asha, name='Pets')
        self.spend('500.00', date(2026, 12, 2), mine)
        row = self.client.get(self.url).data['categories'][0]
        self.assertEqual((row['category_name'], row['is_default'], row['percent']), ('Pets', False, 100.0))

    def test_empty_month(self):
        data = self.client.get(self.url, {'month': '2020-01'}).data
        self.assertEqual((data['total'], data['categories']), ('0.00', []))

    def test_invalid_month(self):
        self.assertEqual(self.client.get(self.url, {'month': '12-2026'}).status_code, status.HTTP_400_BAD_REQUEST)


class BudgetAPITests(AnalyticsTestCase):
    list_url = reverse('budget-list')

    def detail_url(self, budget):
        return reverse('budget-detail', args=[budget.pk])

    def test_create_budget_reports_spent(self):
        self.seed()
        response = self.client.post(self.list_url, {'category': self.food.pk, 'month': '2026-12', 'amount': '1000'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['month'], '2026-12')
        self.assertEqual(response.data['amount'], '1000.00')
        self.assertEqual(response.data['category_name'], 'Food & Dining')
        self.assertEqual((response.data['spent'], response.data['remaining'], response.data['percent_used']), ('1250.00', '-250.00', 125.0))
        budget = Budget.objects.get(pk=response.data['id'])
        self.assertEqual((budget.user, budget.month), (self.asha, date(2026, 12, 1)))

    def test_one_budget_per_category_per_month(self):
        Budget.objects.create(user=self.asha, category=self.food, month=date(2026, 12, 1), amount=Decimal('100'))
        response = self.client.post(self.list_url, {'category': self.food.pk, 'month': '2026-12', 'amount': '200'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('already have a budget', str(response.data['category']))
        # Same category, another month, is fine; so is the same category for another user.
        other = self.client.post(self.list_url, {'category': self.food.pk, 'month': '2027-01', 'amount': '200'}, format='json')
        self.assertEqual(other.status_code, status.HTTP_201_CREATED)

    def test_validation(self):
        cases = {
            'amount': {'category': self.food.pk, 'month': '2026-12', 'amount': '0'},
            'month': {'category': self.food.pk, 'month': '2026-12-01', 'amount': '10'},
            'category': {'category': self.ravi_custom.pk, 'month': '2026-12', 'amount': '10'},
        }
        for field, payload in cases.items():
            with self.subTest(field=field):
                response = self.client.post(self.list_url, payload, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
        missing = self.client.post(self.list_url, {}, format='json')
        for field in ('category', 'month', 'amount'):
            self.assertIn(field, missing.data)

    def test_list_is_own_and_filterable(self):
        self.seed()
        Budget.objects.create(user=self.asha, category=self.food, month=date(2026, 12, 1), amount=Decimal('1000'))
        Budget.objects.create(user=self.asha, category=self.travel, month=date(2026, 11, 1), amount=Decimal('300'))
        all_budgets = self.client.get(self.list_url).data
        self.assertEqual([(b['month'], b['category_name']) for b in all_budgets], [('2026-12', 'Food & Dining'), ('2026-11', 'Travel')])
        december = self.client.get(self.list_url, {'month': '2026-12'}).data
        self.assertEqual(len(december), 1)
        self.assertEqual(december[0]['spent'], '1250.00')
        november = self.client.get(self.list_url, {'month': '2026-11'}).data
        self.assertEqual(november[0]['spent'], '0.00')  # Oct travel spend not counted
        self.assertEqual(self.client.get(self.list_url, {'month': 'bad'}).status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_recalculates_spent(self):
        self.seed()
        budget = Budget.objects.create(user=self.asha, category=self.food, month=date(2026, 12, 1), amount=Decimal('1000'))
        response = self.client.patch(self.detail_url(budget), {'category': self.travel.pk, 'amount': '6000'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual((response.data['spent'], response.data['remaining'], response.data['percent_used']), ('4500.00', '1500.00', 75.0))

    def test_update_cannot_clash(self):
        dec = date(2026, 12, 1)
        Budget.objects.create(user=self.asha, category=self.food, month=dec, amount=Decimal('100'))
        travel = Budget.objects.create(user=self.asha, category=self.travel, month=dec, amount=Decimal('100'))
        response = self.client.patch(self.detail_url(travel), {'category': self.food.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        same = self.client.patch(self.detail_url(travel), {'amount': '150'}, format='json')
        self.assertEqual(same.status_code, status.HTTP_200_OK)

    def test_delete(self):
        budget = Budget.objects.create(user=self.asha, category=self.food, month=date(2026, 12, 1), amount=Decimal('100'))
        self.assertEqual(self.client.delete(self.detail_url(budget)).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Budget.objects.filter(pk=budget.pk).exists())

    def test_other_users_budget_is_not_found(self):
        theirs = Budget.objects.create(user=self.ravi, category=self.food, month=date(2026, 12, 1), amount=Decimal('100'))
        url = self.detail_url(theirs)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.patch(url, {'amount': '1'}, format='json').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Budget.objects.get(pk=theirs.pk).amount, Decimal('100'))
        self.assertEqual(self.client.get(self.list_url).data, [])
