from rest_framework import permissions


class IsAccountOwner(permissions.BasePermission):
    """Allow access only to the owner of the bank account."""

    message = 'You do not have permission to access this bank account.'

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user
