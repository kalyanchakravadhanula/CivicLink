from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserRole
from departments.models import Department
from locations.models import Location
from complaints.models import Complaint, ComplaintStatus, ComplaintPriority

User = get_user_model()

class ComplaintsTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.citizen = User.objects.create_user(
            username='citizen_user', email='citizen@test.com', password='password123', role=UserRole.CITIZEN
        )
        self.officer = User.objects.create_user(
            username='officer_user', email='officer@test.com', password='password123', role=UserRole.OFFICER
        )
        self.department = Department.objects.create(name='Roads & Infrastructure', code='ROAD')
        self.location = Location.objects.create(zone='Central', ward='Ward 1', area='MG Road')

    def test_complaint_submission_and_ai_trigger(self):
        self.client.force_authenticate(user=self.citizen)
        payload = {
            'title': 'Dangerous Pothole on MG Road Main Junction',
            'description': 'A very deep pothole causing traffic slowdown and accident hazard near bus stand.',
            'category': 'POTHOLE',
            'location': self.location.id,
            'department': self.department.id
        }
        response = self.client.post('/api/complaints/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Complaint.objects.count(), 1)

        comp = Complaint.objects.first()
        self.assertEqual(comp.citizen, self.citizen)
        self.assertIsNotNone(comp.ai_predicted_priority)
        self.assertIsNotNone(comp.sla_deadline)

    def test_citizen_cannot_access_officer_assignment_endpoint(self):
        self.client.force_authenticate(user=self.citizen)
        comp = Complaint.objects.create(
            citizen=self.citizen, title='Test Pothole', description='Test', location=self.location
        )
        response = self.client.post(f'/api/complaints/{comp.id}/assign/', {'officer_id': self.officer.id})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_officer_can_assign_complaint(self):
        # STAGE 2: officers are department-scoped, so the officer and the
        # complaint now share a department (previously any officer could touch
        # any complaint regardless of department).
        department = Department.objects.create(name='Roads Dept', code='ROADS2')
        self.officer.department = department
        self.officer.save()
        self.client.force_authenticate(user=self.officer)
        comp = Complaint.objects.create(
            citizen=self.citizen, title='Test Pothole', description='Test',
            location=self.location, department=department
        )
        response = self.client.post(f'/api/complaints/{comp.id}/assign/', {'officer_id': self.officer.id, 'remarks': 'Assigned'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        comp.refresh_from_db()
        self.assertEqual(comp.assigned_officer, self.officer)
