from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserRole
from departments.models import Department
from locations.models import Location

User = get_user_model()

class AccountsAuthTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.citizen = User.objects.create_user(
            username='test_citizen',
            email='citizen@test.com',
            password='password123',
            role=UserRole.CITIZEN
        )
        self.officer = User.objects.create_user(
            username='test_officer',
            email='officer@test.com',
            password='password123',
            role=UserRole.OFFICER
        )

    def test_user_registration(self):
        payload = {
            'username': 'new_citizen',
            'email': 'new@test.com',
            'password': 'password123',
            'confirm_password': 'password123',
            'first_name': 'New',
            'last_name': 'User',
            'role': UserRole.CITIZEN
        }
        response = self.client.post('/api/accounts/register/', payload)
        self.assertEqual(response.status_code, status.HTTP_217_CREATED if response.status_code == 217 else status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='new_citizen').exists())

    def test_token_obtain(self):
        payload = {
            'username': 'test_citizen',
            'password': 'password123'
        }
        response = self.client.post('/api/accounts/token/', payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('role', response.data['user'])
        self.assertEqual(response.data['user']['role'], 'CITIZEN')


class PrivilegeEscalationRegressionTestCase(TestCase):
    """STAGE 1 regression tests: no user-controlled privilege escalation.

    Covers:
    - Public registration can never create a privileged account.
    - Self-service profile updates can never modify role/department/location.
    - Legitimate profile editing still works.
    - Administrator-managed provisioning (create staff, change roles) still works.
    """

    def setUp(self):
        self.client = APIClient()
        self.department = Department.objects.create(name='Water Board', code='WAT')
        self.location = Location.objects.create(zone='Central', ward='Ward 9', area='Ameerpet')
        self.citizen = User.objects.create_user(
            username='plain_citizen', email='plain@test.com',
            password='password123', role=UserRole.CITIZEN
        )
        self.admin = User.objects.create_user(
            username='sys_admin', email='admin@test.com',
            password='password123', role=UserRole.ADMIN
        )

    # --- Public registration ----------------------------------------------

    def test_normal_citizen_registration_still_works(self):
        payload = {
            'username': 'honest_citizen', 'email': 'honest@test.com',
            'password': 'password123', 'confirm_password': 'password123',
            'first_name': 'Honest', 'last_name': 'Citizen',
        }
        response = self.client.post('/api/accounts/register/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='honest_citizen')
        self.assertEqual(user.role, UserRole.CITIZEN)
        self.assertTrue(user.check_password('password123'))

    def test_registration_cannot_create_admin(self):
        payload = {
            'username': 'evil_admin', 'email': 'evil@test.com',
            'password': 'password123', 'confirm_password': 'password123',
            'role': UserRole.ADMIN,
        }
        response = self.client.post('/api/accounts/register/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='evil_admin')
        self.assertEqual(user.role, UserRole.CITIZEN,
                         "Anonymous registration must never create a privileged account")

    def test_registration_ignores_role_department_and_location(self):
        payload = {
            'username': 'sneaky_officer', 'email': 'sneaky@test.com',
            'password': 'password123', 'confirm_password': 'password123',
            'role': UserRole.OFFICER,
            'department': self.department.id,
            'location': self.location.id,
        }
        response = self.client.post('/api/accounts/register/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='sneaky_officer')
        self.assertEqual(user.role, UserRole.CITIZEN)
        self.assertIsNone(user.department)
        self.assertIsNone(user.location)

    # --- Self-service profile updates --------------------------------------

    def test_citizen_cannot_self_promote_via_me_patch(self):
        self.client.force_authenticate(user=self.citizen)
        response = self.client.patch(
            '/api/accounts/me/',
            {'role': UserRole.ADMIN, 'department': self.department.id,
             'location': self.location.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.role, UserRole.CITIZEN,
                         "Users must not promote themselves through /api/accounts/me/")
        self.assertIsNone(self.citizen.department)
        self.assertIsNone(self.citizen.location)

    def test_citizen_can_edit_legitimate_profile_fields(self):
        self.client.force_authenticate(user=self.citizen)
        response = self.client.patch(
            '/api/accounts/me/',
            {'first_name': 'Updated', 'phone': '9876543210',
             'address': 'Flat 12, Hyderabad', 'email': 'newmail@test.com'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.first_name, 'Updated')
        self.assertEqual(self.citizen.phone, '9876543210')
        self.assertEqual(self.citizen.address, 'Flat 12, Hyderabad')
        self.assertEqual(self.citizen.email, 'newmail@test.com')

    # --- Legitimate administrator provisioning -----------------------------

    def test_admin_can_create_staff_user_with_role(self):
        self.client.force_authenticate(user=self.admin)
        payload = {
            'username': 'new_officer', 'password': 'password123',
            'role': UserRole.OFFICER, 'department': self.department.id,
        }
        response = self.client.post('/api/accounts/users/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='new_officer')
        self.assertEqual(user.role, UserRole.OFFICER)
        self.assertEqual(user.department, self.department)
        self.assertTrue(user.check_password('password123'))

    def test_admin_can_change_user_role_via_detail_endpoint(self):
        target = User.objects.create_user(
            username='promo_target', email='promo@test.com',
            password='password123', role=UserRole.OFFICER
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            f'/api/accounts/users/{target.id}/', {'role': UserRole.DEPT_HEAD}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        target.refresh_from_db()
        self.assertEqual(target.role, UserRole.DEPT_HEAD)

    def test_non_admin_cannot_manage_users(self):
        self.client.force_authenticate(user=self.citizen)
        list_resp = self.client.get('/api/accounts/users/')
        self.assertEqual(list_resp.status_code, status.HTTP_403_FORBIDDEN)
        patch_resp = self.client.patch(
            f'/api/accounts/users/{self.citizen.id}/', {'role': UserRole.ADMIN}, format='json'
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_403_FORBIDDEN)
