"""Cross-cutting security tests (T12 ownership, T13 API coverage)."""

import re
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from rest_framework import status
from rest_framework.test import APIRequestFactory, APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from config.permissions import IsOwner
from expenses.models import Category, Expense

User = get_user_model()
PASSWORD = 'Rupee-Ledger-2026!'

# Routes that are deliberately reachable without signing in.
PUBLIC_ROUTES = {'api/health/', 'api/auth/register/', 'api/auth/login/', 'api/auth/refresh/'}


def api_routes(patterns=None, prefix=''):
    """Yield every concrete URL under the project, with path parameters filled in."""
    for entry in patterns if patterns is not None else get_resolver().url_patterns:
        pattern = str(entry.pattern)
        if pattern.startswith('admin'):
            continue  # Django admin: staff-only session login, tested by Django itself
        if isinstance(entry, URLResolver):
            yield from api_routes(entry.url_patterns, prefix + pattern)
        elif isinstance(entry, URLPattern):
            route = prefix + pattern
            if 'format' in route:
                continue  # .json / .api suffix variants of the same views
            route = re.sub(r'\(\?P<pk>[^)]*\)', '1', route).replace('^', '').replace('$', '')
            route = re.sub(r'<[^>]+>', '1', route)
            yield route


class EveryEndpointRequiresAuthTests(APITestCase):
    """Fails if a new endpoint is added without authentication (unless listed as public)."""

    def test_routes_discovered(self):
        routes = set(api_routes())
        for expected in ('api/expenses/', 'api/expenses/1/', 'api/categories/1/', 'api/auth/me/'):
            self.assertIn(expected, routes)

    def test_non_public_routes_reject_anonymous_requests(self):
        for route in sorted(set(api_routes()) - PUBLIC_ROUTES):
            for method in ('get', 'post', 'put', 'patch', 'delete'):
                with self.subTest(route=route, method=method):
                    response = getattr(self.client, method)('/' + route, format='json')
                    self.assertIn(
                        response.status_code,
                        (status.HTTP_401_UNAUTHORIZED, status.HTTP_405_METHOD_NOT_ALLOWED),
                        f'{method.upper()} /{route} returned {response.status_code} without a token',
                    )

    def test_public_routes(self):
        self.assertEqual(self.client.get('/api/health/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post('/api/health/').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class TokenValidationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email='asha@example.com', password=PASSWORD)

    def get_me(self, header):
        return self.client.get(reverse('auth:me'), HTTP_AUTHORIZATION=header)

    def test_valid_access_token(self):
        self.assertEqual(self.get_me(f'Bearer {AccessToken.for_user(self.user)}').status_code, 200)

    def test_expired_access_token_rejected(self):
        token = AccessToken.for_user(self.user)
        token.set_exp(lifetime=-timedelta(seconds=1))
        self.assertEqual(self.get_me(f'Bearer {token}').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_tampered_or_malformed_tokens_rejected(self):
        good = str(AccessToken.for_user(self.user))
        for header in (f'Bearer {good[:-2]}xx', f'Token {good}', 'Bearer', good, 'Bearer a.b.c'):
            with self.subTest(header=header[:20]):
                self.assertEqual(self.get_me(header).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_cannot_be_used_as_access_token(self):
        refresh = self.client.post(reverse('auth:login'), {'email': 'asha@example.com', 'password': PASSWORD}).data['refresh']
        self.assertEqual(self.get_me(f'Bearer {refresh}').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_deactivated_user_token_rejected(self):
        token = AccessToken.for_user(self.user)
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.get_me(f'Bearer {token}').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_deleted_user_token_rejected(self):
        token = AccessToken.for_user(self.user)
        self.user.delete()
        self.assertEqual(self.get_me(f'Bearer {token}').status_code, status.HTTP_401_UNAUTHORIZED)


class CrossUserIsolationTests(APITestCase):
    """Two real users signed in with real JWTs, as the frontend will do it."""

    def setUp(self):
        cache.clear()
        self.tokens = {}
        for email in ('asha@example.com', 'ravi@example.com'):
            response = self.client.post(reverse('auth:register'), {'email': email, 'password': PASSWORD}, format='json')
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.tokens[email] = response.data['access']
        self.food = Category.objects.get(user=None, name='Food & Dining')

    def as_user(self, email):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.tokens[email]}')

    def create_expense(self, email, amount):
        self.as_user(email)
        response = self.client.post(
            reverse('expense-list'),
            {'amount': amount, 'spent_on': '2026-12-10', 'description': f'{email} spend', 'category': self.food.pk},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response.data['id']

    def test_each_user_sees_only_their_own_data(self):
        asha_expense = self.create_expense('asha@example.com', '100.00')
        ravi_expense = self.create_expense('ravi@example.com', '999.00')
        self.as_user('ravi@example.com')
        ravi_cat = self.client.post(reverse('category-list'), {'name': 'Ravi private'}, format='json').data['id']

        self.as_user('asha@example.com')
        listed = self.client.get(reverse('expense-list')).data
        self.assertEqual([row['id'] for row in listed['results']], [asha_expense])
        self.assertNotIn('Ravi private', [c['name'] for c in self.client.get(reverse('category-list')).data])
        self.assertEqual(self.client.get(reverse('auth:me')).data['email'], 'asha@example.com')

        # Ravi's records behave as if they don't exist for Asha, for every method.
        for url in (reverse('expense-detail', args=[ravi_expense]), reverse('category-detail', args=[ravi_cat])):
            for method, body in (('get', None), ('put', {}), ('patch', {'amount': '1.00'}), ('delete', None)):
                with self.subTest(url=url, method=method):
                    response = getattr(self.client, method)(url, body, format='json')
                    self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # Filtering by Ravi's category reveals nothing.
        filtered = self.client.get(reverse('expense-list'), {'category': ravi_cat}).data
        self.assertEqual(filtered['count'], 0)

        # Asha cannot move her expense into Ravi's category.
        response = self.client.patch(
            reverse('expense-detail', args=[asha_expense]), {'category': ravi_cat}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Nothing of Ravi's changed.
        ravi_row = Expense.objects.get(pk=ravi_expense)
        self.assertEqual(ravi_row.amount, Decimal('999.00'))
        self.assertEqual(ravi_row.user.email, 'ravi@example.com')
        self.assertTrue(Category.objects.filter(pk=ravi_cat).exists())

    def test_cannot_reassign_expense_to_another_user(self):
        asha_expense = self.create_expense('asha@example.com', '100.00')
        ravi = User.objects.get(email='ravi@example.com')
        self.client.patch(reverse('expense-detail', args=[asha_expense]), {'user': ravi.pk}, format='json')
        self.assertEqual(Expense.objects.get(pk=asha_expense).user.email, 'asha@example.com')


class IsOwnerPermissionTests(APITestCase):
    """The second line of defence works even if a view's queryset forgot to filter."""

    def setUp(self):
        self.asha = User.objects.create_user(email='asha@example.com', password='x')
        self.ravi = User.objects.create_user(email='ravi@example.com', password='x')
        self.expense = Expense.objects.create(
            user=self.asha,
            category=Category.objects.get(user=None, name='Travel'),
            amount=Decimal('10.00'),
            spent_on=date(2026, 12, 1),
            description='Bus',
        )
        self.factory = APIRequestFactory()

    def check(self, user, owner_field='user', obj=None):
        request = self.factory.get('/')
        request.user = user
        view = SimpleNamespace(owner_field=owner_field)
        return IsOwner().has_object_permission(request, view, obj or self.expense)

    def test_owner_allowed_other_user_denied(self):
        self.assertTrue(self.check(self.asha))
        self.assertFalse(self.check(self.ravi))

    def test_nested_owner_field(self):
        holder = SimpleNamespace(expense=self.expense)
        self.assertTrue(self.check(self.asha, owner_field='expense__user', obj=holder))
        self.assertFalse(self.check(self.ravi, owner_field='expense__user', obj=holder))
