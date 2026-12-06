from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(UserAdmin):
    """Admin configuration for the Customer model."""

    list_display = (
        'id',
        'username',
        'email',
        'first_name',
        'last_name',
        'phone_number',
        'is_staff',
        'is_active',
    )
    fieldsets = UserAdmin.fieldsets + (
        ('Customer Details', {'fields': ('phone_number', 'address', 'date_of_birth')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Customer Details', {'fields': ('email', 'phone_number', 'address', 'date_of_birth')}),
    )
