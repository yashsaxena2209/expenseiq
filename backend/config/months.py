"""Month helpers shared by expense filters, analytics and budgets. Months are 'YYYY-MM' strings in the API."""

import re
from calendar import monthrange
from datetime import date

from django.utils import timezone
from rest_framework.exceptions import ValidationError

MONTH_PATTERN = re.compile(r'^(\d{4})-(\d{2})$')


def parse_month(raw, field='month'):
    """'2026-12' -> date(2026, 12, 1); raises a 400 ValidationError on anything else."""
    match = MONTH_PATTERN.match(raw or '')
    if match:
        year, month = int(match[1]), int(match[2])
        if year >= 1 and 1 <= month <= 12:
            return date(year, month, 1)
    raise ValidationError({field: 'Use the format YYYY-MM.'})


def current_month():
    """First day of this month in the project time zone (Asia/Kolkata)."""
    return timezone.localdate().replace(day=1)


def add_months(first_day, count):
    index = first_day.year * 12 + first_day.month - 1 + count
    return date(index // 12, index % 12 + 1, 1)


def days_in_month(first_day):
    return monthrange(first_day.year, first_day.month)[1]


def format_month(first_day):
    return f'{first_day:%Y-%m}'
