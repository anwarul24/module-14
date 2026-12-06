from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

Customer = get_user_model()


class CustomerAuthAndProfileTests(APITestCase):
    """Tests for customer registration, login, profile management, and admin customer views."""

    def setUp(self):
        self.register_url = reverse('auth-register')
        self.login_url = reverse('auth-login')
        self.profile_url = reverse('customer-profile')
        self.admin_customers_url = reverse('admin-customer-list')

        self.customer = Customer.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Smith',
            phone_number='01700000001',
        )
        self.admin_user = Customer.objects.create_superuser(
            username='bankadmin',
            email='admin@example.com',
            password='AdminPassword123!',
        )

    def test_register_customer_success(self):
        payload = {
            'username': 'bob',
            'email': 'bob@example.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
            'first_name': 'Bob',
            'last_name': 'Jones',
            'phone_number': '01700000002',
            'address': '123 Main St',
        }
        response = self.client.post(self.register_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user']['username'], 'bob')
        self.assertTrue(Customer.objects.filter(username='bob').exists())

    def test_register_password_mismatch_rejected(self):
        payload = {
            'username': 'bob',
            'email': 'bob@example.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'DifferentPass123!',
        }
        response = self.client.post(self.register_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password_confirm', response.data)

    def test_login_returns_jwt_and_user_info(self):
        response = self.client.post(
            self.login_url,
            {'username': 'alice', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['username'], 'alice')

    def test_profile_requires_authentication(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_customer_can_view_and_update_own_profile(self):
        self.client.force_authenticate(user=self.customer)
        get_resp = self.client.get(self.profile_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data['email'], 'alice@example.com')

        patch_resp = self.client.patch(
            self.profile_url,
            {'phone_number': '01811112222', 'address': '456 Lake View', 'is_staff': True},
            format='json',
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.phone_number, '01811112222')
        self.assertEqual(self.customer.address, '456 Lake View')
        self.assertFalse(self.customer.is_staff)

    def test_admin_customer_endpoints_permissions(self):
        self.client.force_authenticate(user=self.customer)
        resp = self.client.get(self.admin_customers_url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin_user)
        admin_resp = self.client.get(self.admin_customers_url)
        self.assertEqual(admin_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_resp.data['count'], 2)
