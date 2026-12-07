"""STAGE 2 regression tests: complaint permissions, mass-assignment prevention,
workflow (state machine + role rules), IDOR protection and feedback gating."""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserRole
from departments.models import Department
from locations.models import Location
from complaints.models import Complaint, ComplaintTimeline, ComplaintStatus

User = get_user_model()


def make_complaint(citizen, location, department=None, status_value=ComplaintStatus.AI_ANALYZED, is_public=True):
    complaint = Complaint.objects.create(
        citizen=citizen, title='Test issue', description='A test civic issue description',
        location=location, department=department, status=status_value, is_public=is_public
    )
    return complaint


class ComplaintWorkflowSecurityTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.dept_roads = Department.objects.create(name='Roads', code='RD')
        self.dept_water = Department.objects.create(name='Water', code='WT')
        self.location = Location.objects.create(zone='Z', ward='W1', area='A')

        self.citizen_a = User.objects.create_user(username='cita', email='a@t.com', password='password123', role=UserRole.CITIZEN)
        self.citizen_b = User.objects.create_user(username='citb', email='b@t.com', password='password123', role=UserRole.CITIZEN)
        self.officer_roads = User.objects.create_user(username='offrd', email='or@t.com', password='password123', role=UserRole.OFFICER, department=self.dept_roads)
        self.officer_water = User.objects.create_user(username='offwt', email='ow@t.com', password='password123', role=UserRole.OFFICER, department=self.dept_water)
        self.officer_nodept = User.objects.create_user(username='offnd', email='on@t.com', password='password123', role=UserRole.OFFICER)
        self.dept_head = User.objects.create_user(username='headrd', email='h@t.com', password='password123', role=UserRole.DEPT_HEAD, department=self.dept_roads)
        self.field_emp = User.objects.create_user(username='fieldy', email='f@t.com', password='password123', role=UserRole.FIELD_EMPLOYEE)
        self.authority = User.objects.create_user(username='auth1', email='au@t.com', password='password123', role=UserRole.AUTHORITY)
        self.admin = User.objects.create_user(username='adm1', email='ad@t.com', password='password123', role=UserRole.ADMIN)

    # --- Mass assignment / generic verbs -----------------------------------

    def test_generic_update_and_delete_removed(self):
        c = make_complaint(self.citizen_a, self.location)
        self.client.force_authenticate(user=self.citizen_a)
        self.assertEqual(self.client.patch(f'/api/complaints/{c.id}/', {'status': 'CLOSED'}, format='json').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.put(f'/api/complaints/{c.id}/', {'title': 'x'}, format='json').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.delete(f'/api/complaints/{c.id}/').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_create_ignores_privileged_fields(self):
        self.client.force_authenticate(user=self.citizen_a)
        payload = {
            'title': 'Pothole', 'description': 'Deep pothole near the bus stand junction',
            'category': 'POTHOLE', 'location': self.location.id,
            'status': 'CLOSED', 'upvotes_count': 999, 'citizen': self.citizen_b.id,
            'is_sla_breached': True,
        }
        resp = self.client.post('/api/complaints/', payload)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        c = Complaint.objects.get(title='Pothole')
        self.assertEqual(c.citizen, self.citizen_a)
        self.assertEqual(c.upvotes_count, 0)
        self.assertFalse(c.is_sla_breached)
        self.assertNotEqual(c.status, 'CLOSED')

    # --- Citizen edit action -----------------------------------------------

    def test_citizen_edit_before_assignment_allowed(self):
        c = make_complaint(self.citizen_a, self.location)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.patch(f'/api/complaints/{c.id}/edit/', {'title': 'Corrected title'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        c.refresh_from_db()
        self.assertEqual(c.title, 'Corrected title')

    def test_citizen_edit_blocked_after_assignment(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.ASSIGNED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.patch(f'/api/complaints/{c.id}/edit/', {'title': 'Too late'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_citizen_cannot_edit_others_complaint(self):
        c = make_complaint(self.citizen_a, self.location, is_public=True)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.patch(f'/api/complaints/{c.id}/edit/', {'title': 'Hijack'}, format='json')
        # Public complaints are readable, but mutation by a non-owner is denied
        # by object-level permissions (DRF returns 403 once the object is visible).
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    # --- IDOR ---------------------------------------------------------------

    def test_private_complaint_invisible_to_other_citizen(self):
        c = make_complaint(self.citizen_a, self.location, is_public=False)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.get(f'/api/complaints/{c.id}/')
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_complaint_visible_to_other_citizens(self):
        c = make_complaint(self.citizen_a, self.location, is_public=True)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.get(f'/api/complaints/{c.id}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    # --- Department scoping --------------------------------------------------

    def test_officer_cross_department_blocked(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_water)
        resp = self.client.post(f'/api/complaints/{c.id}/assign/', {'officer_id': self.officer_water.id})
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_officer_same_department_can_assign(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_roads)
        resp = self.client.post(f'/api/complaints/{c.id}/assign/', {'officer_id': self.officer_roads.id, 'remarks': 'Taking this ticket'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        c.refresh_from_db()
        self.assertEqual(c.assigned_officer, self.officer_roads)
        self.assertEqual(c.status, ComplaintStatus.ASSIGNED)

    def test_officer_without_department_is_scoped(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_nodept)
        resp = self.client.get(f'/api/complaints/{c.id}/')
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_dept_head_sees_department_complaints_in_list(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.dept_head)
        resp = self.client.get('/api/complaints/')
        ids = [item['id'] for item in resp.data['results']]
        self.assertIn(c.id, ids)

    def test_assign_validates_assignee_role(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_roads)
        resp = self.client.post(f'/api/complaints/{c.id}/assign/', {'officer_id': self.citizen_b.id})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # --- Workflow: role rules ------------------------------------------------

    def test_citizen_cannot_close_own_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'CLOSED', 'remarks': 'I say it is done now.'})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_citizen_can_reopen_with_justification(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.CLOSED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'REOPENED', 'remarks': 'Problem still exists on site'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        c.refresh_from_db()
        self.assertEqual(c.status, ComplaintStatus.REOPENED)

    def test_reopen_requires_justification(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.CLOSED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'REOPENED', 'remarks': 'short'})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reject_requires_justification(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads, status_value=ComplaintStatus.ASSIGNED)
        self.client.force_authenticate(user=self.officer_roads)
        short = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'REJECTED', 'remarks': 'no'})
        self.assertEqual(short.status_code, status.HTTP_400_BAD_REQUEST)
        long = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'REJECTED', 'remarks': 'Duplicate of an older ticket in the same ward'})
        self.assertEqual(long.status_code, status.HTTP_200_OK)
        c.refresh_from_db()
        self.assertEqual(c.status, ComplaintStatus.REJECTED)

    def test_invalid_transition_rejected(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads, status_value=ComplaintStatus.SUBMITTED)
        self.client.force_authenticate(user=self.officer_roads)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'RESOLVED', 'remarks': 'Jumping the queue'})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_field_employee_unassigned_cannot_see_task(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.FIELD_WORK)
        self.client.force_authenticate(user=self.field_emp)
        self.assertEqual(self.client.get(f'/api/complaints/{c.id}/').status_code, status.HTTP_404_NOT_FOUND)

    def test_field_employee_assigned_can_resolve(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.FIELD_WORK)
        c.assigned_field_employee = self.field_emp
        c.save()
        self.client.force_authenticate(user=self.field_emp)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'RESOLVED', 'remarks': 'Pothole filled and compacted'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        c.refresh_from_db()
        self.assertEqual(c.status, ComplaintStatus.RESOLVED)
        self.assertIsNotNone(c.resolution_date)

    def test_field_employee_cannot_reject(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.FIELD_WORK)
        c.assigned_field_employee = self.field_emp
        c.save()
        self.client.force_authenticate(user=self.field_emp)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'REJECTED', 'remarks': 'I do not feel like doing this work'})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_authority_can_complete_workflow(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.authority)
        resp = self.client.post(f'/api/complaints/{c.id}/update_status/', {'status': 'CLOSED', 'remarks': 'Auto-closing after review window'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_timeline_recorded_for_transition(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_roads)
        self.client.post(f'/api/complaints/{c.id}/assign/', {'officer_id': self.officer_roads.id, 'remarks': 'Assigning to myself'})
        entry = ComplaintTimeline.objects.filter(complaint=c).order_by('-created_at').first()
        self.assertEqual(entry.status_to, ComplaintStatus.ASSIGNED)
        self.assertEqual(entry.actor, self.officer_roads)

    # --- Evidence ------------------------------------------------------------

    def test_unrelated_user_cannot_upload_evidence(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.FIELD_WORK)
        self.client.force_authenticate(user=self.field_emp)
        resp = self.client.post(f'/api/complaints/{c.id}/upload_evidence/', {'image_url': 'https://example.com/pic.png'})
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_evidence_type_validated(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.FIELD_WORK)
        c.assigned_field_employee = self.field_emp
        c.save()
        self.client.force_authenticate(user=self.field_emp)
        resp = self.client.post(f'/api/complaints/{c.id}/upload_evidence/', {'image_url': 'https://example.com/pic.png', 'evidence_type': 'BOGUS'})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # --- Ownership guards on public complaints (found in Stage 2 review) ----

    def test_citizen_cannot_reopen_others_public_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.CLOSED, is_public=True)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.post(
            f'/api/complaints/{c.id}/update_status/',
            {'status': 'REOPENED', 'remarks': 'I think this should be reopened again'}
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        c.refresh_from_db()
        self.assertEqual(c.status, ComplaintStatus.CLOSED)

    def test_citizen_cannot_upload_evidence_to_others_public_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.IN_PROGRESS, is_public=True)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.post(f'/api/complaints/{c.id}/upload_evidence/', {'image_url': 'https://example.com/fake.png'})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(c.evidence_files.exists())

    def test_owner_can_upload_evidence_to_own_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.IN_PROGRESS, is_public=True)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post(f'/api/complaints/{c.id}/upload_evidence/', {'image_url': 'https://example.com/own.png'})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_officer_cannot_reassign_complaint_to_other_department(self):
        c = make_complaint(self.citizen_a, self.location, department=self.dept_roads)
        self.client.force_authenticate(user=self.officer_roads)
        resp = self.client.post(
            f'/api/complaints/{c.id}/assign/',
            {'department_id': self.dept_water.id, 'officer_id': self.officer_water.id}
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        c.refresh_from_db()
        self.assertEqual(c.department, self.dept_roads)


class FeedbackWorkflowTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.location = Location.objects.create(zone='Z', ward='W1', area='A')
        self.citizen_a = User.objects.create_user(username='cita', email='a@t.com', password='password123', role=UserRole.CITIZEN)
        self.citizen_b = User.objects.create_user(username='citb', email='b@t.com', password='password123', role=UserRole.CITIZEN)

    def _feedback_payload(self, complaint):
        return {'complaint': complaint.id, 'rating': 4, 'comments': 'Resolved quickly, thank you', 'is_satisfied': True}

    def test_feedback_blocked_on_unresolved_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.SUBMITTED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_feedback_closes_resolved_complaint(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.citizen_a)
        resp = self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        c.refresh_from_db()
        self.assertEqual(c.status, ComplaintStatus.CLOSED)

    def test_duplicate_feedback_blocked(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.citizen_a)
        self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        resp2 = self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        # Rejected either by the serializer's unique validation on the OneToOne
        # (400) or by the perform_create guard (403) — duplicates never persist.
        self.assertIn(resp2.status_code, (status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN))

    def test_feedback_by_non_owner_blocked(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.citizen_b)
        resp = self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_feedback_immutable_no_update_destroy(self):
        c = make_complaint(self.citizen_a, self.location, status_value=ComplaintStatus.RESOLVED)
        self.client.force_authenticate(user=self.citizen_a)
        created = self.client.post('/api/feedback/', self._feedback_payload(c), format='json')
        fid = created.data['id']
        self.assertEqual(self.client.delete(f'/api/feedback/{fid}/').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.patch(f'/api/feedback/{fid}/', {'rating': 1}, format='json').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
