from django.contrib.auth.models import AbstractUser
from django.db import models


class Customer(AbstractUser):
    """Custom user model representing a bank customer or staff member."""

    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_joined']

    def __str__(self) -> str:
        return f"{self.username} ({self.email})"
