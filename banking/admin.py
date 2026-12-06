from django.contrib import admin

from .models import BankAccount, Transaction


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    """Admin configuration for BankAccount."""

    list_display = (
        'id',
        'account_number',
        'owner',
        'account_type',
        'balance',
        'daily_withdrawal_limit',
        'status',
        'created_at',
    )
    list_filter = ('account_type', 'status')
    search_fields = ('account_number', 'owner__username', 'owner__email')
    readonly_fields = ('account_number', 'created_at', 'updated_at')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Admin configuration for Transaction."""

    list_display = (
        'id',
        'transaction_reference',
        'transaction_type',
        'amount',
        'source_account',
        'destination_account',
        'timestamp',
    )
    list_filter = ('transaction_type', 'timestamp')
    search_fields = (
        'transaction_reference',
        'source_account__account_number',
        'destination_account__account_number',
    )
    readonly_fields = ('transaction_reference', 'timestamp')
