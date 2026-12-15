from django.contrib import admin

from .models import AnomalyAssessment, Budget


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ('month', 'category', 'amount', 'user')
    list_filter = ('month',)
    search_fields = ('user__email', 'category__name')


@admin.register(AnomalyAssessment)
class AnomalyAssessmentAdmin(admin.ModelAdmin):
    list_display = ('expense', 'score', 'is_flagged', 'model_version', 'assessed_at', 'dismissed_at')
    list_filter = ('is_flagged', 'model_version')
