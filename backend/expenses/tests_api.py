"""API tests for expenses (T10) and categories (T11)."""

from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Expense

User = get_user_model()


class OwnerAPITestCase(APITestCase):
    def setUp(self):
        self.asha = User.objects.create_user(email='asha@example.com', password='x')
        self.ravi = User.objects.create_user(email='ravi@example.com', password='x')
        self.food = Category.objects.get(user=None, name='Food & Dining')
        self.travel = Category.objects.get(user=None, name='Travel')
        self.client.force_authenticate(self.asha)

    def make_expense(self, user=None, **kwargs):
        values = {
            'user': user or self.asha,
            'category': self.food,
            'amount': Decimal('250.00'),
            'spent_on': date(2026, 12, 10),
            'description': 'Lunch',
        }
        values.update(kwargs)
        return Expense.objects.create(**values)


class ExpenseCreateTests(OwnerAPITestCase):
    url = reverse('expense-list')

    def payload(self, **overrides):
        data = {
            'amount': '1299.50',
            'spent_on': '2026-12-12',
            'description': '  Groceries for the week  ',
            'category': self.food.pk,
            'payment_method': 'upi',
        }
        data.update(overrides)
        return data

    def test_create_expense(self):
        response = self.client.post(self.url, self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['amount'], '1299.50')
        self.assertEqual(response.data['description'], 'Groceries for the week')
        self.assertEqual(response.data['category_name'], 'Food & Dining')
        expense = Expense.objects.get(pk=response.data['id'])
        self.assertEqual(expense.user, self.asha)
        self.assertEqual(expense.amount, Decimal('1299.50'))

    def test_owner_is_always_the_requesting_user(self):
        response = self.client.post(self.url, self.payload(user=self.ravi.pk), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Expense.objects.get(pk=response.data['id']).user, self.asha)

    def test_payment_method_defaults_to_other(self):
        data = self.payload()
        del data['payment_method']
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.data['payment_method'], 'other')

    def test_invalid_amounts_rejected(self):
        for amount in ('0', '-5', '0.001', '12.345', '10000000000.00', 'abc', ''):
            with self.subTest(amount=amount):
                response = self.client.post(self.url, self.payload(amount=amount), format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('amount', response.data)

    def test_future_date_rejected_but_today_allowed(self):
        today = timezone.localdate()
        future = self.client.post(self.url, self.payload(spent_on=str(today + timedelta(days=1))), format='json')
        self.assertEqual(future.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('spent_on', future.data)
        ok = self.client.post(self.url, self.payload(spent_on=str(today)), format='json')
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)

    def test_today_uses_indian_time(self):
        # 20:00 UTC on 15 Dec is 01:30 IST on 16 Dec, so 16 Dec is "today", not the future.
        instant = timezone.datetime(2026, 12, 15, 20, 0, tzinfo=timezone.UTC)
        with mock.patch('django.utils.timezone.now', return_value=instant):
            response = self.client.post(self.url, self.payload(spent_on='2026-12-16'), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_required_fields(self):
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ('amount', 'spent_on', 'description', 'category'):
            self.assertIn(field, response.data)

    def test_blank_description_and_bad_values_rejected(self):
        cases = {
            'description': '   ',
            'spent_on': '15/12/2026',
            'payment_method': 'cheque',
            'category': 'food',
        }
        for field, value in cases.items():
            with self.subTest(field=field):
                response = self.client.post(self.url, self.payload(**{field: value}), format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)

    def test_can_use_own_custom_category(self):
        pets = Category.objects.create(user=self.asha, name='Pets')
        response = self.client.post(self.url, self.payload(category=pets.pk), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_cannot_use_another_users_category(self):
        ravi_cat = Category.objects.create(user=self.ravi, name='Ravi only')
        for category in (ravi_cat.pk, 999999):
            with self.subTest(category=category):
                response = self.client.post(self.url, self.payload(category=category), format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.data['category'], ['Choose a valid category.'])


class ExpenseReadUpdateDeleteTests(OwnerAPITestCase):
    def detail(self, expense):
        return reverse('expense-detail', args=[expense.pk])

    def test_list_only_own_expenses_newest_first(self):
        older = self.make_expense(spent_on=date(2026, 12, 1))
        newer = self.make_expense(spent_on=date(2026, 12, 9))
        self.make_expense(user=self.ravi)
        response = self.client.get(reverse('expense-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual([row['id'] for row in response.data['results']], [newer.pk, older.pk])

    def test_list_is_paginated(self):
        for day in range(1, 26):
            self.make_expense(spent_on=date(2026, 11, day))
        first = self.client.get(reverse('expense-list'))
        self.assertEqual(first.data['count'], 25)
        self.assertEqual(len(first.data['results']), 20)
        self.assertIsNotNone(first.data['next'])
        small = self.client.get(reverse('expense-list'), {'page_size': 5, 'page': 2})
        self.assertEqual(len(small.data['results']), 5)

    def test_list_filters(self):
        dec_food = self.make_expense(spent_on=date(2026, 12, 5))
        dec_travel = self.make_expense(spent_on=date(2026, 12, 7), category=self.travel)
        nov_food = self.make_expense(spent_on=date(2026, 11, 30))

        def ids(**params):
            return {row['id'] for row in self.client.get(reverse('expense-list'), params).data['results']}

        self.assertEqual(ids(month='2026-12'), {dec_food.pk, dec_travel.pk})
        self.assertEqual(ids(category=self.travel.pk), {dec_travel.pk})
        self.assertEqual(ids(date_from='2026-11-30', date_to='2026-12-05'), {nov_food.pk, dec_food.pk})
        self.assertEqual(ids(month='2026-12', category=self.food.pk), {dec_food.pk})

    def test_invalid_filters_rejected(self):
        for params in (
            {'month': '2026-13'},
            {'month': 'december'},
            {'date_from': '2026/12/01'},
            {'category': 'food'},
            {'date_from': '2026-12-10', 'date_to': '2026-12-01'},
        ):
            with self.subTest(params=params):
                response = self.client.get(reverse('expense-list'), params)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_own_expense(self):
        expense = self.make_expense()
        response = self.client.get(self.detail(expense))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['description'], 'Lunch')

    def test_update_and_partial_update(self):
        expense = self.make_expense()
        full = {
            'amount': '300.00',
            'spent_on': '2026-12-11',
            'description': 'Dinner',
            'category': self.travel.pk,
            'payment_method': 'card',
            'notes': 'Airport',
        }
        response = self.client.put(self.detail(expense), full, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['category_name'], 'Travel')

        response = self.client.patch(self.detail(expense), {'amount': '320.75'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expense.refresh_from_db()
        self.assertEqual(expense.amount, Decimal('320.75'))
        self.assertEqual(expense.description, 'Dinner')

    def test_update_validates_like_create(self):
        expense = self.make_expense()
        ravi_cat = Category.objects.create(user=self.ravi, name='Ravi only')
        for data in ({'amount': '0'}, {'category': ravi_cat.pk}, {'spent_on': '2999-01-01'}):
            with self.subTest(data=data):
                response = self.client.patch(self.detail(expense), data, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_read_only_fields_ignored_on_update(self):
        expense = self.make_expense()
        self.client.patch(self.detail(expense), {'id': 999, 'created_at': '2000-01-01T00:00:00Z'}, format='json')
        expense.refresh_from_db()
        self.assertNotEqual(expense.pk, 999)
        self.assertNotEqual(expense.created_at.year, 2000)

    def test_delete_own_expense(self):
        expense = self.make_expense()
        response = self.client.delete(self.detail(expense))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Expense.objects.filter(pk=expense.pk).exists())

    def test_other_users_expense_is_invisible(self):
        theirs = self.make_expense(user=self.ravi, description='Private')
        url = self.detail(theirs)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.patch(url, {'amount': '1.00'}, format='json').status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        theirs.refresh_from_db()
        self.assertEqual(theirs.amount, Decimal('250.00'))

    def test_unknown_or_malformed_id_is_404(self):
        for pk in (999999, 'abc'):
            with self.subTest(pk=pk):
                response = self.client.get(reverse('expense-detail', args=[pk]))
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_authentication_required(self):
        self.client.force_authenticate(None)
        expense = self.make_expense()
        for method, url in (
            ('get', reverse('expense-list')),
            ('post', reverse('expense-list')),
            ('get', self.detail(expense)),
            ('patch', self.detail(expense)),
            ('delete', self.detail(expense)),
        ):
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(self.client, method)(url).status_code, status.HTTP_401_UNAUTHORIZED)


class CategoryAPITests(OwnerAPITestCase):
    list_url = reverse('category-list')

    def detail(self, category):
        return reverse('category-detail', args=[category.pk])

    def test_list_defaults_then_own_categories(self):
        Category.objects.create(user=self.asha, name='Pets')
        Category.objects.create(user=self.ravi, name='Ravi only')
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [row['name'] for row in response.data]
        self.assertEqual(len(names), 12)
        self.assertEqual(names[-1], 'Pets')
        self.assertNotIn('Ravi only', names)
        self.assertTrue(all(row['is_default'] for row in response.data[:11]))
        self.assertFalse(response.data[-1]['is_default'])

    def test_create_custom_category(self):
        response = self.client.post(self.list_url, {'name': '  Pets  '}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'Pets')
        self.assertFalse(response.data['is_default'])
        self.assertEqual(Category.objects.get(pk=response.data['id']).user, self.asha)

    def test_category_name_validation(self):
        Category.objects.create(user=self.asha, name='Pets')
        Category.objects.create(user=self.ravi, name='Hobbies')
        cases = {
            'pets': 'You already have a category with this name.',
            'GROCERIES': 'A default category with this name already exists.',
            '   ': None,
            'x' * 51: None,
        }
        for name, message in cases.items():
            with self.subTest(name=name):
                response = self.client.post(self.list_url, {'name': name}, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                if message:
                    self.assertEqual(response.data['name'], [message])
        # Another user's category name does not clash.
        self.assertEqual(
            self.client.post(self.list_url, {'name': 'Hobbies'}, format='json').status_code,
            status.HTTP_201_CREATED,
        )

    def test_rename_own_category(self):
        pets = Category.objects.create(user=self.asha, name='Pets')
        Category.objects.create(user=self.asha, name='Kids')
        response = self.client.patch(self.detail(pets), {'name': 'pets'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)  # case change of itself is fine
        response = self.client.patch(self.detail(pets), {'name': 'Kids'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_default_categories_are_read_only(self):
        self.assertEqual(self.client.get(self.detail(self.food)).status_code, status.HTTP_200_OK)
        patch = self.client.patch(self.detail(self.food), {'name': 'Eating out'}, format='json')
        delete = self.client.delete(self.detail(self.food))
        self.assertEqual(patch.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(delete.status_code, status.HTTP_403_FORBIDDEN)
        self.food.refresh_from_db()
        self.assertEqual(self.food.name, 'Food & Dining')

    def test_other_users_category_is_invisible(self):
        theirs = Category.objects.create(user=self.ravi, name='Ravi only')
        url = self.detail(theirs)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.patch(url, {'name': 'Mine'}, format='json').status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Category.objects.filter(pk=theirs.pk, name='Ravi only').exists())

    def test_delete_unused_category(self):
        pets = Category.objects.create(user=self.asha, name='Pets')
        self.assertEqual(self.client.delete(self.detail(pets)).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(pk=pets.pk).exists())

    def test_delete_category_in_use_is_blocked(self):
        pets = Category.objects.create(user=self.asha, name='Pets')
        self.make_expense(category=pets)
        self.make_expense(category=pets)
        response = self.client.delete(self.detail(pets))
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('used by 2 expenses', response.data['detail'])
        self.assertTrue(Category.objects.filter(pk=pets.pk).exists())

    def test_authentication_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(self.list_url, {'name': 'X'}).status_code, status.HTTP_401_UNAUTHORIZED)
