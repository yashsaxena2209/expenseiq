from decimal import Decimal

from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone
from rest_framework import serializers

from .models import Category, Expense


def categories_visible_to(user):
    """Shared default categories plus the user's own custom categories."""
    return Category.objects.filter(Q(user__isnull=True) | Q(user=user))


class CategorySerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=50, trim_whitespace=True)
    is_default = serializers.BooleanField(read_only=True)

    class Meta:
        model = Category
        fields = ('id', 'name', 'is_default', 'created_at')
        read_only_fields = ('id', 'is_default', 'created_at')

    def validate_name(self, value):
        user = self.context['request'].user
        clashes = (
            categories_visible_to(user)
            .annotate(lower_name=Lower('name'))
            .filter(lower_name=value.lower())
        )
        if self.instance is not None:
            clashes = clashes.exclude(pk=self.instance.pk)
        clash = clashes.first()
        if clash is not None:
            if clash.is_default:
                raise serializers.ValidationError('A default category with this name already exists.')
            raise serializers.ValidationError('You already have a category with this name.')
        return value


class VisibleCategoryField(serializers.PrimaryKeyRelatedField):
    """Accepts only default categories and the requesting user's own categories."""

    default_error_messages = {
        'does_not_exist': 'Choose a valid category.',
        'incorrect_type': 'Category must be a category id.',
    }

    def get_queryset(self):
        return categories_visible_to(self.context['request'].user)


class ExpenseSerializer(serializers.ModelSerializer):
    category = VisibleCategoryField()
    category_name = serializers.CharField(source='category.name', read_only=True)
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        error_messages={'min_value': 'Amount must be greater than zero.'},
    )
    description = serializers.CharField(max_length=255, trim_whitespace=True)

    class Meta:
        model = Expense
        fields = (
            'id',
            'amount',
            'spent_on',
            'description',
            'category',
            'category_name',
            'payment_method',
            'notes',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'category_name', 'created_at', 'updated_at')

    def validate_spent_on(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError('Expense date cannot be in the future.')
        return value
