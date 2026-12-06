from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """Public landing endpoint summarizing available Mini Bank API routes."""
    return Response(
        {
            'name': 'Mini Bank Management System API',
            'status': 'running',
            'endpoints': {
                'auth': {
                    'register': request.build_absolute_uri('/api/auth/register/'),
                    'login': request.build_absolute_uri('/api/auth/login/'),
                    'token_refresh': request.build_absolute_uri('/api/auth/token/refresh/'),
                },
                'profile': request.build_absolute_uri('/api/profile/'),
                'accounts': {
                    'list_create': request.build_absolute_uri('/api/accounts/'),
                    'detail': '/api/accounts/<id>/',
                    'balance': '/api/accounts/<id>/balance/',
                    'statement_csv': '/api/accounts/<id>/statement/',
                },
                'transactions': {
                    'history': request.build_absolute_uri('/api/transactions/'),
                    'deposit': request.build_absolute_uri('/api/transactions/deposit/'),
                    'withdraw': request.build_absolute_uri('/api/transactions/withdraw/'),
                    'transfer': request.build_absolute_uri('/api/transactions/transfer/'),
                },
                'admin_api': {
                    'customers': request.build_absolute_uri('/api/admin/customers/'),
                    'accounts': request.build_absolute_uri('/api/admin/accounts/'),
                    'transactions': request.build_absolute_uri('/api/admin/transactions/'),
                },
                'django_admin': request.build_absolute_uri('/admin/'),
            },
        }
    )
