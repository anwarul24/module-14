from django.urls import path

from .views import (
    AccountBalanceView,
    AccountDetailView,
    AccountListCreateView,
    AccountStatementView,
    AdminAccountDetailView,
    AdminAccountListView,
    AdminTransactionDetailView,
    AdminTransactionListView,
    DepositView,
    TransactionHistoryView,
    TransferView,
    WithdrawView,
)

urlpatterns = [
    path('accounts/', AccountListCreateView.as_view(), name='account-list-create'),
    path('accounts/<int:pk>/', AccountDetailView.as_view(), name='account-detail'),
    path('accounts/<int:pk>/balance/', AccountBalanceView.as_view(), name='account-balance'),
    path('accounts/<int:pk>/statement/', AccountStatementView.as_view(), name='account-statement'),
    path('transactions/deposit/', DepositView.as_view(), name='transaction-deposit'),
    path('transactions/withdraw/', WithdrawView.as_view(), name='transaction-withdraw'),
    path('transactions/transfer/', TransferView.as_view(), name='transaction-transfer'),
    path('transactions/', TransactionHistoryView.as_view(), name='transaction-history'),
    path('admin/accounts/', AdminAccountListView.as_view(), name='admin-account-list'),
    path('admin/accounts/<int:pk>/', AdminAccountDetailView.as_view(), name='admin-account-detail'),
    path('admin/transactions/', AdminTransactionListView.as_view(), name='admin-transaction-list'),
    path('admin/transactions/<int:pk>/', AdminTransactionDetailView.as_view(), name='admin-transaction-detail'),
]
