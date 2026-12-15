"""Spending aggregates. Every function takes the user explicitly, so results never mix users."""

from decimal import Decimal

from django.db.models import Count, DecimalField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce, ExtractMonth, ExtractYear, TruncMonth

from config.months import add_months
from expenses.models import Expense

from .models import Budget

ZERO = Decimal('0.00')
MONEY = DecimalField(max_digits=14, decimal_places=2)


def money(value):
    """Decimal -> '1234.50' (the API's money format, matching DRF's DecimalField output)."""
    return f'{(value or ZERO).quantize(Decimal("0.01"))}'


def expenses_in_month(user, first_day):
    return Expense.objects.filter(user=user, spent_on__year=first_day.year, spent_on__month=first_day.month)


def month_totals(user, first_day):
    """{'total': Decimal, 'count': int} for one month."""
    return expenses_in_month(user, first_day).aggregate(
        total=Coalesce(Sum('amount'), Value(ZERO), output_field=MONEY),
        count=Count('id'),
    )


def monthly_trend(user, last_month, months):
    """Totals for `months` consecutive months ending at `last_month`, oldest first, zero-filled."""
    first = add_months(last_month, -(months - 1))
    rows = (
        Expense.objects.filter(user=user, spent_on__gte=first, spent_on__lt=add_months(last_month, 1))
        .annotate(bucket=TruncMonth('spent_on'))
        .values('bucket')
        .annotate(total=Sum('amount'), count=Count('id'))
    )
    by_month = {row['bucket']: row for row in rows}
    trend = []
    for offset in range(months):
        bucket = add_months(first, offset)
        row = by_month.get(bucket, {})
        trend.append({'month': bucket, 'total': row.get('total') or ZERO, 'count': row.get('count', 0)})
    return trend


def spent_by_category(user, first_day):
    """{category_id: {'total', 'count'}} for one month."""
    rows = (
        expenses_in_month(user, first_day)
        .values('category_id')
        .annotate(total=Sum('amount'), count=Count('id'))
    )
    return {row['category_id']: row for row in rows}


def budget_spent_subquery():
    """Annotation: amount the budget's owner spent in its category during its month."""
    spent = (
        Expense.objects.filter(
            user=OuterRef('user'),
            category=OuterRef('category'),
            spent_on__year=ExtractYear(OuterRef('month')),
            spent_on__month=ExtractMonth(OuterRef('month')),
        )
        .order_by()
        .values('category')
        .annotate(total=Sum('amount'))
        .values('total')
    )
    return Coalesce(Subquery(spent, output_field=MONEY), Value(ZERO), output_field=MONEY)


def budgets_with_spent(user):
    return Budget.objects.filter(user=user).select_related('category').annotate(spent=budget_spent_subquery())
