from rest_framework import permissions
from .models import UserRole, READ_ORIENTED_LEADERSHIP_ROLES

class IsCitizen(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.CITIZEN)

class IsOfficer(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role in [UserRole.OFFICER, UserRole.DEPT_HEAD] or request.user.is_superuser or request.user.role == UserRole.ADMIN)
        )

class IsDeptHead(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role == UserRole.DEPT_HEAD or request.user.is_superuser or request.user.role == UserRole.ADMIN)
        )

class IsFieldEmployee(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role in [UserRole.FIELD_EMPLOYEE, UserRole.OFFICER, UserRole.DEPT_HEAD] or request.user.is_superuser)
        )

class IsAuthority(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role == UserRole.AUTHORITY or request.user.is_superuser or request.user.role == UserRole.ADMIN)
        )

class IsAdminUserRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role == UserRole.ADMIN or request.user.is_superuser)
        )


# --- Governance hierarchy permissions -------------------------------------

class IsTechnicalAdmin(permissions.BasePermission):
    """Technical Administrator: application administration + monitoring.

    Distinct from governmental authority. Grants account management and
    application-wide monitoring only — not real-world governmental power.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.is_technical_admin()
        )


class IsDistrictAuthority(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in (UserRole.DISTRICT_AUTHORITY, UserRole.HIGHER_AUTHORITY)
        ) or bool(request.user and request.user.is_authenticated and request.user.is_technical_admin())


class IsRepresentative(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role == UserRole.REPRESENTATIVE
        ) or bool(request.user and request.user.is_authenticated and request.user.is_technical_admin())


class IsMinister(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role == UserRole.MINISTER
        ) or bool(request.user and request.user.is_authenticated and request.user.is_technical_admin())


class IsChiefMinister(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role == UserRole.CHIEF_MINISTER
        ) or bool(request.user and request.user.is_authenticated and request.user.is_technical_admin())


class IsReadOrientedLeadership(permissions.BasePermission):
    """District/Higher Authority, Representative, Minister, Chief Minister.

    These roles get dashboards and scoped analytics. They are READ-ORIENTED by
    default and do not gain operational mutation rights through this class.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and (request.user.role in READ_ORIENTED_LEADERSHIP_ROLES
                 or request.user.is_technical_admin())
        )


def is_account_admin(user):
    """True for the Technical Administrator (application account management)."""
    return bool(user and user.is_authenticated and user.is_technical_admin())

class IsOwnerOrStaff(permissions.BasePermission):
    """Object-level permission for complaints (IDOR protection).

    Rules (verified against the role model):
    - Superuser / ADMIN: full object access (application administration).
    - AUTHORITY: full object access within the existing municipal scope.
    - CITIZEN: only complaints they submitted.
    - OFFICER / DEPT_HEAD: only complaints of their own department (or with no
      department yet, for triage), complaints assigned to them, or complaints
      they submitted. No cross-department object access.
    - FIELD_EMPLOYEE: only tasks assigned to them (or complaints they submitted).
    - READ-ORIENTED LEADERSHIP (District/Higher Authority, Representative,
      Minister, Chief Minister): SAFE methods only, and only within their
      configured jurisdiction / portfolio. They can never mutate operational
      complaint records.
    """

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if user.is_superuser or user.role == UserRole.ADMIN:
            return True

        if user.role == UserRole.AUTHORITY:
            return self._in_leadership_scope(user, obj)

        if getattr(obj, 'citizen_id', None) == user.id:
            return True

        # Public complaints are READABLE by any authenticated user (civic
        # participation model: public feed, upvotes, detail view). Mutation
        # still requires ownership or a staff scope below.
        if request.method in permissions.SAFE_METHODS and getattr(obj, 'is_public', False):
            return True

        if user.role in (UserRole.OFFICER, UserRole.DEPT_HEAD):
            if getattr(obj, 'assigned_officer_id', None) == user.id:
                return True
            from .services import staff_scope_q
            from complaints.models import Complaint
            q = staff_scope_q(user)
            return q is not None and Complaint.objects.filter(q, pk=obj.pk).exists()

        if user.role == UserRole.FIELD_EMPLOYEE:
            return getattr(obj, 'assigned_field_employee_id', None) == user.id

        # Read-oriented leadership: view-only, jurisdiction/portfolio scoped.
        if user.is_read_oriented_leadership():
            if request.method not in permissions.SAFE_METHODS:
                return False
            return self._in_leadership_scope(user, obj)

        return False

    @staticmethod
    def _in_leadership_scope(user, obj):
        """Whether a leadership account's jurisdiction covers this complaint."""
        from .services import scope_q_for_jurisdiction

        if user.role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM):
            return True  # statewide read

        if user.role == UserRole.MINISTER:
            if not user.portfolio_departments.exists():
                return False
            return bool(
                obj.department_id
                and user.portfolio_departments.filter(id=obj.department_id).exists()
            )

        # District / Higher Authority / Representative — jurisdiction scoped.
        q = scope_q_for_jurisdiction(user.jurisdiction)
        if q is None:
            return user.role == UserRole.HIGHER_AUTHORITY
        from complaints.models import Complaint
        return Complaint.objects.filter(q, pk=obj.pk).exists()


class IsOversight(permissions.BasePermission):
    """Anyone with an oversight dashboard: elected and administrative
    leadership, municipal commissioners and the technical administrator.
    The data each one receives is scoped separately."""
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (
            u.role in READ_ORIENTED_LEADERSHIP_ROLES
            or u.role == UserRole.AUTHORITY or u.is_technical_admin()))
