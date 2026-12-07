"""STAGE 4 regression tests: settings hardening, vote atomicity/rules,
chatbot throttling, SLA scan permissions, notification scoping."""
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import UserRole
from departments.models import Department
from locations.models import Location
from complaints.models import Complaint, ComplaintStatus
from voting.models import ComplaintVote
from notifications.models import Notification

User = get_user_model()


class SettingsSanityTestCase(TestCase):
    """Locks in the Stage 4 settings hardening."""

    def test_no_committed_insecure_secret_key(self):
        self.assertNotEqual(
            settings.SECRET_KEY,
            'django-insecure-civiclink-key-change-in-production-!@#$1234'
        )
        self.assertGreaterEqual(len(settings.SECRET_KEY), 50)

    def test_access_token_lifetime_is_short(self):
        from rest_framework_simplejwt.settings import api_settings as jwt_settings
        self.assertLessEqual(jwt_settings.ACCESS_TOKEN_LIFETIME, timedelta(minutes=60))

    def test_throttle_rates_configured(self):
        rates = settings.REST_FRAMEWORK.get('DEFAULT_THROTTLE_RATES', {})
        self.assertIn('auth', rates)
        self.assertIn('chatbot', rates)

    def test_allowed_hosts_not_wildcard_in_dev(self):
        self.assertNotIn('*', settings.ALLOWED_HOSTS)


class VotingHardeningTestCase(TestCase):

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.dept = Department.objects.create(name='Roads', code='RD')
        self.location = Location.objects.create(zone='Z', ward='W1', area='A')
        self.citizen_a = User.objects.create_user(username='cita', email='a@t.com', password='password123', role=UserRole.CITIZEN)
        self.citizen_b = User.objects.create_user(username='citb', email='b@t.com', password='password123', role=UserRole.CITIZEN)
        self.officer = User.objects.create_user(username='offrd', email='o@t.com', password='password123', role=UserRole.OFFICER, department=self.dept)
        self.public = Complaint.objects.create(
            citizen=self.citizen_a, title='Public issue', description='A public civic issue here',
            location=self.location, department=self.dept, status=ComplaintStatus.AI_ANALYZED, is_public=True
        )
        self.private = Complaint.objects.create(
            citizen=self.citizen_a, title='Private issue', description='A private civic issue here',
            location=self.location, department=self.dept, status=ComplaintStatus.AI_ANALYZED, is_public=False
        )

    def test_vote_syncs_counter_atomically(self):
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.post(f'/api/complaints/{self.public.id}/vote/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['status'], 'voted')
        self.public.refresh_from_db()
        self.assertEqual(self.public.upvotes_count, 1)

    def test_unvote_decrements_and_never_negative(self):
        self.client.force_authenticate(user=self.citizen_b)
        self.client.post(f'/api/complaints/{self.public.id}/vote/')
        resp = self.client.post(f'/api/complaints/{self.public.id}/vote/')
        self.assertEqual(resp.data['status'], 'unvoted')
        self.public.refresh_from_db()
        self.assertEqual(self.public.upvotes_count, 0)

    def test_self_vote_blocked(self):
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post(f'/api/complaints/{self.public.id}/vote/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.public.refresh_from_db()
        self.assertEqual(self.public.upvotes_count, 0)

    def test_private_complaint_not_votable(self):
        # Officer can SEE the private department complaint (404 is not the
        # expected result here) but still cannot vote on it.
        self.client.force_authenticate(user=self.officer)
        resp = self.client.post(f'/api/complaints/{self.private.id}/vote/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.private.refresh_from_db()
        self.assertEqual(self.private.upvotes_count, 0)

    def test_voting_endpoint_syncs_counter_both_ways(self):
        self.client.force_authenticate(user=self.citizen_b)
        r1 = self.client.post('/api/voting/', {'complaint': self.public.id}, format='json')
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.public.refresh_from_db()
        self.assertEqual(self.public.upvotes_count, 1)
        r2 = self.client.post('/api/voting/', {'complaint': self.public.id}, format='json')
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.public.refresh_from_db()
        self.assertEqual(self.public.upvotes_count, 0)

    def test_voting_endpoint_self_vote_blocked(self):
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post('/api/voting/', {'complaint': self.public.id}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_voting_update_disallowed(self):
        vote = ComplaintVote.objects.create(citizen=self.citizen_b, complaint=self.public)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.patch(f'/api/voting/{vote.id}/', {'complaint': self.private.id}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_voting_queryset_scoped_to_own_votes(self):
        vote = ComplaintVote.objects.create(citizen=self.citizen_b, complaint=self.public)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.get(f'/api/voting/{vote.id}/')
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)


class ChatbotHardeningTestCase(TestCase):

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_oversized_message_rejected(self):
        resp = self.client.post('/api/chatbot/query/', {'message': 'x' * 1001})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_message_rejected(self):
        resp = self.client.post('/api/chatbot/query/', {'message': ''})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_faq_reply_has_honest_source(self):
        resp = self.client.post('/api/chatbot/query/', {'message': 'How do I report a pothole?'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('reply', resp.data)
        # No Gemini key in tests -> the canned knowledge base must identify
        # itself honestly rather than pretending to be an AI model.
        self.assertEqual(resp.data['source'], 'CIVICLINK_KNOWLEDGE_BASE')

    def test_chatbot_throttled_after_rate(self):
        # NOTE: DRF captures DEFAULT_THROTTLE_RATES into a class attribute at
        # import time (rest_framework/throttling.py), so override_settings on
        # REST_FRAMEWORK cannot change it — patch the attribute DRF really
        # reads instead of pretending the settings path works.
        from rest_framework.throttling import ScopedRateThrottle
        original_rates = ScopedRateThrottle.THROTTLE_RATES
        ScopedRateThrottle.THROTTLE_RATES = {**original_rates, 'chatbot': '3/min'}
        try:
            for _ in range(3):
                resp = self.client.post('/api/chatbot/query/', {'message': 'sla'})
                self.assertEqual(resp.status_code, status.HTTP_200_OK)
            blocked = self.client.post('/api/chatbot/query/', {'message': 'sla again'})
            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        finally:
            ScopedRateThrottle.THROTTLE_RATES = original_rates
            cache.clear()


class SLAPermissionTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.citizen = User.objects.create_user(username='cita', email='a@t.com', password='password123', role=UserRole.CITIZEN)
        self.officer = User.objects.create_user(username='offrd', email='o@t.com', password='password123', role=UserRole.OFFICER)

    def test_citizen_cannot_trigger_global_breach_scan(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post('/api/sla/check-breaches/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_officer_can_trigger_breach_scan(self):
        self.client.force_authenticate(user=self.officer)
        resp = self.client.post('/api/sla/check-breaches/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('breached_count_updated', resp.data)


class NotificationScopeTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user_a = User.objects.create_user(username='cita', email='a@t.com', password='password123', role=UserRole.CITIZEN)
        self.user_b = User.objects.create_user(username='citb', email='b@t.com', password='password123', role=UserRole.CITIZEN)
        self.notif_a = Notification.objects.create(user=self.user_a, title='T1', message='M1')
        self.notif_b = Notification.objects.create(user=self.user_b, title='T2', message='M2')

    def test_clients_cannot_create_notifications(self):
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.post('/api/notifications/', {'title': 'fake', 'message': 'spam'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_clients_cannot_delete_notifications(self):
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.delete(f'/api/notifications/{self.notif_a.id}/')
        self.assertEqual(resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_mark_read_scoped_to_own(self):
        self.client.force_authenticate(user=self.user_a)
        ok = self.client.post(f'/api/notifications/{self.notif_a.id}/mark_read/')
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.notif_a.refresh_from_db()
        self.assertTrue(self.notif_a.is_read)
        denied = self.client.post(f'/api/notifications/{self.notif_b.id}/mark_read/')
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)

    def test_list_shows_only_own_notifications(self):
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get('/api/notifications/')
        ids = [n['id'] for n in resp.data['results']]
        self.assertIn(self.notif_a.id, ids)
        self.assertNotIn(self.notif_b.id, ids)


class ComplaintPIIScopeTestCase(TestCase):
    """Stage 5: complaint detail must never leak citizen/staff contact data.

    Public complaints are readable by every authenticated user (Stage 2 civic
    participation rule), so nested users must be PII-free for every viewer —
    the frontend only renders id/username/first_name/last_name.
    """

    def setUp(self):
        self.client = APIClient()
        self.dept = Department.objects.create(name='Water', code='WS')
        self.location = Location.objects.create(zone='Z', ward='W2', area='B')
        self.owner = User.objects.create_user(
            username='ownr', email='own@t.com', phone='+91111111111',
            address='12-3-456 Road, Hyderabad',
            password='password123', role=UserRole.CITIZEN
        )
        self.other = User.objects.create_user(
            username='othr', email='oth@t.com', password='password123', role=UserRole.CITIZEN
        )
        self.officer = User.objects.create_user(
            username='offwtr', email='off@t.com', phone='+91222222222',
            password='password123', role=UserRole.OFFICER, department=self.dept
        )
        self.public = Complaint.objects.create(
            citizen=self.owner, title='Open manhole',
            description='Dangerous open manhole near the park entrance',
            location=self.location, department=self.dept,
            status=ComplaintStatus.ASSIGNED, is_public=True,
            assigned_officer=self.officer,
        )

    def test_non_owner_reader_sees_no_contact_pii(self):
        self.client.force_authenticate(user=self.other)
        resp = self.client.get(f'/api/complaints/{self.public.id}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        for nested in ('citizen', 'assigned_officer'):
            payload = resp.data[nested]
            self.assertIsNotNone(payload, f'{nested} should be serialised')
            for forbidden in ('email', 'phone', 'address', 'location', 'is_superuser'):
                self.assertNotIn(forbidden, payload, f'{nested}.{forbidden} must not leak')
            self.assertIn('username', payload)
            self.assertIn('first_name', payload)

    def test_owner_payload_also_pii_free_but_identity_present(self):
        self.client.force_authenticate(user=self.owner)
        resp = self.client.get(f'/api/complaints/{self.public.id}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertNotIn('email', resp.data['citizen'])
        self.assertNotIn('phone', resp.data['citizen'])
        self.assertEqual(resp.data['citizen']['username'], 'ownr')

    def test_staff_viewer_sees_pii_free_nested_users_too(self):
        self.client.force_authenticate(user=self.officer)
        resp = self.client.get(f'/api/complaints/{self.public.id}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertNotIn('email', resp.data['citizen'])
        self.assertNotIn('phone', resp.data['citizen'])
