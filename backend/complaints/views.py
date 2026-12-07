from rest_framework import viewsets, mixins, permissions, status, filters
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
from django.utils import timezone
from .models import Complaint, ComplaintTimeline, ComplaintEvidence, ComplaintStatus, ComplaintPriority
from .serializers import (
    ComplaintListSerializer, ComplaintDetailSerializer, ComplaintCreateSerializer,
    ComplaintCitizenEditSerializer, ComplaintEvidenceSerializer, ComplaintTimelineSerializer
)
from accounts.models import UserRole, User, READ_ORIENTED_LEADERSHIP_ROLES
from accounts.permissions import IsOwnerOrStaff, IsOfficer, IsFieldEmployee, IsAuthority, IsAdminUserRole
from accounts.services import scope_complaints_for, staff_scope_q, staff_covers
from notifications.services import create_notification
from sla.services import run_overdue_check
from .pagination import ComplaintPagination
from .routing import department_for_category, notify_department
from departments.models import Department
from .services import (
    transition_complaint_status, calculate_sla_deadline, InvalidTransitionError
)
from aiengine.classifier import predict_complaint_priority, suggest_department
from aiengine.sentiment import analyze_sentiment
from aiengine.duplicate_detector import check_duplicate_complaints

# Minimum length for justification notes (rejection / reopen appeals), as
# documented in README.md ("Requires 15+ char justification note").
JUSTIFICATION_MIN_LENGTH = 15

# Statuses a complainant may move their complaint to (appeal only).
CITIZEN_ALLOWED_STATUSES = {ComplaintStatus.REOPENED}

# Statuses per staff role (in addition to the state-machine validation).
FIELD_EMPLOYEE_ALLOWED_STATUSES = {
    ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK, ComplaintStatus.RESOLVED
}
OFFICER_ALLOWED_STATUSES = {
    ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK,
    ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED, ComplaintStatus.ESCALATED,
    ComplaintStatus.CITIZEN_FEEDBACK, ComplaintStatus.REOPENED,
}
EVIDENCE_TYPES_ALLOWED = {'SUBMISSION', 'FIELD_PROGRESS', 'RESOLUTION'}
MAX_EVIDENCE_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class ComplaintViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Complaint API.

    SECURITY: only create/list/retrieve are exposed as generic HTTP verbs.
    There is deliberately NO generic update (PUT/PATCH) or destroy (DELETE)
    endpoint, which eliminates complaint mass-assignment and hard deletion.
    All changes go through the audited, role-restricted actions below.
    """
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrStaff]
    pagination_class = ComplaintPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['ticket_number', 'title', 'description', 'category', 'location__area', 'location__ward']
    ordering_fields = ['created_at', 'priority', 'status', 'upvotes_count']

    def list(self, request, *args, **kwargs):
        run_overdue_check()
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user
        if not user or not user.is_authenticated:
            return Complaint.objects.filter(is_public=True)

        if user.is_superuser or user.role == UserRole.ADMIN:
            return Complaint.objects.all()

        # Municipal Commissioner: everything inside their district.
        if user.role == UserRole.AUTHORITY:
            return scope_complaints_for(user, Complaint.objects.all())

        # Read-oriented leadership (District/Higher Authority, Representative,
        # Minister, Chief Minister): jurisdiction / portfolio scoped, and only
        # for reading. Mutating actions are blocked separately below.
        if user.role in READ_ORIENTED_LEADERSHIP_ROLES:
            return scope_complaints_for(user, Complaint.objects.all())

        # Officer / Department Head: department-scoped (plus untriaged
        # complaints with no department yet, their own assignments and their
        # own submissions). An officer WITHOUT a department only sees their own
        # assignments/submissions — never the whole table.
        if user.role in (UserRole.OFFICER, UserRole.DEPT_HEAD):
            scoped = Q(assigned_officer=user) | Q(citizen=user)
            area_q = staff_scope_q(user)
            if area_q is not None:
                scoped |= area_q
            return Complaint.objects.filter(scoped).distinct()

        if user.role == UserRole.FIELD_EMPLOYEE:
            return Complaint.objects.filter(
                Q(assigned_field_employee=user) | Q(citizen=user)
            ).distinct()

        # CITIZEN role: view own complaints OR public complaints
        view_type = self.request.query_params.get('view_type', 'all')
        if view_type == 'mine':
            return Complaint.objects.filter(citizen=user)
        elif view_type == 'public':
            return Complaint.objects.filter(is_public=True)

        return Complaint.objects.filter(Q(citizen=user) | Q(is_public=True)).distinct()

    def get_serializer_class(self):
        if self.action == 'create':
            return ComplaintCreateSerializer
        elif self.action == 'retrieve':
            return ComplaintDetailSerializer
        return ComplaintListSerializer

    def _run_ai_analysis(self, complaint):
        """Run the genuine AI pipeline (priority, department, sentiment) and
        recalculate the SLA deadline for the complaint's current text."""
        full_text = f"{complaint.title} {complaint.description}"
        ai_prio, conf = predict_complaint_priority(full_text)
        dept_id, dept_obj = suggest_department(full_text)
        sentiment_label, sentiment_score = analyze_sentiment(full_text)

        complaint.ai_predicted_priority = ai_prio
        complaint.ai_confidence_score = conf
        complaint.ai_sentiment_label = sentiment_label
        complaint.priority = ai_prio

        # The AI only SUGGESTS a department. Routing follows the category the
        # citizen chose (see complaints/routing.py).
        complaint.ai_suggested_department = dept_obj
        if not complaint.department:
            complaint.department = department_for_category(complaint.category) or dept_obj

        complaint.sla_deadline = calculate_sla_deadline(complaint)
        complaint.save()
        return ai_prio, conf, sentiment_label

    def perform_create(self, serializer):
        evidence_urls = serializer.validated_data.pop('evidence_image_urls', [])
        data = serializer.validated_data
        routed = department_for_category(data.get('category'))
        extra = {'department': routed} if routed else {}
        location = data.get('location')
        if location and data.get('latitude') is None:
            extra.update(latitude=location.latitude, longitude=location.longitude)
        complaint = serializer.save(citizen=self.request.user, **extra)

        # Genuine AI Processing Step (server-side)
        complaint.status = ComplaintStatus.AI_ANALYZED
        ai_prio, conf, sentiment_label = self._run_ai_analysis(complaint)

        # Save initial timeline entry
        ComplaintTimeline.objects.create(
            complaint=complaint,
            status_from=ComplaintStatus.SUBMITTED,
            status_to=ComplaintStatus.AI_ANALYZED,
            actor=self.request.user,
            remarks=f"Complaint submitted. AI Analysis: Priority={ai_prio} (Conf: {conf*100:.0f}%), Sentiment={sentiment_label}."
        )

        notify_department(complaint)

        # Handle evidence URLs if passed
        for url in evidence_urls:
            ComplaintEvidence.objects.create(
                complaint=complaint,
                image_url=url,
                uploaded_by=self.request.user,
                evidence_type='SUBMISSION'
            )

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def public(self, request):
        """Public complaint feed for unauthenticated or public viewers"""
        queryset = Complaint.objects.filter(is_public=True).order_by('-created_at')
        category = request.query_params.get('category')
        ward = request.query_params.get('ward')
        if category:
            queryset = queryset.filter(category=category)
        if ward:
            queryset = queryset.filter(location__ward=ward)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = ComplaintListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = ComplaintListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def vote(self, request, pk=None):
        """Toggle the citizen's upvote on a public complaint.

        All rules (public-only, no self-voting) and the atomic counter sync
        live in voting.services.toggle_vote — single source of truth shared
        with the /api/voting/ endpoint.
        """
        from voting.services import toggle_vote, VoteError
        complaint = self.get_object()
        try:
            result = toggle_vote(request.user, complaint)
        except VoteError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_403_FORBIDDEN)
        complaint.refresh_from_db(fields=['upvotes_count'])
        return Response({'status': result, 'upvotes_count': complaint.upvotes_count})

    def _deny_read_only_leadership(self, user):
        """Read-oriented leadership roles may never mutate complaint records."""
        if user.is_read_oriented_leadership():
            raise PermissionDenied(
                "Your role has read-only access. Operational complaint changes "
                "are handled by departmental officers and field staff."
            )

    @action(detail=True, methods=['post'], permission_classes=[IsOfficer])
    def assign(self, request, pk=None):
        """Officer/Dept-Head assigns department, officer, or field employee.

        Object-level scoping (IsOwnerOrStaff) restricts this to complaints of
        the staff member's own department; assignee roles are validated.
        """
        self._deny_read_only_leadership(request.user)
        complaint = self.get_object()
        officer_id = request.data.get('officer_id')
        field_emp_id = request.data.get('field_employee_id')
        dept_id = request.data.get('department_id')
        remarks = request.data.get('remarks', 'Task assigned by officer.')

        if dept_id:
            try:
                dept_pk = int(dept_id)
            except (TypeError, ValueError):
                return Response({'error': 'Unknown department.'}, status=status.HTTP_400_BAD_REQUEST)
            # Only superusers/authority/admin may move a complaint between
            # departments; officers may only set/keep their own department.
            if not (request.user.is_superuser or
                    request.user.role in (UserRole.ADMIN, UserRole.AUTHORITY) or
                    (request.user.department_id and request.user.department_id == dept_pk)):
                return Response(
                    {'error': 'Officers can only assign complaints within their own department.'},
                    status=status.HTTP_403_FORBIDDEN
                )
            department = Department.objects.filter(id=dept_pk, is_active=True).first()
            if not department:
                return Response({'error': 'Unknown department.'}, status=status.HTTP_400_BAD_REQUEST)
            complaint.department = department
        if officer_id:
            officer = User.objects.filter(id=officer_id).first()
            if not officer or officer.role not in (UserRole.OFFICER, UserRole.DEPT_HEAD):
                return Response(
                    {'error': 'officer_id must reference an OFFICER or DEPT_HEAD user.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not staff_covers(officer, complaint):
                return Response({'error': 'That officer belongs to another department or district.'},
                                status=status.HTTP_400_BAD_REQUEST)
            complaint.assigned_officer = officer
        if field_emp_id:
            field_emp = User.objects.filter(id=field_emp_id).first()
            if not field_emp or field_emp.role != UserRole.FIELD_EMPLOYEE:
                return Response(
                    {'error': 'field_employee_id must reference a FIELD_EMPLOYEE user.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not staff_covers(field_emp, complaint):
                return Response({'error': 'That field worker belongs to another department or district.'},
                                status=status.HTTP_400_BAD_REQUEST)
            complaint.assigned_field_employee = field_emp
            if request.user.role == UserRole.OFFICER and not complaint.assigned_officer:
                complaint.assigned_officer = request.user

        target = ComplaintStatus.FIELD_WORK if field_emp_id else ComplaintStatus.ASSIGNED
        reassigning = complaint.status == target and (officer_id or field_emp_id)
        try:
            if reassigning:
                complaint.save()
                ComplaintTimeline.objects.create(
                    complaint=complaint, status_from=target, status_to=target,
                    actor=request.user, remarks=f'Reassigned. {remarks}')
            else:
                complaint = transition_complaint_status(complaint, target, request.user, remarks)
        except InvalidTransitionError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        for person in (officer_id and complaint.assigned_officer,
                       field_emp_id and complaint.assigned_field_employee):
            if person:
                create_notification(person, f'New work: {complaint.ticket_number}',
                                    f"You have been assigned '{complaint.title}'.",
                                    'ASSIGNMENT', complaint.id)
        return Response(ComplaintDetailSerializer(complaint, context={'request': request}).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def directive(self, request, pk=None):
        """Leadership instruction on a complaint inside their scope.

        This is how ministers, MLAs, collectors, police superintendents and
        commissioners act: they direct the department. They do not do the
        field work, so the complaint status is not changed.
        """
        user = request.user
        if not (user.is_read_oriented_leadership() or user.role == UserRole.AUTHORITY):
            raise PermissionDenied('Only government authorities can issue directives.')
        # get_queryset is already limited to this account's area / portfolio.
        complaint = self.get_queryset().filter(pk=pk).first()
        if not complaint:
            return Response({'error': 'This complaint is outside your area.'},
                            status=status.HTTP_404_NOT_FOUND)
        message = (request.data.get('message') or '').strip()
        if not 10 <= len(message) <= 500:
            return Response({'error': 'Write a directive of 10 to 500 characters.'},
                            status=status.HTTP_400_BAD_REQUEST)
        office = user.designation or user.get_role_display()
        ComplaintTimeline.objects.create(
            complaint=complaint, status_from=complaint.status, status_to=complaint.status,
            actor=user, remarks=f'Directive from {office}: {message}')
        notify_department(complaint, title=f'Directive: {complaint.ticket_number}',
                          message=f'{office}: {message}', kind='DIRECTIVE')
        for person in (complaint.assigned_officer, complaint.assigned_field_employee):
            if person:
                create_notification(person, f'Directive: {complaint.ticket_number}',
                                    f'{office}: {message}', 'DIRECTIVE', complaint.id)
        return Response(ComplaintDetailSerializer(complaint, context={'request': request}).data)

    @action(detail=True, methods=['patch'], url_path='edit', permission_classes=[permissions.IsAuthenticated])
    def edit(self, request, pk=None):
        """Complainant edits their own complaint — only before assignment.

        Uses the safe `ComplaintCitizenEditSerializer`; AI analysis and the SLA
        deadline are recomputed from the edited text.
        """
        self._deny_read_only_leadership(request.user)
        complaint = self.get_object()
        if complaint.citizen != request.user:
            raise PermissionDenied("Only the complainant may edit this complaint.")
        if complaint.status not in (ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED):
            return Response(
                {'error': 'Complaints can only be edited before they are assigned.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ComplaintCitizenEditSerializer(complaint, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        ai_prio, conf, sentiment_label = self._run_ai_analysis(complaint)
        ComplaintTimeline.objects.create(
            complaint=complaint,
            status_from=complaint.status,
            status_to=complaint.status,
            actor=request.user,
            remarks=f"Complaint edited by complainant. AI re-analysis: Priority={ai_prio} (Conf: {conf*100:.0f}%)."
        )
        return Response(ComplaintDetailSerializer(complaint, context={'request': request}).data)

    def _authorize_status_change(self, user, complaint, new_status):
        """Raise PermissionDenied when the user's role may not set `new_status`."""
        if user.is_superuser or user.role in (UserRole.ADMIN, UserRole.AUTHORITY):
            return
        if user.role == UserRole.CITIZEN:
            # Ownership: only the complainant may appeal their own ticket
            # (the queryset also exposes other citizens' PUBLIC complaints).
            if complaint.citizen_id != user.id:
                raise PermissionDenied("Only the complainant may change their own complaint's status.")
            if new_status not in CITIZEN_ALLOWED_STATUSES:
                raise PermissionDenied(
                    "Citizens cannot change complaint status directly; only reopen appeals are allowed."
                )
            return
        if user.role == UserRole.FIELD_EMPLOYEE:
            if user != complaint.assigned_field_employee:
                raise PermissionDenied("Only the assigned field employee may update this task.")
            if new_status not in FIELD_EMPLOYEE_ALLOWED_STATUSES:
                raise PermissionDenied(
                    "Field employees can only set IN_PROGRESS, FIELD_WORK or RESOLVED."
                )
            return
        # OFFICER / DEPT_HEAD — object scoping already applied by IsOwnerOrStaff
        if new_status not in OFFICER_ALLOWED_STATUSES:
            raise PermissionDenied("Officers cannot set this status directly.")

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def update_status(self, request, pk=None):
        """Role-authorized, state-machine-validated status change with remarks."""
        self._deny_read_only_leadership(request.user)
        complaint = self.get_object()
        new_status = request.data.get('status')
        remarks = (request.data.get('remarks') or '').strip()

        if not new_status or new_status not in ComplaintStatus.values:
            return Response({'error': 'Invalid status provided.'}, status=status.HTTP_400_BAD_REQUEST)

        # Rejection & reopening require a documented justification note.
        if new_status in (ComplaintStatus.REJECTED, ComplaintStatus.REOPENED) and \
                len(remarks) < JUSTIFICATION_MIN_LENGTH:
            return Response(
                {'error': f'A justification note of at least {JUSTIFICATION_MIN_LENGTH} characters '
                          f'is required for rejection or reopening.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            self._authorize_status_change(request.user, complaint, new_status)
        except PermissionDenied as exc:
            return Response({'error': str(exc)}, status=status.HTTP_403_FORBIDDEN)

        try:
            complaint = transition_complaint_status(
                complaint, new_status, request.user, remarks or 'Status updated.'
            )
        except InvalidTransitionError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ComplaintDetailSerializer(complaint, context={'request': request}).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def upload_evidence(self, request, pk=None):
        """Upload evidence image/link for complaint (object-scoped, validated)."""
        self._deny_read_only_leadership(request.user)
        complaint = self.get_object()
        # Only the complainant or genuinely assigned staff may attach evidence;
        # the queryset alone would let any citizen attach images to other
        # citizens' PUBLIC complaints.
        user = request.user
        assigned_staff = (
            user.is_superuser
            or user.role in (UserRole.ADMIN, UserRole.AUTHORITY, UserRole.OFFICER, UserRole.DEPT_HEAD)
            or (user.role == UserRole.FIELD_EMPLOYEE
                and complaint.assigned_field_employee_id == user.id)
        )
        if complaint.citizen_id != user.id and not assigned_staff:
            return Response(
                {'error': 'Only the complainant or assigned staff may upload evidence.'},
                status=status.HTTP_403_FORBIDDEN
            )
        evidence_type = request.data.get('evidence_type', 'FIELD_PROGRESS')
        if evidence_type not in EVIDENCE_TYPES_ALLOWED:
            return Response({'error': 'Invalid evidence_type.'}, status=status.HTTP_400_BAD_REQUEST)
        caption = request.data.get('caption', '')
        image_url = request.data.get('image_url')
        image_file = request.FILES.get('image')

        if image_file is not None:
            if getattr(image_file, 'size', 0) > MAX_EVIDENCE_UPLOAD_BYTES:
                return Response({'error': 'Image exceeds the 5 MB upload limit.'},
                                status=status.HTTP_400_BAD_REQUEST)
            content_type = getattr(image_file, 'content_type', '') or ''
            if not content_type.startswith('image/'):
                return Response({'error': 'Uploaded file must be an image.'},
                                status=status.HTTP_400_BAD_REQUEST)
        elif not image_url:
            return Response({'error': 'Provide either an image file or an image_url.'},
                            status=status.HTTP_400_BAD_REQUEST)

        evidence = ComplaintEvidence.objects.create(
            complaint=complaint,
            image=image_file,
            image_url=image_url,
            evidence_type=evidence_type,
            uploaded_by=request.user,
            caption=caption
        )
        return Response(ComplaintEvidenceSerializer(evidence).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def check_duplicates(self, request):
        """Check duplicate complaints before submission using TF-IDF + Cosine similarity"""
        title = request.data.get('title', '')
        description = request.data.get('description', '')
        location_id = request.data.get('location_id')
        category = request.data.get('category')

        full_text = f"{title} {description}"
        duplicates = check_duplicate_complaints(full_text, location_id=location_id, category=category)
        return Response({'duplicates': duplicates})
