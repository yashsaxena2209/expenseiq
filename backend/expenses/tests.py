from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from .models import Category, Expense

User = get_user_model()


class CategoryModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='asha@example.com', password='x')
        self.other = User.objects.create_user(email='ravi@example.com', password='x')

    def test_default_categories_seeded(self):
        defaults = Category.objects.filter(user=None)
        self.assertEqual(defaults.count(), 11)
        self.assertTrue(defaults.filter(name='Food & Dining').exists())
        self.assertTrue(all(c.is_default for c in defaults))

    def test_default_names_unique_ignoring_case(self):
        with self.assertRaises(IntegrityError):
            Category.objects.create(user=None, name='groceries')

    def test_custom_name_unique_per_user_ignoring_case(self):
        Category.objects.create(user=self.user, name='Pets')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Category.objects.create(user=self.user, name='  PETS ')
        # A different user may reuse the name, and so may a user shadowing a default.
        Category.objects.create(user=self.other, name='Pets')
        Category.objects.create(user=self.user, name='Groceries')

    def test_user_deletion_removes_custom_categories(self):
        Category.objects.create(user=self.user, name='Pets')
        self.user.delete()
        self.assertFalse(Category.objects.filter(name='Pets', user__isnull=False).exclude(user=self.other).exists())
        self.assertEqual(Category.objects.filter(user=None).count(), 11)


class ExpenseModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='asha@example.com', password='x')
        self.food = Category.objects.get(user=None, name='Food & Dining')

    def make_expense(self, **kwargs):
        values = {
            'user': self.user,
            'category': self.food,
            'amount': Decimal('249.50'),
            'spent_on': date(2026, 12, 14),
            'description': 'Lunch',
        }
        values.update(kwargs)
        return Expense.objects.create(**values)

    def test_create_expense_defaults(self):
        expense = self.make_expense()
        expense.refresh_from_db()
        self.assertEqual(expense.amount, Decimal('249.50'))
        self.assertEqual(expense.payment_method, Expense.PaymentMethod.OTHER)
        self.assertIsNotNone(expense.created_at)

    def test_amount_must_be_positive(self):
        for amount in (Decimal('0'), Decimal('-1.00')):
            with self.subTest(amount=amount), self.assertRaises(IntegrityError), transaction.atomic():
                self.make_expense(amount=amount)

    def test_category_in_use_cannot_be_deleted(self):
        pets = Category.objects.create(user=self.user, name='Pets')
        self.make_expense(category=pets)
        with self.assertRaises(ProtectedError):
            pets.delete()

    def test_user_deletion_removes_expenses(self):
        self.make_expense()
        self.user.delete()
        self.assertEqual(Expense.objects.count(), 0)

    def test_newest_first_ordering(self):
        older = self.make_expense(spent_on=date(2026, 12, 1))
        newer = self.make_expense(spent_on=date(2026, 12, 10))
        self.assertEqual(list(Expense.objects.all()), [newer, older])
