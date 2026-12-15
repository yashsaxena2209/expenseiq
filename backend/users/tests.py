from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_with_email_and_login(self):
        user = User.objects.create_user(email='Asha@Example.com', password='s3cure-pass!')
        self.assertEqual(user.email, 'asha@example.com')
        self.assertFalse(user.is_staff)
        self.assertEqual(authenticate(email='asha@example.com', password='s3cure-pass!'), user)

    def test_email_is_unique_ignoring_case(self):
        User.objects.create_user(email='asha@example.com', password='x')
        with self.assertRaises(IntegrityError):
            User.objects.create_user(email='ASHA@example.com', password='x')

    def test_email_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email='', password='x')

    def test_username_optional_and_not_unique(self):
        User.objects.create_user(email='a@example.com', password='x')
        User.objects.create_user(email='b@example.com', password='x')
        self.assertEqual(User.objects.filter(username='').count(), 2)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(email='admin@example.com', password='x')
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_password_is_hashed(self):
        user = User.objects.create_user(email='a@example.com', password='plain-text')
        self.assertNotEqual(user.password, 'plain-text')


# --- Authentication API (T9) -------------------------------------------------

from unittest import mock

from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

STRONG_PASSWORD = 'Rupee-Ledger-2026!'


class AuthAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()  # reset rate-limit counters between tests

    def register(self, **overrides):
        data = {'email': 'asha@example.com', 'password': STRONG_PASSWORD, 'first_name': 'Asha'}
        data.update(overrides)
        return self.client.post(reverse('auth:register'), data, format='json')

    def login(self, email='asha@example.com', password=STRONG_PASSWORD):
        return self.client.post(reverse('auth:login'), {'email': email, 'password': password}, format='json')


class RegisterAPITests(AuthAPITestCase):
    def test_register_returns_user_and_tokens(self):
        response = self.register(email='  Asha@Example.COM ')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['email'], 'asha@example.com')
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotIn('password', response.data['user'])
        self.assertTrue(User.objects.get(email='asha@example.com').check_password(STRONG_PASSWORD))

    def test_duplicate_email_rejected_ignoring_case(self):
        self.register()
        response = self.register(email='ASHA@example.com')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_weak_passwords_rejected(self):
        for password in ('short', '12345678901', 'password123', 'asha@example.com'):
            with self.subTest(password=password):
                response = self.register(password=password)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('password', response.data)
        self.assertEqual(User.objects.count(), 0)

    def test_missing_or_invalid_fields_rejected(self):
        for data in ({'email': 'not-an-email'}, {'email': ''}, {'password': ''}):
            with self.subTest(data=data):
                self.assertEqual(self.register(**data).status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_set_staff_flags(self):
        self.register(is_staff=True, is_superuser=True)
        user = User.objects.get(email='asha@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class LoginAPITests(AuthAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(email='asha@example.com', password=STRONG_PASSWORD)

    def test_login_success_ignores_email_case(self):
        response = self.login(email='ASHA@Example.com')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['email'], 'asha@example.com')
        self.assertIn('access', response.data)
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.last_login)

    def test_wrong_password_and_unknown_email_get_same_error(self):
        wrong = self.login(password='wrong-password')
        unknown = self.login(email='nobody@example.com')
        self.assertEqual(wrong.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(unknown.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(wrong.data, unknown.data)

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.login().status_code, status.HTTP_401_UNAUTHORIZED)

    @mock.patch.dict(ScopedRateThrottle.THROTTLE_RATES, {'auth': '3/minute'})
    def test_login_is_rate_limited(self):
        codes = [self.login(password='guess').status_code for _ in range(4)]
        self.assertEqual(codes[:3], [status.HTTP_401_UNAUTHORIZED] * 3)
        self.assertEqual(codes[3], status.HTTP_429_TOO_MANY_REQUESTS)


class TokenLifecycleAPITests(AuthAPITestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user(email='asha@example.com', password=STRONG_PASSWORD, first_name='Asha')
        tokens = self.login().data
        self.access, self.refresh = tokens['access'], tokens['refresh']

    def auth(self, token=None):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token or self.access}')

    def test_me_requires_authentication(self):
        self.assertEqual(self.client.get(reverse('auth:me')).status_code, status.HTTP_401_UNAUTHORIZED)
        self.auth('not-a-real-token')
        self.assertEqual(self.client.get(reverse('auth:me')).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user(self):
        self.auth()
        response = self.client.get(reverse('auth:me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'asha@example.com')
        self.assertEqual(response.data['first_name'], 'Asha')

    def test_refresh_rotates_and_old_refresh_is_revoked(self):
        response = self.client.post(reverse('auth:refresh'), {'refresh': self.refresh}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertNotEqual(response.data['refresh'], self.refresh)
        reused = self.client.post(reverse('auth:refresh'), {'refresh': self.refresh}, format='json')
        self.assertEqual(reused.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_revokes_refresh_token(self):
        self.auth()
        response = self.client.post(reverse('auth:logout'), {'refresh': self.refresh}, format='json')
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)
        reused = self.client.post(reverse('auth:refresh'), {'refresh': self.refresh}, format='json')
        self.assertEqual(reused.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_authentication_and_valid_token(self):
        self.assertEqual(
            self.client.post(reverse('auth:logout'), {'refresh': self.refresh}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.auth()
        bad = self.client.post(reverse('auth:logout'), {'refresh': 'garbage'}, format='json')
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_revoke_another_users_refresh_token(self):
        User.objects.create_user(email='ravi@example.com', password=STRONG_PASSWORD)
        ravi_refresh = self.login(email='ravi@example.com').data['refresh']
        self.auth()
        response = self.client.post(reverse('auth:logout'), {'refresh': ravi_refresh}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        still_valid = self.client.post(reverse('auth:refresh'), {'refresh': ravi_refresh}, format='json')
        self.assertEqual(still_valid.status_code, status.HTTP_200_OK)
