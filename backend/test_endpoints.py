"""STAGE 6 endpoint tests: AI predictions, content moderation, analytics RBAC."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import UserRole
from departments.models import Department

User = get_user_model()


class AIPredictionEndpointsTestCase(TestCase):
    """Locks the /api/ai/ contract used by CreateComplaint + dashboards."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.citizen = User.objects.create_user(
            username='aic', email='aic@t.com', password='password123', role=UserRole.CITIZEN
        )
        self.authority = User.objects.create_user(
            username='aia', email='aia@t.com', password='password123', role=UserRole.AUTHORITY
        )
        Department.objects.create(name='Water Supply & Sewage Board', code='WSSB')

    def test_predict_priority_requires_authentication(self):
        resp = self.client.post('/api/ai/predict-priority/', {'text': 'urgent leak'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_predict_priority_returns_bounded_confidence(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post(
            '/api/ai/predict-priority/',
            {'text': 'There is a huge water pipeline leak flooding the street'},
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn(resp.data['priority'], ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])
        self.assertIsInstance(resp.data['confidence'], float)
        self.assertGreaterEqual(resp.data['confidence'], 0.0)
        self.assertLessEqual(resp.data['confidence'], 1.0)
        self.assertTrue(resp.data['confidence_percentage'].endswith('%'))

    def test_predict_priority_empty_text_is_400(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post('/api/ai/predict-priority/', {'text': ''}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_suggest_department_returns_department_fields(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post(
            '/api/ai/suggest-department/',
            {'text': 'sewage overflow near drain'},
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('department_id', resp.data)
        self.assertIn('department_name', resp.data)
        self.assertIn('department_code', resp.data)

    def test_check_duplicates_returns_duplicates_key(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post(
            '/api/ai/check-duplicates/',
            {'text': 'pothole on nehru road'},
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('duplicates', resp.data)

    def test_authority_only_ai_endpoints_gate_by_role(self):
        # Citizen: 403 on all three (permission checked before any ML runs).
        self.client.force_authenticate(user=self.citizen)
        for path in ('/api/ai/clusters/', '/api/ai/anomalies/', '/api/ai/forecasting/'):
            self.assertEqual(self.client.get(path).status_code, status.HTTP_403_FORBIDDEN, path)
        # Authority passes the permission gate (forecasting tolerates sparse DB).
        self.client.force_authenticate(user=self.authority)
        self.assertEqual(
            self.client.get('/api/ai/forecasting/').status_code,
            status.HTTP_200_OK
        )


class ModerationEndpointTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.citizen = User.objects.create_user(
            username='modc', email='modc@t.com', password='password123', role=UserRole.CITIZEN
        )

    def test_requires_authentication(self):
        resp = self.client.post('/api/moderation/check/', {'title': 't', 'description': 'd'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_clean_content_passes(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post(
            '/api/moderation/check/',
            {'title': 'Broken streetlight near the park entrance',
             'description': 'The streetlight has been flickering for three nights and is now fully dark.'},
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['is_approved'])
        self.assertFalse(resp.data['is_profane'])
        self.assertEqual(resp.data['recommendation'], 'PASS')

    def test_short_description_flagged_as_spam_for_review(self):
        self.client.force_authenticate(user=self.citizen)
        resp = self.client.post(
            '/api/moderation/check/',
            {'title': 'Road issue', 'description': 'bad road'},
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['is_spam'])
        self.assertEqual(resp.data['recommendation'], 'REVIEW')


class AnalyticsRBACTestCase(TestCase):
    """city-pulse is deliberately public; everything else is authority-only."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.citizen = User.objects.create_user(
            username='anc', email='anc@t.com', password='password123', role=UserRole.CITIZEN
        )
        self.officer = User.objects.create_user(
            username='ano', email='ano@t.com', password='password123', role=UserRole.OFFICER
        )
        self.authority = User.objects.create_user(
            username='ana', email='ana@t.com', password='password123', role=UserRole.AUTHORITY
        )

    def test_city_pulse_is_anonymous(self):
        resp = self.client.get('/api/analytics/city-pulse/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_authority_dashboard_gates(self):
        self.assertEqual(self.client.get('/api/analytics/authority-dashboard/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(user=self.citizen)
        self.assertEqual(self.client.get('/api/analytics/authority-dashboard/').status_code, status.HTTP_403_FORBIDDEN)
        # Officers are NOT part of IsAuthority (documented behavior).
        self.client.force_authenticate(user=self.officer)
        self.assertEqual(self.client.get('/api/analytics/authority-dashboard/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(user=self.authority)
        self.assertEqual(self.client.get('/api/analytics/authority-dashboard/').status_code, status.HTTP_200_OK)

    def test_trends_hotspots_export_authority_only(self):
        self.client.force_authenticate(user=self.citizen)
        for path in ('/api/analytics/trends/', '/api/analytics/hotspots/', '/api/analytics/export/'):
            self.assertEqual(self.client.get(path).status_code, status.HTTP_403_FORBIDDEN, path)
        self.client.force_authenticate(user=self.officer)
        for path in ('/api/analytics/trends/', '/api/analytics/hotspots/', '/api/analytics/export/'):
            self.assertEqual(self.client.get(path).status_code, status.HTTP_403_FORBIDDEN, path)

    def test_export_is_csv_without_contact_pii(self):
        self.client.force_authenticate(user=self.authority)
        resp = self.client.get('/api/analytics/export/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('csv', resp.get('Content-Type', '').lower())
        if getattr(resp, 'streaming', False):
            body = b''.join(resp.streaming_content).decode('utf-8', 'ignore')
        else:
            body = resp.content.decode('utf-8', 'ignore')
        header = body.splitlines()[0].lower() if body else ''
        self.assertNotIn('email', header)
        self.assertNotIn('phone', header)
