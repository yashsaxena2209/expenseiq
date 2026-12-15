from django.contrib import admin

from .models import Category, Expense


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    list_filter = (('user', admin.EmptyFieldListFilter),)
    search_fields = ('name', 'user__email')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('spent_on', 'description', 'amount', 'category', 'payment_method', 'user')
    list_filter = ('payment_method', 'category')
    search_fields = ('description', 'user__email')
    date_hierarchy = 'spent_on'
