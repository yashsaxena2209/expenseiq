from django.db import migrations

DEFAULT_CATEGORIES = [
    'Food & Dining',
    'Groceries',
    'Transport',
    'Housing & Rent',
    'Utilities',
    'Health',
    'Shopping',
    'Entertainment',
    'Education',
    'Travel',
    'Other',
]


def create_default_categories(apps, schema_editor):
    Category = apps.get_model('expenses', 'Category')
    for name in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(user=None, name=name)


def remove_default_categories(apps, schema_editor):
    Category = apps.get_model('expenses', 'Category')
    Category.objects.filter(user=None, name__in=DEFAULT_CATEGORIES, expenses__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('expenses', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_default_categories, remove_default_categories),
    ]
