import django_filters
from django.db.models import Q

from .models import Transaction


class TransactionFilter(django_filters.FilterSet):
    """Filter transactions by type, account, and date range."""

    transaction_type = django_filters.CharFilter(
        field_name='transaction_type',
        lookup_expr='iexact',
    )
    start_date = django_filters.DateFilter(
        field_name='timestamp__date',
        lookup_expr='gte',
    )
    end_date = django_filters.DateFilter(
        field_name='timestamp__date',
        lookup_expr='lte',
    )
    account_id = django_filters.NumberFilter(method='filter_by_account_id')
    account_number = django_filters.CharFilter(method='filter_by_account_number')

    class Meta:
        model = Transaction
        fields = [
            'transaction_type',
            'start_date',
            'end_date',
            'account_id',
            'account_number',
        ]

    def filter_by_account_id(self, queryset, name, value):
        return queryset.filter(
            Q(source_account_id=value) | Q(destination_account_id=value)
        )

    def filter_by_account_number(self, queryset, name, value):
        return queryset.filter(
            Q(source_account__account_number=value)
            | Q(destination_account__account_number=value)
        )
