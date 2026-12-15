from django.conf import settings
from django.db import models
from django.db.models import Q


class Budget(models.Model):
    """Monthly spending limit (INR) for one category.

    Amount spent is calculated from expenses on request and is never stored.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='budgets',
    )
    category = models.ForeignKey(
        'expenses.Category',
        on_delete=models.CASCADE,
        related_name='budgets',
    )
    month = models.DateField(help_text='Always the 1st day of the month.')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-month', 'category__name']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'category', 'month'],
                name='unique_budget_per_category_month',
            ),
            models.CheckConstraint(
                condition=Q(month__day=1),
                name='budget_month_is_first_day',
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='budget_amount_positive',
            ),
        ]

    def __str__(self):
        return f'{self.month:%Y-%m} {self.category} (₹{self.amount})'


class AnomalyAssessment(models.Model):
    """Isolation Forest result for one expense. A review signal, not a fraud verdict."""

    expense = models.OneToOneField(
        'expenses.Expense',
        on_delete=models.CASCADE,
        related_name='anomaly_assessment',
    )
    score = models.FloatField(help_text='Raw Isolation Forest score; lower is more unusual.')
    is_flagged = models.BooleanField(default=False)
    model_version = models.CharField(max_length=50)
    assessed_at = models.DateTimeField()
    dismissed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Set when the user reviews a flag and marks it as expected.',
    )

    class Meta:
        ordering = ['-assessed_at']
        indexes = [
            models.Index(fields=['is_flagged', '-assessed_at'], name='assessment_flagged_idx'),
        ]

    def __str__(self):
        state = 'flagged' if self.is_flagged else 'normal'
        return f'Assessment of expense {self.expense_id}: {state} ({self.score:.4f})'
