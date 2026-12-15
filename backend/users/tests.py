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
