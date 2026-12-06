import csv
import io
from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import BankAccount, Transaction


def _validate_positive_amount(amount: Decimal) -> None:
    if amount is None or amount <= Decimal('0.00'):
        raise ValidationError({'amount': 'Amount must be greater than zero.'})


def _validate_account_active(account: BankAccount, label: str = 'Account') -> None:
    if account.status != BankAccount.AccountStatus.ACTIVE:
        raise ValidationError(
            {'detail': f'{label} ({account.account_number}) is {account.status.lower()} and cannot process transactions.'}
        )


@db_transaction.atomic
def deposit_funds(*, user, account_id: int, amount: Decimal, description: str = ''):
    """Atomically deposit funds into a customer's own active bank account."""
    _validate_positive_amount(amount)

    try:
        account = BankAccount.objects.select_for_update().get(id=account_id)
    except BankAccount.DoesNotExist:
        raise NotFound({'detail': 'Bank account not found.'})

    if account.owner != user:
        raise PermissionDenied('Only the account owner can deposit into this account.')

    _validate_account_active(account)

    account.balance += amount
    account.save(update_fields=['balance', 'updated_at'])

    txn = Transaction.objects.create(
        transaction_type=Transaction.TransactionType.DEPOSIT,
        amount=amount,
        destination_account=account,
        description=description or 'Cash deposit',
    )
    return txn, account


@db_transaction.atomic
def withdraw_funds(*, user, account_id: int, amount: Decimal, description: str = ''):
    """Atomically withdraw funds from a customer's own active bank account."""
    _validate_positive_amount(amount)

    try:
        account = BankAccount.objects.select_for_update().get(id=account_id)
    except BankAccount.DoesNotExist:
        raise NotFound({'detail': 'Bank account not found.'})

    if account.owner != user:
        raise PermissionDenied('Only the account owner can withdraw from this account.')

    _validate_account_active(account)

    today = timezone.localdate()
    today_withdrawn = (
        Transaction.objects.filter(
            source_account=account,
            transaction_type=Transaction.TransactionType.WITHDRAWAL,
            timestamp__date=today,
        ).aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    if today_withdrawn + amount > account.daily_withdrawal_limit:
        remaining = max(Decimal('0.00'), account.daily_withdrawal_limit - today_withdrawn)
        raise ValidationError(
            {
                'amount': (
                    f'Daily withdrawal limit of {account.daily_withdrawal_limit} exceeded. '
                    f'Remaining daily limit: {remaining:.2f}.'
                )
            }
        )

    if account.balance < amount:
        raise ValidationError({'amount': 'Insufficient balance for this withdrawal.'})

    account.balance -= amount
    account.save(update_fields=['balance', 'updated_at'])

    txn = Transaction.objects.create(
        transaction_type=Transaction.TransactionType.WITHDRAWAL,
        amount=amount,
        source_account=account,
        description=description or 'Cash withdrawal',
    )
    return txn, account


@db_transaction.atomic
def transfer_funds(
    *,
    user,
    from_account_id: int,
    to_account_id: int,
    amount: Decimal,
    description: str = '',
):
    """Atomically transfer funds from the owner's account to another active account."""
    _validate_positive_amount(amount)

    if from_account_id == to_account_id:
        raise ValidationError({'to_account': 'Cannot transfer money to the same account.'})

    # Lock accounts in deterministic ID order to prevent deadlocks.
    locked_accounts = {
        acc.id: acc
        for acc in BankAccount.objects.select_for_update()
        .filter(id__in=[from_account_id, to_account_id])
        .order_by('id')
    }

    from_account = locked_accounts.get(from_account_id)
    if from_account is None:
        raise NotFound({'from_account': 'Source bank account not found.'})

    to_account = locked_accounts.get(to_account_id)
    if to_account is None:
        raise NotFound({'to_account': 'Destination bank account not found.'})

    if from_account.owner != user:
        raise PermissionDenied('Only the account owner can transfer funds from this account.')

    _validate_account_active(from_account, label='Source account')
    _validate_account_active(to_account, label='Destination account')

    if from_account.balance < amount:
        raise ValidationError({'amount': 'Insufficient balance for this transfer.'})

    from_account.balance -= amount
    to_account.balance += amount
    from_account.save(update_fields=['balance', 'updated_at'])
    to_account.save(update_fields=['balance', 'updated_at'])

    txn = Transaction.objects.create(
        transaction_type=Transaction.TransactionType.TRANSFER,
        amount=amount,
        source_account=from_account,
        destination_account=to_account,
        description=description or f'Transfer to {to_account.account_number}',
    )
    return txn, from_account, to_account


def generate_account_statement_csv(account: BankAccount, start_date=None, end_date=None) -> str:
    """Build a CSV string containing the account summary and filtered transactions."""
    queryset = Transaction.objects.filter(
        Q(source_account=account) | Q(destination_account=account)
    ).select_related('source_account', 'destination_account')

    if start_date:
        queryset = queryset.filter(timestamp__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(timestamp__date__lte=end_date)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(['Account Statement'])
    writer.writerow(['Account Number', account.account_number])
    writer.writerow(['Account Type', account.account_type])
    writer.writerow(['Account Holder', account.owner.get_full_name() or account.owner.username])
    writer.writerow(['Current Balance', f'{account.balance:.2f}'])
    writer.writerow(['Status', account.status])
    writer.writerow([])
    writer.writerow([
        'Transaction Reference',
        'Date/Time (UTC)',
        'Type',
        'Direction',
        'Amount',
        'Source Account',
        'Destination Account',
        'Description',
    ])

    for txn in queryset:
        if txn.transaction_type == Transaction.TransactionType.DEPOSIT:
            direction = 'CREDIT'
        elif txn.transaction_type == Transaction.TransactionType.WITHDRAWAL:
            direction = 'DEBIT'
        elif txn.source_account_id == account.id:
            direction = 'DEBIT'
        else:
            direction = 'CREDIT'

        writer.writerow([
            txn.transaction_reference,
            txn.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            txn.transaction_type,
            direction,
            f'{txn.amount:.2f}',
            txn.source_account.account_number if txn.source_account else '-',
            txn.destination_account.account_number if txn.destination_account else '-',
            txn.description,
        ])

    return buffer.getvalue()
