from django.contrib import admin
from django.urls import include, path

from .views import api_root

urlpatterns = [
    path('', api_root, name='root'),
    path('api/', api_root, name='api-root'),
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),
    path('api/', include('banking.urls')),
]
