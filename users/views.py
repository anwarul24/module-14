from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Customer
from .serializers import (
    AdminCustomerSerializer,
    CustomerLoginSerializer,
    CustomerProfileSerializer,
    CustomerRegistrationSerializer,
)


class RegisterView(generics.CreateAPIView):
    """Register a new customer account."""

    queryset = Customer.objects.all()
    permission_classes = [AllowAny]
    serializer_class = CustomerRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        customer = serializer.save()
        return Response(
            {
                'message': 'Customer registered successfully.',
                'user': CustomerProfileSerializer(customer).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """Authenticate a customer and return JWT access/refresh tokens."""

    permission_classes = [AllowAny]
    serializer_class = CustomerLoginSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the currently authenticated customer's profile."""

    permission_classes = [IsAuthenticated]
    serializer_class = CustomerProfileSerializer

    def get_object(self):
        return self.request.user


class AdminCustomerListView(generics.ListAPIView):
    """Admin endpoint to list all registered customers."""

    permission_classes = [IsAdminUser]
    serializer_class = AdminCustomerSerializer
    queryset = Customer.objects.all()


class AdminCustomerDetailView(generics.RetrieveUpdateAPIView):
    """Admin endpoint to retrieve or update a specific customer."""

    permission_classes = [IsAdminUser]
    serializer_class = AdminCustomerSerializer
    queryset = Customer.objects.all()
