from datetime import date

from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import TransactionFilter
from .models import BankAccount, Transaction
from .permissions import IsAccountOwner
from .serializers import (
    AdminBankAccountSerializer,
    BankAccountBalanceSerializer,
    BankAccountSerializer,
    DepositWithdrawSerializer,
    TransactionSerializer,
    TransferSerializer,
)
from .services import (
    deposit_funds,
    generate_account_statement_csv,
    transfer_funds,
    withdraw_funds,
)


class AccountListCreateView(generics.ListCreateAPIView):
    """List the authenticated customer's accounts or open a new bank account."""

    permission_classes = [IsAuthenticated]
    serializer_class = BankAccountSerializer

    def get_queryset(self):
        return BankAccount.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class AccountDetailView(generics.RetrieveAPIView):
    """Retrieve details of a specific bank account owned by the authenticated customer."""

    permission_classes = [IsAuthenticated, IsAccountOwner]
    serializer_class = BankAccountSerializer
    queryset = BankAccount.objects.select_related('owner').all()


class AccountBalanceView(generics.RetrieveAPIView):
    """Check the current balance of a specific bank account owned by the customer."""

    permission_classes = [IsAuthenticated, IsAccountOwner]
    serializer_class = BankAccountBalanceSerializer
    queryset = BankAccount.objects.all()


class AccountStatementView(APIView):
    """Download a CSV statement for an owned bank account with optional date filtering."""

    permission_classes = [IsAuthenticated, IsAccountOwner]

    def get(self, request, pk):
        account = get_object_or_404(BankAccount.objects.select_related('owner'), pk=pk)
        self.check_object_permissions(request, account)

        start_date = self._parse_date(request.query_params.get('start_date'), 'start_date')
        end_date = self._parse_date(request.query_params.get('end_date'), 'end_date')

        csv_content = generate_account_statement_csv(
            account,
            start_date=start_date,
            end_date=end_date,
        )
        response = HttpResponse(csv_content, content_type='text/csv')
        response['Content-Disposition'] = (
            f'attachment; filename="statement_{account.account_number}.csv"'
        )
        return response

    @staticmethod
    def _parse_date(raw_value, field_name):
        if not raw_value:
            return None
        try:
            return date.fromisoformat(raw_value)
        except ValueError:
            raise ValidationError({field_name: 'Invalid date format. Use YYYY-MM-DD.'})


class DepositView(APIView):
    """Deposit money into the authenticated customer's bank account."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DepositWithdrawSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        txn, account = deposit_funds(
            user=request.user,
            account_id=serializer.validated_data['resolved_account_id'],
            amount=serializer.validated_data['amount'],
            description=serializer.validated_data.get('description', ''),
        )
        return Response(
            {
                'message': 'Deposit successful.',
                'balance': f'{account.balance:.2f}',
                'transaction': TransactionSerializer(txn).data,
            },
            status=status.HTTP_201_CREATED,
        )


class WithdrawView(APIView):
    """Withdraw money from the authenticated customer's bank account."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DepositWithdrawSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        txn, account = withdraw_funds(
            user=request.user,
            account_id=serializer.validated_data['resolved_account_id'],
            amount=serializer.validated_data['amount'],
            description=serializer.validated_data.get('description', ''),
        )
        return Response(
            {
                'message': 'Withdrawal successful.',
                'balance': f'{account.balance:.2f}',
                'transaction': TransactionSerializer(txn).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TransferView(APIView):
    """Transfer money from an owned bank account to another bank account."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        txn, from_account, _ = transfer_funds(
            user=request.user,
            from_account_id=serializer.validated_data['resolved_from_account_id'],
            to_account_id=serializer.validated_data['resolved_to_account_id'],
            amount=serializer.validated_data['amount'],
            description=serializer.validated_data.get('description', ''),
        )
        return Response(
            {
                'message': 'Transfer successful.',
                'from_account_balance': f'{from_account.balance:.2f}',
                'transaction': TransactionSerializer(txn).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TransactionHistoryView(generics.ListAPIView):
    """List paginated transaction history for the authenticated customer's accounts."""

    permission_classes = [IsAuthenticated]
    serializer_class = TransactionSerializer
    filterset_class = TransactionFilter

    def get_queryset(self):
        return (
            Transaction.objects.filter(
                Q(source_account__owner=self.request.user)
                | Q(destination_account__owner=self.request.user)
            )
            .select_related('source_account', 'destination_account')
            .distinct()
        )


class AdminAccountListView(generics.ListAPIView):
    """Admin endpoint to view all bank accounts across all customers."""

    permission_classes = [IsAdminUser]
    serializer_class = AdminBankAccountSerializer
    queryset = BankAccount.objects.select_related('owner').all()
    filterset_fields = ('account_type', 'status', 'owner')


class AdminAccountDetailView(generics.RetrieveUpdateAPIView):
    """Admin endpoint to view or update a bank account's status or daily limit."""

    permission_classes = [IsAdminUser]
    serializer_class = AdminBankAccountSerializer
    queryset = BankAccount.objects.select_related('owner').all()


class AdminTransactionListView(generics.ListAPIView):
    """Admin endpoint to view all transaction records."""

    permission_classes = [IsAdminUser]
    serializer_class = TransactionSerializer
    queryset = Transaction.objects.select_related('source_account', 'destination_account').all()
    filterset_class = TransactionFilter


class AdminTransactionDetailView(generics.RetrieveAPIView):
    """Admin endpoint to inspect a single transaction record."""

    permission_classes = [IsAdminUser]
    serializer_class = TransactionSerializer
    queryset = Transaction.objects.select_related('source_account', 'destination_account').all()
