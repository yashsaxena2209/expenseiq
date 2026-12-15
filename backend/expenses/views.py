from datetime import date

from django.db.models import F, ProtectedError
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from config.permissions import OwnerScopedMixin

from .models import Expense
from .serializers import CategorySerializer, ExpenseSerializer, categories_visible_to


class CategoryViewSet(viewsets.ModelViewSet):
    """Defaults are listed for everyone and are read-only; custom categories belong to their owner."""

    serializer_class = CategorySerializer
    pagination_class = None  # a short list the frontend needs in full for dropdowns

    def get_queryset(self):
        # Defaults first, then the user's own, alphabetically within each group.
        return categories_visible_to(self.request.user).order_by(F('user').asc(nulls_first=True), 'name')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_object(self):
        category = super().get_object()
        if self.request.method not in ('GET', 'HEAD', 'OPTIONS') and category.is_default:
            raise PermissionDenied("Default categories can't be changed or deleted.")
        return category

    def destroy(self, request, *args, **kwargs):
        category = self.get_object()
        try:
            category.delete()
        except ProtectedError:
            in_use = category.expenses.count()
            return Response(
                {
                    'detail': (
                        f'This category is used by {in_use} '
                        f'expense{"s" if in_use != 1 else ""}. '
                        'Move them to another category first.'
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


def _parse_date(params, name):
    raw = params.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError({name: 'Use the format YYYY-MM-DD.'})


def _parse_month(raw):
    try:
        year, month = (int(part) for part in raw.split('-'))
        return date(year, month, 1)
    except ValueError:
        raise ValidationError({'month': 'Use the format YYYY-MM.'})


class ExpenseViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    """CRUD for the signed-in user's expenses.

    List filters (all optional): ``category=<id>``, ``month=YYYY-MM``,
    ``date_from=YYYY-MM-DD``, ``date_to=YYYY-MM-DD``.
    """

    queryset = Expense.objects.select_related('category')
    serializer_class = ExpenseSerializer

    def get_queryset(self):
        queryset = super().get_queryset()  # already limited to the signed-in user
        if self.action != 'list':
            return queryset

        params = self.request.query_params
        category = params.get('category')
        if category:
            if not category.isdigit():
                raise ValidationError({'category': 'Category must be a category id.'})
            queryset = queryset.filter(category_id=int(category))

        month = params.get('month')
        if month:
            start = _parse_month(month)
            queryset = queryset.filter(spent_on__year=start.year, spent_on__month=start.month)

        date_from = _parse_date(params, 'date_from')
        date_to = _parse_date(params, 'date_to')
        if date_from and date_to and date_from > date_to:
            raise ValidationError({'date_to': 'date_to must be on or after date_from.'})
        if date_from:
            queryset = queryset.filter(spent_on__gte=date_from)
        if date_to:
            queryset = queryset.filter(spent_on__lte=date_to)
        return queryset
