from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import HttpResponse
import csv

from .serializers import (
    UserSerializer, RegisterSerializer, StaffCreateSerializer,
    AdminUserUpdateSerializer, CustomTokenObtainPairSerializer,
    AuditLogSerializer
)
from .permissions import IsAdminUserRole, IsOfficer, IsTechnicalAdmin
from .models import UserRole, AccountStatus, AuditLog
from .services import log_audit

User = get_user_model()

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    # Brute-force protection: 'auth' rate from DEFAULT_THROTTLE_RATES (per IP
    # for anonymous callers; ScopedRateThrottle handles the keying).
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    # Anti-spam: same 'auth' bucket as login attempts.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    """Self-service password change (also clears `must_change_password`)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        current = request.data.get('current_password', '')
        new = request.data.get('new_password', '')
        if not request.user.check_password(current):
            return Response({'error': 'Current password is incorrect.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if len(new or '') < 8:
            return Response({'error': 'New password must be at least 8 characters.'},
                            status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(new)
        request.user.must_change_password = False
        request.user.save(update_fields=['password', 'must_change_password'])
        return Response({'status': 'Password updated.'})


class UserListView(generics.ListCreateAPIView):
    """Technical Administrator user management list + provisioning."""
    permission_classes = [IsTechnicalAdmin]
    queryset = User.objects.all().order_by('-created_at')
    pagination_class = None  # the admin screen searches the full register

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return StaffCreateSerializer
        return UserSerializer

    def get_queryset(self):
        qs = User.objects.all().order_by('-created_at')
        # Optional filters for the admin portal.
        role = self.request.query_params.get('role')
        if role:
            qs = qs.filter(role=role)
        status_param = self.request.query_params.get('account_status')
        if status_param:
            qs = qs.filter(account_status=status_param)
        department = self.request.query_params.get('department')
        if department:
            qs = qs.filter(department_id=department)
        q = self.request.query_params.get('search')
        if q:
            qs = qs.filter(
                Q(username__icontains=q) | Q(email__icontains=q)
                | Q(first_name__icontains=q) | Q(last_name__icontains=q)
            )
        return qs

    def perform_create(self, serializer):
        user = serializer.save(
            provisioned_by=self.request.user,
            is_demo=False,
        )
        from django.utils import timezone
        user.provisioned_at = timezone.now()
        user.save(update_fields=['provisioned_at'])
        log_audit(
            AuditLog.Action.ACCOUNT_CREATED,
            actor=self.request.user, target=user,
            detail=f"role={user.role}, department={user.department_id}, "
                   f"jurisdiction={user.jurisdiction_id}, "
                   f"designation={user.designation}",
            request=self.request,
        )


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Technical Administrator-only user management detail endpoint.

    Reads use the safe `UserSerializer`; writes use `AdminUserUpdateSerializer`
    (the only place, besides staff creation, where privileged fields such as
    `role` may be modified). Access is guarded by `IsTechnicalAdmin`.
    """
    permission_classes = [IsTechnicalAdmin]
    queryset = User.objects.all()

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return UserSerializer
        return AdminUserUpdateSerializer

    def perform_update(self, serializer):
        target = serializer.instance
        old_role = target.role
        old_status = target.account_status
        old_jurisdiction = target.jurisdiction_id
        old_department = target.department_id

        user = serializer.save()

        # Keep Django's `is_active` in sync with the application status so an
        # account suspended in the portal can never authenticate again.
        if user.account_status != AccountStatus.ACTIVE and user.is_active:
            user.is_active = False
            user.save(update_fields=['is_active'])
        elif user.account_status == AccountStatus.ACTIVE and not user.is_active:
            user.is_active = True
            user.save(update_fields=['is_active'])

        if old_role != user.role:
            log_audit(
                AuditLog.Action.ROLE_CHANGED,
                actor=self.request.user, target=user,
                detail=f"{old_role} -> {user.role}", request=self.request,
            )
        if old_status != user.account_status:
            action = (AuditLog.Action.ACCOUNT_REACTIVATED
                      if user.account_status == AccountStatus.ACTIVE
                      else AuditLog.Action.ACCOUNT_SUSPENDED)
            log_audit(action, actor=self.request.user, target=user,
                      detail=f"{old_status} -> {user.account_status}",
                      request=self.request)
        if old_jurisdiction != user.jurisdiction_id or old_department != user.department_id:
            log_audit(
                AuditLog.Action.PERMISSION_CHANGED,
                actor=self.request.user, target=user,
                detail=f"department {old_department}->{user.department_id}, "
                       f"jurisdiction {old_jurisdiction}->{user.jurisdiction_id}",
                request=self.request,
            )

    def perform_destroy(self, instance):
        log_audit(
            AuditLog.Action.ACCOUNT_DISABLED,
            actor=self.request.user, target=instance,
            detail=f"Account deleted/disabled: {instance.username}",
            request=self.request,
        )
        # Soft-delete style: deactivate rather than hard-delete to preserve
        # complaint foreign keys and audit integrity.
        instance.is_active = False
        instance.account_status = AccountStatus.DISABLED
        instance.save(update_fields=['is_active', 'account_status'])


class UserAccountActionView(APIView):
    """Targeted lifecycle actions for the Technical Administrator.

    POST /api/accounts/users/<id>/action/  {action: suspend|activate|reset_password|force_password_change}
    """
    permission_classes = [IsTechnicalAdmin]

    def post(self, request, pk):
        try:
            target = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        action = request.data.get('action')

        # Guard: an admin must not lock themselves out.
        if target.pk == request.user.pk and action in (
            'suspend', 'disable', 'reset_password', 'delete'
        ):
            return Response(
                {'error': 'You cannot suspend, disable, reset or delete your own account.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if action == 'suspend':
            target.account_status = AccountStatus.SUSPENDED
            target.is_active = False
            target.save(update_fields=['account_status', 'is_active'])
            log_audit(AuditLog.Action.ACCOUNT_SUSPENDED, actor=request.user,
                      target=target, detail='Suspended via admin action',
                      request=request)
            return Response(UserSerializer(target).data)

        if action in ('activate', 'reactivate'):
            if target.role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM) and User.objects.filter(
                    role=target.role, account_status=AccountStatus.ACTIVE).exclude(pk=target.pk).exists():
                return Response({'error': 'This office already has an active holder.'},
                                status=status.HTTP_400_BAD_REQUEST)
            target.account_status = AccountStatus.ACTIVE
            target.is_active = True
            target.save(update_fields=['account_status', 'is_active'])
            log_audit(AuditLog.Action.ACCOUNT_REACTIVATED, actor=request.user,
                      target=target, detail='Reactivated via admin action',
                      request=request)
            return Response(UserSerializer(target).data)

        if action == 'disable':
            target.account_status = AccountStatus.DISABLED
            target.is_active = False
            target.save(update_fields=['account_status', 'is_active'])
            log_audit(AuditLog.Action.ACCOUNT_DISABLED, actor=request.user,
                      target=target, detail='Disabled via admin action',
                      request=request)
            return Response(UserSerializer(target).data)

        if action == 'reset_password':
            from django.contrib.auth.password_validation import validate_password
            from django.core.exceptions import ValidationError as DjangoValidationError
            new_password = request.data.get('new_password')
            if not new_password:
                return Response({'error': 'new_password is required.'},
                                status=status.HTTP_400_BAD_REQUEST)
            try:
                validate_password(new_password, user=target)
            except DjangoValidationError as exc:
                return Response({'error': ' '.join(exc.messages)},
                                status=status.HTTP_400_BAD_REQUEST)
            target.set_password(new_password)
            target.must_change_password = True
            target.save(update_fields=['password', 'must_change_password'])
            log_audit(AuditLog.Action.PASSWORD_RESET, actor=request.user,
                      target=target, detail='Password reset by administrator',
                      request=request)
            return Response({'status': 'Password reset. User must change it at next login.'})

        if action == 'force_password_change':
            target.must_change_password = True
            target.save(update_fields=['must_change_password'])
            log_audit(AuditLog.Action.PASSWORD_FORCED_CHANGE, actor=request.user,
                      target=target, detail='Forced password change flagged',
                      request=request)
            return Response(UserSerializer(target).data)

        return Response({'error': f'Unknown action: {action}'},
                        status=status.HTTP_400_BAD_REQUEST)


class AuditLogListView(generics.ListAPIView):
    """Technical Administrator audit trail viewer (read-only)."""
    permission_classes = [IsTechnicalAdmin]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.all().order_by('-created_at')

    def get_queryset(self):
        qs = AuditLog.objects.all().order_by('-created_at')
        action = self.request.query_params.get('action')
        if action:
            qs = qs.filter(action=action)
        target = self.request.query_params.get('target')
        if target:
            qs = qs.filter(target_username__icontains=target)
        return qs[:500]


class AccountInventoryExportView(APIView):
    """Export the authorized account inventory as CSV (Technical Admin only).

    Contains NO passwords — only account metadata. The credential report is a
    separate, local, demo-only artefact produced by the seeding command.
    """
    permission_classes = [IsTechnicalAdmin]

    def get(self, request):
        log_audit(AuditLog.Action.EXPORT, actor=request.user,
                  detail='Account inventory exported', request=request)
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="civiclink_account_inventory.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'username', 'email', 'first_name', 'last_name', 'role',
            'designation', 'department', 'jurisdiction', 'reports_to',
            'account_status', 'is_active', 'is_demo', 'last_login', 'created_at',
        ])
        qs = User.objects.select_related(
            'department', 'jurisdiction', 'reports_to'
        ).order_by('role', 'username')
        for u in qs.iterator():
            writer.writerow([
                u.username, u.email, u.first_name, u.last_name, u.role,
                u.designation,
                u.department.name if u.department else '',
                u.jurisdiction.scope_label if u.jurisdiction else '',
                u.reports_to.username if u.reports_to else '',
                u.account_status, u.is_active, u.is_demo,
                u.last_login.isoformat() if u.last_login else '',
                u.created_at.isoformat() if u.created_at else '',
            ])
        return response


class GovernanceOverviewView(APIView):
    """Technical Administrator application-health + governance overview.

    Real database values only. Shows account counts by role, complaint health,
    and recent privileged activity.
    """
    permission_classes = [IsTechnicalAdmin]

    def get(self, request):
        from complaints.models import Complaint, ComplaintStatus
        from departments.models import Department

        total_complaints = Complaint.objects.count()
        resolved = Complaint.objects.filter(
            status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]
        ).count()
        breached = Complaint.objects.filter(is_sla_breached=True).count()
        escalated = Complaint.objects.filter(status=ComplaintStatus.ESCALATED).count()

        accounts_by_role = {
            row['role']: row['count']
            for row in User.objects.values('role').annotate(count=Count('id'))
        }
        status_counts = {
            row['account_status']: row['count']
            for row in User.objects.values('account_status').annotate(count=Count('id'))
        }

        recent_audit = AuditLogSerializer(
            AuditLog.objects.all()[:15], many=True
        ).data

        return Response({
            'accounts': {
                'total': User.objects.count(),
                'active': User.objects.filter(account_status=AccountStatus.ACTIVE).count(),
                'suspended': User.objects.filter(account_status=AccountStatus.SUSPENDED).count(),
                'disabled': User.objects.filter(account_status=AccountStatus.DISABLED).count(),
                'by_role': accounts_by_role,
                'by_status': status_counts,
                'demo_accounts': User.objects.filter(is_demo=True).count(),
            },
            'complaints': {
                'total': total_complaints,
                'resolved': resolved,
                'sla_breached': breached,
                'escalated': escalated,
                'resolution_rate': round((resolved / total_complaints * 100), 1) if total_complaints else 0.0,
            },
            'departments': Department.objects.filter(is_active=True).count(),
            'recent_audit': recent_audit,
        })


class StaffMembersView(APIView):
    permission_classes = [IsOfficer]

    def get(self, request):
        department_id = request.query_params.get('department')
        role = request.query_params.get('role')

        users = User.objects.filter(is_active=True).order_by('first_name')
        me = request.user
        if me.role in (UserRole.OFFICER, UserRole.DEPT_HEAD) and not me.is_superuser:
            users = users.filter(department_id=me.department_id)
            if me.jurisdiction_id:
                users = users.filter(jurisdiction__district=me.jurisdiction.district)
        if department_id:
            users = users.filter(department_id=department_id)
        if role:
            users = users.filter(role=role)
        else:
            users = users.filter(role__in=['OFFICER', 'FIELD_EMPLOYEE'])

        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)
