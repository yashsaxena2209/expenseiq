from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from expenses.models import Category, Expense

from .models import AnomalyAssessment, Budget

User = get_user_model()


class BudgetModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='asha@example.com', password='x')
        self.food = Category.objects.get(user=None, name='Food & Dining')

    def make_budget(self, **kwargs):
        values = {'user': self.user, 'category': self.food, 'month': date(2026, 12, 1), 'amount': Decimal('5000')}
        values.update(kwargs)
        return Budget.objects.create(**values)

    def test_create_budget(self):
        self.assertEqual(self.make_budget().amount, Decimal('5000'))

    def test_one_budget_per_category_per_month(self):
        self.make_budget()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_budget(amount=Decimal('6000'))
        self.make_budget(month=date(2027, 1, 1))

    def test_month_must_be_first_day(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_budget(month=date(2026, 12, 15))

    def test_amount_must_be_positive(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_budget(amount=Decimal('0'))

    def test_deleting_custom_category_removes_its_budgets(self):
        pets = Category.objects.create(user=self.user, name='Pets')
        self.make_budget(category=pets)
        pets.delete()
        self.assertEqual(Budget.objects.count(), 0)


class AnomalyAssessmentModelTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(email='asha@example.com', password='x')
        self.expense = Expense.objects.create(
            user=user,
            category=Category.objects.get(user=None, name='Travel'),
            amount=Decimal('48000.00'),
            spent_on=date(2026, 12, 14),
            description='Flight',
        )

    def make_assessment(self):
        return AnomalyAssessment.objects.create(
            expense=self.expense,
            score=-0.21,
            is_flagged=True,
            model_version='iforest-v1',
            assessed_at=timezone.now(),
        )

    def test_expense_saves_without_assessment(self):
        self.assertFalse(AnomalyAssessment.objects.filter(expense=self.expense).exists())

    def test_one_assessment_per_expense(self):
        self.make_assessment()
        self.assertTrue(self.expense.anomaly_assessment.is_flagged)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_assessment()

    def test_deleting_expense_removes_assessment(self):
        self.make_assessment()
        self.expense.delete()
        self.assertEqual(AnomalyAssessment.objects.count(), 0)
