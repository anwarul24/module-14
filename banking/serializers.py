from decimal import Decimal

from rest_framework import serializers

from .models import BankAccount, Transaction


def _resolve_account_id(account_id, account_number, field_label='account'):
    """Resolve an account ID from either an ID or an account number."""
    if account_id is not None:
        return account_id
    if account_number:
        try:
            return BankAccount.objects.values_list('id', flat=True).get(
                account_number=account_number
            )
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError(
                {field_label: f'Bank account with number {account_number} was not found.'}
            )
    raise serializers.ValidationError(
        {field_label: f'Provide either {field_label}_id or {field_label}_number.'}
    )


class BankAccountSerializer(serializers.ModelSerializer):
    """Serializer for creating and viewing customer bank accounts."""

    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = BankAccount
        fields = (
            'id',
            'account_number',
            'account_type',
            'balance',
            'daily_withdrawal_limit',
            'status',
            'owner',
            'owner_username',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'account_number',
            'balance',
            'status',
            'owner',
            'owner_username',
            'created_at',
            'updated_at',
        )

    def validate_daily_withdrawal_limit(self, value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError('Daily withdrawal limit must be greater than zero.')
        return value


class BankAccountBalanceSerializer(serializers.ModelSerializer):
    """Lightweight serializer for checking an account's current balance."""

    class Meta:
        model = BankAccount
        fields = (
            'id',
            'account_number',
            'account_type',
            'balance',
            'daily_withdrawal_limit',
            'status',
            'updated_at',
        )


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for displaying transaction history records."""

    source_account_number = serializers.CharField(
        source='source_account.account_number',
        read_only=True,
        default=None,
    )
    destination_account_number = serializers.CharField(
        source='destination_account.account_number',
        read_only=True,
        default=None,
    )

    class Meta:
        model = Transaction
        fields = (
            'id',
            'transaction_reference',
            'transaction_type',
            'amount',
            'source_account',
            'source_account_number',
            'destination_account',
            'destination_account_number',
            'description',
            'timestamp',
        )


class DepositWithdrawSerializer(serializers.Serializer):
    """Input serializer for deposit and withdrawal requests."""

    account_id = serializers.IntegerField(required=False)
    account_number = serializers.CharField(required=False, max_length=20)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    description = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate_amount(self, value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value

    def validate(self, attrs):
        attrs['resolved_account_id'] = _resolve_account_id(
            attrs.get('account_id'),
            attrs.get('account_number'),
            field_label='account',
        )
        return attrs


class TransferSerializer(serializers.Serializer):
    """Input serializer for money transfer requests."""

    from_account_id = serializers.IntegerField(required=False)
    from_account_number = serializers.CharField(required=False, max_length=20)
    to_account_id = serializers.IntegerField(required=False)
    to_account_number = serializers.CharField(required=False, max_length=20)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    description = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate_amount(self, value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value

    def validate(self, attrs):
        from_id = _resolve_account_id(
            attrs.get('from_account_id'),
            attrs.get('from_account_number'),
            field_label='from_account',
        )
        to_id = _resolve_account_id(
            attrs.get('to_account_id'),
            attrs.get('to_account_number'),
            field_label='to_account',
        )
        if from_id == to_id:
            raise serializers.ValidationError(
                {'to_account': 'Cannot transfer money to the same account.'}
            )
        attrs['resolved_from_account_id'] = from_id
        attrs['resolved_to_account_id'] = to_id
        return attrs


class AdminBankAccountSerializer(serializers.ModelSerializer):
    """Admin serializer allowing inspection and status/limit updates for any bank account."""

    owner_username = serializers.CharField(source='owner.username', read_only=True)
    owner_email = serializers.EmailField(source='owner.email', read_only=True)

    class Meta:
        model = BankAccount
        fields = (
            'id',
            'account_number',
            'account_type',
            'balance',
            'daily_withdrawal_limit',
            'status',
            'owner',
            'owner_username',
            'owner_email',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'account_number',
            'account_type',
            'balance',
            'owner',
            'owner_username',
            'owner_email',
            'created_at',
            'updated_at',
        )

    def validate_daily_withdrawal_limit(self, value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError('Daily withdrawal limit must be greater than zero.')
        return value
