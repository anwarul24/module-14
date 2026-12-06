from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import BankAccount, Transaction

Customer = get_user_model()


class BankAccountAndTransactionTests(APITestCase):
    """Comprehensive tests for accounts, deposits, withdrawals, transfers, history, statements, and admin."""

    def setUp(self):
        self.alice = Customer.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
        )
        self.bob = Customer.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='StrongPassword123!',
        )
        self.admin = Customer.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='AdminPassword123!',
        )

        self.alice_savings = BankAccount.objects.create(
            owner=self.alice,
            account_type=BankAccount.AccountType.SAVINGS,
            balance=Decimal('1000.00'),
            daily_withdrawal_limit=Decimal('600.00'),
        )
        self.alice_current = BankAccount.objects.create(
            owner=self.alice,
            account_type=BankAccount.AccountType.CURRENT,
            balance=Decimal('500.00'),
        )
        self.bob_savings = BankAccount.objects.create(
            owner=self.bob,
            account_type=BankAccount.AccountType.SAVINGS,
            balance=Decimal('250.00'),
        )

        self.accounts_url = reverse('account-list-create')
        self.deposit_url = reverse('transaction-deposit')
        self.withdraw_url = reverse('transaction-withdraw')
        self.transfer_url = reverse('transaction-transfer')
        self.history_url = reverse('transaction-history')

    def test_create_and_list_own_accounts(self):
        self.client.force_authenticate(user=self.alice)
        create_resp = self.client.post(
            self.accounts_url,
            {'account_type': 'SAVINGS'},
            format='json',
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(create_resp.data['balance']), Decimal('0.00'))
        self.assertTrue(create_resp.data['account_number'].startswith('10'))

        list_resp = self.client.get(self.accounts_url)
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data['count'], 3)
        returned_ids = {item['id'] for item in list_resp.data['results']}
        self.assertNotIn(self.bob_savings.id, returned_ids)

    def test_cannot_access_other_customers_account_or_balance(self):
        self.client.force_authenticate(user=self.alice)
        detail_url = reverse('account-detail', kwargs={'pk': self.bob_savings.id})
        balance_url = reverse('account-balance', kwargs={'pk': self.bob_savings.id})

        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(balance_url).status_code, status.HTTP_403_FORBIDDEN)

        own_balance_url = reverse('account-balance', kwargs={'pk': self.alice_savings.id})
        resp = self.client.get(own_balance_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(resp.data['balance']), Decimal('1000.00'))

    def test_deposit_success_and_validation(self):
        self.client.force_authenticate(user=self.alice)
        resp = self.client.post(
            self.deposit_url,
            {'account_id': self.alice_savings.id, 'amount': '250.50'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.alice_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('1250.50'))
        self.assertEqual(Transaction.objects.filter(transaction_type='DEPOSIT').count(), 1)

        # Reject zero or negative deposit
        for bad_amount in ('0.00', '-100.00'):
            bad_resp = self.client.post(
                self.deposit_url,
                {'account_id': self.alice_savings.id, 'amount': bad_amount},
                format='json',
            )
            self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.alice_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('1250.50'))

        # Cannot deposit into another customer's account
        forbidden_resp = self.client.post(
            self.deposit_url,
            {'account_id': self.bob_savings.id, 'amount': '50.00'},
            format='json',
        )
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_withdraw_success_insufficient_funds_and_daily_limit(self):
        self.client.force_authenticate(user=self.alice)

        # Successful withdrawal within daily limit (600.00)
        resp = self.client.post(
            self.withdraw_url,
            {'account_id': self.alice_savings.id, 'amount': '400.00'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.alice_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('600.00'))

        # Exceeds daily withdrawal limit (400 + 250 > 600)
        limit_resp = self.client.post(
            self.withdraw_url,
            {'account_id': self.alice_savings.id, 'amount': '250.00'},
            format='json',
        )
        self.assertEqual(limit_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.alice_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('600.00'))

        # Insufficient balance on current account (balance is 500.00)
        insuff_resp = self.client.post(
            self.withdraw_url,
            {'account_id': self.alice_current.id, 'amount': '700.00'},
            format='json',
        )
        self.assertEqual(insuff_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.alice_current.refresh_from_db()
        self.assertEqual(self.alice_current.balance, Decimal('500.00'))

    def test_transfer_success_and_business_rules(self):
        self.client.force_authenticate(user=self.alice)

        # Successful transfer by destination account_number
        resp = self.client.post(
            self.transfer_url,
            {
                'from_account_id': self.alice_savings.id,
                'to_account_number': self.bob_savings.account_number,
                'amount': '300.00',
                'description': 'Rent payment',
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.alice_savings.refresh_from_db()
        self.bob_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('700.00'))
        self.assertEqual(self.bob_savings.balance, Decimal('550.00'))
        self.assertEqual(Transaction.objects.filter(transaction_type='TRANSFER').count(), 1)

        # Same account transfer rejected
        same_resp = self.client.post(
            self.transfer_url,
            {
                'from_account_id': self.alice_savings.id,
                'to_account_id': self.alice_savings.id,
                'amount': '50.00',
            },
            format='json',
        )
        self.assertEqual(same_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Insufficient funds transfer leaves balances unchanged
        insuff_resp = self.client.post(
            self.transfer_url,
            {
                'from_account_id': self.alice_savings.id,
                'to_account_id': self.bob_savings.id,
                'amount': '5000.00',
            },
            format='json',
        )
        self.assertEqual(insuff_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.alice_savings.refresh_from_db()
        self.bob_savings.refresh_from_db()
        self.assertEqual(self.alice_savings.balance, Decimal('700.00'))
        self.assertEqual(self.bob_savings.balance, Decimal('550.00'))

        # Transferring from another customer's account rejected
        forbidden_resp = self.client.post(
            self.transfer_url,
            {
                'from_account_id': self.bob_savings.id,
                'to_account_id': self.alice_savings.id,
                'amount': '50.00',
            },
            format='json',
        )
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_transaction_history_filtering_pagination_and_isolation(self):
        self.client.force_authenticate(user=self.alice)
        self.client.post(
            self.deposit_url,
            {'account_id': self.alice_savings.id, 'amount': '100.00'},
            format='json',
        )
        self.client.post(
            self.withdraw_url,
            {'account_id': self.alice_savings.id, 'amount': '50.00'},
            format='json',
        )
        self.client.post(
            self.transfer_url,
            {
                'from_account_id': self.alice_savings.id,
                'to_account_id': self.bob_savings.id,
                'amount': '25.00',
            },
            format='json',
        )
        # Bob-only transaction that Alice must NOT see
        Transaction.objects.create(
            transaction_type=Transaction.TransactionType.DEPOSIT,
            amount=Decimal('99.00'),
            destination_account=self.bob_savings,
            description='Bob private deposit',
        )

        # Alice sees her 3 transactions (including transfer to Bob), not Bob's private deposit
        resp = self.client.get(self.history_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 3)

        # Filter by transaction_type
        dep_resp = self.client.get(self.history_url, {'transaction_type': 'DEPOSIT'})
        self.assertEqual(dep_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dep_resp.data['count'], 1)
        self.assertEqual(dep_resp.data['results'][0]['transaction_type'], 'DEPOSIT')

        # Filter by date range
        today = timezone.localdate().isoformat()
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        date_resp = self.client.get(
            self.history_url,
            {'start_date': today, 'end_date': tomorrow},
        )
        self.assertEqual(date_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(date_resp.data['count'], 3)

        future_resp = self.client.get(
            self.history_url,
            {'start_date': tomorrow},
        )
        self.assertEqual(future_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(future_resp.data['count'], 0)

    def test_downloadable_account_statement(self):
        self.client.force_authenticate(user=self.alice)
        self.client.post(
            self.deposit_url,
            {'account_id': self.alice_savings.id, 'amount': '100.00'},
            format='json',
        )
        statement_url = reverse('account-statement', kwargs={'pk': self.alice_savings.id})
        resp = self.client.get(statement_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp['Content-Type'], 'text/csv')
        self.assertIn(self.alice_savings.account_number, resp.content.decode('utf-8'))

        # Other user cannot download Alice's statement
        self.client.force_authenticate(user=self.bob)
        self.assertEqual(self.client.get(statement_url).status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_management_and_frozen_account_rules(self):
        admin_accounts_url = reverse('admin-account-list')
        admin_txns_url = reverse('admin-transaction-list')
        admin_account_detail = reverse('admin-account-detail', kwargs={'pk': self.alice_savings.id})

        # Regular customer is denied
        self.client.force_authenticate(user=self.alice)
        self.assertEqual(self.client.get(admin_accounts_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(admin_txns_url).status_code, status.HTTP_403_FORBIDDEN)

        # Admin can view all accounts and freeze an account
        self.client.force_authenticate(user=self.admin)
        all_accounts = self.client.get(admin_accounts_url)
        self.assertEqual(all_accounts.status_code, status.HTTP_200_OK)
        self.assertEqual(all_accounts.data['count'], 3)

        freeze_resp = self.client.patch(
            admin_account_detail,
            {'status': 'FROZEN'},
            format='json',
        )
        self.assertEqual(freeze_resp.status_code, status.HTTP_200_OK)

        # Frozen account cannot process transactions
        self.client.force_authenticate(user=self.alice)
        deposit_resp = self.client.post(
            self.deposit_url,
            {'account_id': self.alice_savings.id, 'amount': '100.00'},
            format='json',
        )
        self.assertEqual(deposit_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_root_and_api_index_public(self):
        for url_name in ('root', 'api-root'):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp.data['status'], 'running')
            self.assertIn('endpoints', resp.data)
