import secrets
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models


def generate_account_number() -> str:
    """Generate a unique 12-digit bank account number."""
    return '10' + ''.join(str(secrets.randbelow(10)) for _ in range(10))


def generate_transaction_reference() -> str:
    """Generate a unique transaction reference code."""
    return f"TXN-{uuid.uuid4().hex[:12].upper()}"


class BankAccount(models.Model):
    """Represents a customer's bank account (Savings or Current)."""

    class AccountType(models.TextChoices):
        SAVINGS = 'SAVINGS', 'Savings'
        CURRENT = 'CURRENT', 'Current'

    class AccountStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        FROZEN = 'FROZEN', 'Frozen'
        CLOSED = 'CLOSED', 'Closed'

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='accounts',
    )
    account_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
    )
    account_type = models.CharField(
        max_length=10,
        choices=AccountType.choices,
    )
    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    daily_withdrawal_limit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=settings.DEFAULT_DAILY_WITHDRAWAL_LIMIT,
    )
    status = models.CharField(
        max_length=10,
        choices=AccountStatus.choices,
        default=AccountStatus.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(balance__gte=Decimal('0.00')),
                name='bank_account_balance_non_negative',
            ),
            models.CheckConstraint(
                condition=models.Q(daily_withdrawal_limit__gt=Decimal('0.00')),
                name='bank_account_daily_limit_positive',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.account_number:
            candidate = generate_account_number()
            while BankAccount.objects.filter(account_number=candidate).exists():
                candidate = generate_account_number()
            self.account_number = candidate
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.account_number} ({self.account_type}) - {self.owner.username}"


class Transaction(models.Model):
    """Records deposits, withdrawals, and transfers across bank accounts."""

    class TransactionType(models.TextChoices):
        DEPOSIT = 'DEPOSIT', 'Deposit'
        WITHDRAWAL = 'WITHDRAWAL', 'Withdrawal'
        TRANSFER = 'TRANSFER', 'Transfer'

    transaction_reference = models.CharField(
        max_length=36,
        unique=True,
        default=generate_transaction_reference,
        editable=False,
    )
    transaction_type = models.CharField(
        max_length=12,
        choices=TransactionType.choices,
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
    )
    source_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='outgoing_transactions',
        null=True,
        blank=True,
    )
    destination_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='incoming_transactions',
        null=True,
        blank=True,
    )
    description = models.CharField(max_length=255, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp', '-id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=Decimal('0.00')),
                name='transaction_amount_positive',
            ),
        ]

    def __str__(self) -> str:
        return f"{self.transaction_reference} | {self.transaction_type} | {self.amount}"
