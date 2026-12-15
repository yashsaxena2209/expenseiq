from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import BudgetViewSet, category_breakdown, monthly_summary

router = SimpleRouter()
router.register('budgets', BudgetViewSet, basename='budget')

urlpatterns = [
    path('analytics/summary/', monthly_summary, name='analytics-summary'),
    path('analytics/categories/', category_breakdown, name='analytics-categories'),
    *router.urls,
]
