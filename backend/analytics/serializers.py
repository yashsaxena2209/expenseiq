from decimal import Decimal

from rest_framework import serializers

from config.months import format_month, parse_month
from expenses.serializers import VisibleCategoryField

from .models import Budget
from .queries import ZERO, budget_spent_subquery


class MonthField(serializers.Field):
    """'YYYY-MM' in the API, stored as the first day of the month."""

    def to_representation(self, value):
        return format_month(value)

    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError('Use the format YYYY-MM.')
        try:
            return parse_month(data.strip())
        except Exception:
            raise serializers.ValidationError('Use the format YYYY-MM.')


class BudgetSerializer(serializers.ModelSerializer):
    category = VisibleCategoryField()
    category_name = serializers.CharField(source='category.name', read_only=True)
    month = MonthField()
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        error_messages={'min_value': 'Budget must be greater than zero.'},
    )
    spent = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()
    percent_used = serializers.SerializerMethodField()

    class Meta:
        model = Budget
        fields = (
            'id',
            'category',
            'category_name',
            'month',
            'amount',
            'spent',
            'remaining',
            'percent_used',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'category_name', 'created_at', 'updated_at')

    def validate(self, attrs):
        user = self.context['request'].user
        category = attrs.get('category', getattr(self.instance, 'category', None))
        month = attrs.get('month', getattr(self.instance, 'month', None))
        clashes = Budget.objects.filter(user=user, category=category, month=month)
        if self.instance is not None:
            clashes = clashes.exclude(pk=self.instance.pk)
        if clashes.exists():
            raise serializers.ValidationError(
                {'category': 'You already have a budget for this category in this month.'}
            )
        return attrs

    def _spent(self, budget):
        if getattr(budget, 'spent', None) is None:  # created/updated instance without the list annotation
            budget.spent = (
                Budget.objects.filter(pk=budget.pk)
                .annotate(spent=budget_spent_subquery())
                .values_list('spent', flat=True)
                .first()
            ) or ZERO
        return budget.spent

    def get_spent(self, budget):
        return f'{self._spent(budget):.2f}'

    def get_remaining(self, budget):
        return f'{budget.amount - self._spent(budget):.2f}'

    def get_percent_used(self, budget):
        return round(float(self._spent(budget) / budget.amount * 100), 1)
