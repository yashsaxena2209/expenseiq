from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class Category(models.Model):
    """A spending category.

    ``user`` is NULL for the shared default categories (read-only for everyone)
    and set for a custom category owned by that user.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='categories',
    )
    name = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                'user',
                Lower('name'),
                condition=Q(user__isnull=False),
                name='unique_custom_category_name_per_user',
            ),
            models.UniqueConstraint(
                Lower('name'),
                condition=Q(user__isnull=True),
                name='unique_default_category_name',
            ),
        ]

    @property
    def is_default(self):
        return self.user_id is None

    def save(self, *args, **kwargs):
        self.name = (self.name or '').strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Expense(models.Model):
    """A single spending transaction, in INR."""

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Cash'
        CARD = 'card', 'Card'
        UPI = 'upi', 'UPI'
        BANK_TRANSFER = 'bank_transfer', 'Bank transfer'
        OTHER = 'other', 'Other'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='expenses',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='expenses',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_on = models.DateField(help_text='The day the money was spent.')
    description = models.CharField(max_length=255)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.OTHER,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-spent_on', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='expense_amount_positive',
            ),
        ]
        indexes = [
            models.Index(fields=['user', '-spent_on'], name='expense_user_spent_on_idx'),
            models.Index(fields=['user', 'category', 'spent_on'], name='expense_user_cat_spent_idx'),
        ]

    def __str__(self):
        return f'{self.spent_on} {self.description} (₹{self.amount})'
