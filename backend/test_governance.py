"""End-to-end tests of the real organisation created by `setup_civiclink`."""
import tempfile
from io import StringIO
from datetime import timedelta

from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User, UserRole
from complaints.models import Complaint
from complaints.routing import CATEGORY_DEPARTMENT
from locations.models import Location
from notifications.models import Notification
from sla.services import run_overdue_check


@override_settings(DEBUG=True, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class GovernanceTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.folder = tempfile.mkdtemp()
        with override_settings(DEBUG=True):
            call_command('setup_civiclink', output=cls.folder, stdout=StringIO())
        cls.citizen = User.objects.create_user('asha', password='x', role=UserRole.CITIZEN)

    def user(self, name):
        return User.objects.get(username=name)

    def as_(self, name):
        self.client.force_authenticate(self.citizen if name == 'asha' else self.user(name))
        return self.client

    def file(self, category='STREETLIGHT', district='Suryanagar', **extra):
        location = Location.objects.filter(city=district).first()
        data = {'title': 'Problem near market', 'description': 'It has been like this for a week',
                'category': category, 'location': location.id, **extra}
        response = self.as_('asha').post('/api/complaints/', data, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return Complaint.objects.order_by('-id').first()

    def test_one_holder_per_top_office(self):
        for role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM):
            self.assertEqual(User.objects.filter(role=role).count(), 1)
        self.assertEqual(User.objects.filter(role=UserRole.MINISTER).count(), 7)
        self.assertEqual(User.objects.filter(role=UserRole.REPRESENTATIVE).count(), 8)
        self.assertEqual(User.objects.filter(role=UserRole.CITIZEN).count(), 1)  # only ours

    def test_setup_is_repeatable(self):
        before = User.objects.count()
        call_command('setup_civiclink', output=self.folder, stdout=StringIO())
        self.assertEqual(User.objects.count(), before)

    def test_every_category_routes_to_its_department(self):
        for category, code in CATEGORY_DEPARTMENT.items():
            self.assertEqual(self.file(category).department.code, code, category)

    def test_client_cannot_override_department(self):
        from departments.models import Department
        wrong = Department.objects.get(code='PARK')
        self.assertEqual(self.file('POTHOLE', department=wrong.id).department.code, 'ROAD')

    def test_location_is_required(self):
        response = self.as_('asha').post('/api/complaints/', {
            'title': 'Problem near market', 'description': 'Broken for a week',
            'category': 'POTHOLE'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('location', response.data)

    def test_only_responsible_district_head_is_told(self):
        self.file('STREETLIGHT')
        told = set(Notification.objects.values_list('user__username', flat=True))
        self.assertEqual(told, {'head.elec.suryanagar'})

    def test_who_can_see_a_complaint(self):
        c = self.file('STREETLIGHT')
        seat = c.location.jurisdiction
        own_mla = User.objects.get(role=UserRole.REPRESENTATIVE, jurisdiction=seat).username
        see = ['cm', 'dycm', 'chief.secretary', 'dgp', 'minister.elec', own_mla,
               'collector.suryanagar', 'sp.suryanagar', 'commissioner.suryanagar',
               'head.elec.suryanagar', 'officer.elec.suryanagar', 'admin']
        for name in see:
            ids = [r['id'] for r in self.as_(name).get('/api/complaints/').data['results']]
            self.assertIn(c.id, ids, name)
        hidden = ['minister.road', 'mla.krishnaveni1', 'collector.krishnaveni',
                  'commissioner.krishnaveni', 'head.elec.krishnaveni', 'head.road.suryanagar',
                  'field1.elec.suryanagar']
        for name in hidden:
            ids = [r['id'] for r in self.as_(name).get('/api/complaints/').data['results']]
            self.assertNotIn(c.id, ids, name)

    def test_every_authority_dashboard_loads_with_scoped_numbers(self):
        self.file('STREETLIGHT', 'Suryanagar')
        self.file('POTHOLE', 'Krishnaveni')
        expected = {'cm': 2, 'dycm': 2, 'chief.secretary': 2, 'minister.elec': 1,
                    'collector.suryanagar': 1, 'commissioner.krishnaveni': 1,
                    'mla.nandivanam1': 0}
        for name, total in expected.items():
            client = self.as_(name)
            for path in ('authority-dashboard', 'overview', 'trends', 'hotspots', 'export'):
                self.assertEqual(client.get(f'/api/analytics/{path}/').status_code, 200, (name, path))
            data = client.get('/api/analytics/authority-dashboard/').data
            self.assertEqual(data['total_complaints'], total, name)
        self.assertEqual(self.as_('officer.elec.suryanagar')
                         .get('/api/analytics/authority-dashboard/').status_code, 403)

    def test_full_chain_and_reopen_cycle(self):
        c = self.file('STREETLIGHT')
        url = f'/api/complaints/{c.id}/'
        officer = self.user('officer.elec.suryanagar')
        field = self.user('field1.elec.suryanagar')

        def post(name, path, data):
            response = self.as_(name).post(url + path, data, format='json')
            self.assertLess(response.status_code, 300, (name, path, response.data))

        post('head.elec.suryanagar', 'assign/', {'officer_id': officer.id})
        post(officer.username, 'assign/', {'field_employee_id': field.id})
        other = self.user('field2.elec.suryanagar')
        post(officer.username, 'assign/', {'field_employee_id': other.id})  # reassign
        post(officer.username, 'assign/', {'field_employee_id': field.id})
        post(field.username, 'update_status/', {'status': 'RESOLVED', 'remarks': 'Lamp replaced'})
        for _ in range(2):
            response = self.as_('asha').post('/api/feedback/', {
                'complaint': c.id, 'rating': 4, 'comments': 'Good', 'is_satisfied': True})
            self.assertEqual(response.status_code, 201, response.data)
            c.refresh_from_db()
            self.assertEqual(c.status, 'CLOSED')
            post('asha', 'update_status/', {'status': 'REOPENED',
                                            'remarks': 'The light failed again tonight'})
            post(officer.username, 'assign/', {'field_employee_id': field.id})
            post(field.username, 'update_status/', {'status': 'RESOLVED', 'remarks': 'Fixed again'})

    def test_cannot_assign_outside_district(self):
        c = self.file('STREETLIGHT')
        wrong = self.user('officer.elec.krishnaveni')
        response = self.as_('head.elec.suryanagar').post(
            f'/api/complaints/{c.id}/assign/', {'officer_id': wrong.id})
        self.assertEqual(response.status_code, 400)

    def test_directives(self):
        c = self.file('STREETLIGHT')
        url = f'/api/complaints/{c.id}/directive/'
        message = {'message': 'Please restore the light within a day.'}
        self.assertEqual(self.as_('minister.elec').post(url, message).status_code, 200)
        self.assertEqual(self.as_('collector.suryanagar').post(url, message).status_code, 200)
        self.assertEqual(self.as_('minister.road').post(url, message).status_code, 404)
        self.assertEqual(self.as_('officer.elec.suryanagar').post(url, message).status_code, 403)
        self.assertEqual(self.as_('asha').post(url, message).status_code, 403)
        self.assertTrue(c.timeline.filter(remarks__startswith='Directive from').exists())
        self.assertTrue(Notification.objects.filter(notification_type='DIRECTIVE').exists())

    def test_overdue_is_flagged_and_escalated_automatically(self):
        c = self.file('STREETLIGHT')
        Complaint.objects.filter(pk=c.pk).update(sla_deadline=timezone.now() - timedelta(hours=1))
        self.assertEqual(run_overdue_check(force=True), 1)
        c.refresh_from_db()
        self.assertTrue(c.is_sla_breached)
        told = set(Notification.objects.filter(notification_type='SLA_BREACH')
                   .values_list('user__username', flat=True))
        self.assertTrue({'head.elec.suryanagar', 'collector.suryanagar',
                         'commissioner.suryanagar', 'minister.elec'} <= told)
        self.assertEqual(run_overdue_check(force=True), 0)  # no repeat alerts

    def test_admin_sees_whole_register(self):
        data = self.as_('admin').get('/api/accounts/users/').data
        self.assertEqual(len(data), User.objects.count())

    def test_feedback_comment_is_optional(self):
        c = self.file('STREETLIGHT')
        Complaint.objects.filter(pk=c.pk).update(status='RESOLVED')
        response = self.as_('asha').post('/api/feedback/', {
            'complaint': c.id, 'rating': 5, 'comments': '', 'is_satisfied': True}, format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_create_returns_id_so_photos_can_be_attached(self):
        area = Location.objects.first()
        response = self.as_('asha').post('/api/complaints/', {
            'title': 'Broken light near school', 'description': 'The street light has been off for a week.',
            'category': 'STREETLIGHT', 'location': area.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertEqual(response.data['ticket_number'], complaint.ticket_number)


    def test_citizen_can_appeal_a_rejected_complaint(self):
        c = self.file('STREETLIGHT')
        Complaint.objects.filter(pk=c.pk).update(status='REJECTED')
        response = self.as_('asha').post(f'/api/complaints/{c.id}/update_status/', {
            'status': 'REOPENED', 'remarks': 'The light is still not working at night.'})
        self.assertEqual(response.status_code, 200, response.data)

    def test_every_government_account_has_a_unique_name(self):
        names = [u.get_full_name() for u in User.objects.exclude(role='CITIZEN').exclude(username='asha')]
        self.assertEqual(len(names), len(set(names)))
