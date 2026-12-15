from django.conf import settings
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from config.months import current_month, days_in_month, format_month, parse_month
from config.permissions import OwnerScopedMixin
from expenses.serializers import categories_visible_to

from .models import Budget

from .queries import (
    ZERO,
    budget_spent_subquery,
    budgets_with_spent,
    expenses_in_month,
    money,
    month_totals,
    monthly_trend,
    spent_by_category,
)
from .serializers import BudgetSerializer

MAX_TREND_MONTHS = 24


def _month_param(request):
    raw = request.query_params.get('month')
    return parse_month(raw) if raw else current_month()


def _percent(part, whole):
    return round(float(part / whole * 100), 1) if whole else None


@api_view(['GET'])
def monthly_summary(request):
    """Totals for one month (default: this month), compared with the month before, plus a trend.

    Query params: ``month=YYYY-MM``, ``months=1..24`` (trend length, default 6).
    """
    user = request.user
    month = _month_param(request)
    raw_months = request.query_params.get('months', '6')
    if not raw_months.isdigit() or not 1 <= int(raw_months) <= MAX_TREND_MONTHS:
        raise ValidationError({'months': f'Use a whole number from 1 to {MAX_TREND_MONTHS}.'})

    trend = monthly_trend(user, month, max(int(raw_months), 2))
    this, previous = trend[-1], trend[-2]
    trend = trend[-int(raw_months):]

    # Average per day so far: the current month counts days up to today; future months have none.
    today = timezone.localdate()
    if month > today:
        days = 0
    elif (month.year, month.month) == (today.year, today.month):
        days = today.day
    else:
        days = days_in_month(month)

    largest = expenses_in_month(user, month).select_related('category').order_by('-amount', '-spent_on', '-id').first()

    budgets = budgets_with_spent(user).filter(month=month)
    budget = None
    if budgets:
        budget_total = sum((b.amount for b in budgets), ZERO)
        budget_spent = sum((b.spent for b in budgets), ZERO)
        budget = {
            'total': money(budget_total),
            'spent': money(budget_spent),
            'remaining': money(budget_total - budget_spent),
            'percent_used': _percent(budget_spent, budget_total),
            'categories_over': sum(1 for b in budgets if b.spent > b.amount),
        }

    return Response(
        {
            'currency': settings.CURRENCY_CODE,
            'month': format_month(month),
            'total': money(this['total']),
            'expense_count': this['count'],
            'daily_average': money(this['total'] / days) if days else None,
            'largest_expense': largest
            and {
                'id': largest.id,
                'description': largest.description,
                'amount': money(largest.amount),
                'spent_on': largest.spent_on,
                'category_name': largest.category.name,
            },
            'previous_month': {'month': format_month(previous['month']), 'total': money(previous['total'])},
            'change_percent': _percent(this['total'] - previous['total'], previous['total']),
            'budget': budget,
            'trend': [
                {'month': format_month(row['month']), 'total': money(row['total']), 'count': row['count']}
                for row in trend
            ],
        }
    )


@api_view(['GET'])
def category_breakdown(request):
    """Spending per category for one month (default: this month), with any budget for it.

    Lists categories that have spending or a budget, largest spend first.
    """
    user = request.user
    month = _month_param(request)
    spent = spent_by_category(user, month)
    budgets = {b.category_id: b for b in budgets_with_spent(user).filter(month=month)}
    total = month_totals(user, month)['total']

    ids = set(spent) | set(budgets)
    categories = {c.id: c for c in categories_visible_to(user).filter(id__in=ids)}
    rows = []
    for category_id in ids:
        category = categories.get(category_id)
        if category is None:  # defensive: never expose a category the user can't see
            continue
        amount = spent.get(category_id, {}).get('total') or ZERO
        budget = budgets.get(category_id)
        rows.append(
            {
                'category_id': category_id,
                'category_name': category.name,
                'is_default': category.is_default,
                'total': amount,
                'count': spent.get(category_id, {}).get('count', 0),
                'budget': budget,
            }
        )
    rows.sort(key=lambda row: (-row['total'], row['category_name'].lower()))

    return Response(
        {
            'currency': settings.CURRENCY_CODE,
            'month': format_month(month),
            'total': money(total),
            'categories': [
                {
                    'category_id': row['category_id'],
                    'category_name': row['category_name'],
                    'is_default': row['is_default'],
                    'total': money(row['total']),
                    'count': row['count'],
                    'percent': _percent(row['total'], total) or 0.0,
                    'budget': money(row['budget'].amount) if row['budget'] else None,
                    'remaining': money(row['budget'].amount - row['total']) if row['budget'] else None,
                    'over_budget': bool(row['budget'] and row['total'] > row['budget'].amount),
                }
                for row in rows
            ],
        }
    )


class BudgetViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    """Monthly category budgets for the signed-in user. List filter: ``month=YYYY-MM``."""

    queryset = Budget.objects.select_related('category')
    serializer_class = BudgetSerializer
    pagination_class = None  # at most one per category per month

    def get_queryset(self):
        queryset = (
            super()  # already limited to the signed-in user
            .get_queryset()
            .annotate(spent=budget_spent_subquery())
            .order_by('-month', 'category__name')
        )
        month = self.request.query_params.get('month')
        if self.action == 'list' and month:
            queryset = queryset.filter(month=parse_month(month))
        return queryset

    def perform_update(self, serializer):
        budget = serializer.save()
        budget.spent = None  # category or month may have changed; recalculate for the response
