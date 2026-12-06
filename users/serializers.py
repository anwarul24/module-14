from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Customer


class CustomerProfileSerializer(serializers.ModelSerializer):
    """Serializer for viewing and updating the authenticated customer's profile."""

    class Meta:
        model = Customer
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'address',
            'date_of_birth',
            'date_joined',
            'updated_at',
        )
        read_only_fields = ('id', 'username', 'date_joined', 'updated_at')


class CustomerRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for registering a new bank customer."""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'},
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=False,
        style={'input_type': 'password'},
    )

    class Meta:
        model = Customer
        fields = (
            'id',
            'username',
            'email',
            'password',
            'password_confirm',
            'first_name',
            'last_name',
            'phone_number',
            'address',
            'date_of_birth',
        )
        read_only_fields = ('id',)

    def validate(self, attrs):
        password_confirm = attrs.pop('password_confirm', None)
        if password_confirm is not None and attrs.get('password') != password_confirm:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        customer = Customer(**validated_data)
        customer.set_password(password)
        customer.save()
        return customer


class CustomerLoginSerializer(TokenObtainPairSerializer):
    """JWT login serializer returning access/refresh tokens along with customer info."""

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = CustomerProfileSerializer(self.user).data
        return data


class AdminCustomerSerializer(serializers.ModelSerializer):
    """Serializer for admin inspection and management of customers."""

    accounts_count = serializers.IntegerField(source='accounts.count', read_only=True)

    class Meta:
        model = Customer
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'address',
            'date_of_birth',
            'is_active',
            'is_staff',
            'date_joined',
            'updated_at',
            'accounts_count',
        )
        read_only_fields = ('id', 'username', 'date_joined', 'updated_at', 'accounts_count')
