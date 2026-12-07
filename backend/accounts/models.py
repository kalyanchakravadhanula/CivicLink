from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings


class UserRole(models.TextChoices):
    """Application permission hierarchy (NOT a claim of real-world legal powers).

    Level A — operational workforce and officers
    Level B — department heads and civic authorities
    Level C — municipal leadership (represented via AUTHORITY + designations)
    Level D — district / constituency representatives
    Level E — ministerial portfolios
    Level F — Chief Minister (statewide, read-oriented)
    Technical administration is the dedicated ADMIN role.
    """
    # Level A — operational
    CITIZEN = 'CITIZEN', 'Citizen'
    FIELD_EMPLOYEE = 'FIELD_EMPLOYEE', 'Field Employee'
    OFFICER = 'OFFICER', 'Municipal Officer'
    # Level B — departmental / civic leadership
    DEPT_HEAD = 'DEPT_HEAD', 'Department Head'
    AUTHORITY = 'AUTHORITY', 'Municipal Authority'
    DISTRICT_AUTHORITY = 'DISTRICT_AUTHORITY', 'District Civic Authority'
    HIGHER_AUTHORITY = 'HIGHER_AUTHORITY', 'Higher Civic Authority'
    # Level D — elected representatives
    REPRESENTATIVE = 'REPRESENTATIVE', 'Constituency Representative'
    # Level E — ministerial portfolios
    MINISTER = 'MINISTER', 'Ministerial Portfolio'
    # Level F — statewide political leadership
    DEPUTY_CM = 'DEPUTY_CM', 'Deputy Chief Minister'
    CHIEF_MINISTER = 'CHIEF_MINISTER', 'Chief Minister'
    # Technical administration (application owner) — NOT a government office.
    ADMIN = 'ADMIN', 'Technical Administrator'


# Roles that are READ-ORIENTED leadership: they may view scoped analytics and
# complaint summaries but must NOT mutate operational complaint records, assign
# field workers, or override departmental decisions unless explicitly granted.
READ_ORIENTED_LEADERSHIP_ROLES = (
    UserRole.DISTRICT_AUTHORITY,
    UserRole.HIGHER_AUTHORITY,
    UserRole.REPRESENTATIVE,
    UserRole.MINISTER,
    UserRole.DEPUTY_CM,
    UserRole.CHIEF_MINISTER,
)

# Every role that participates in the governance hierarchy above citizens.
STAFF_ROLES = (
    UserRole.FIELD_EMPLOYEE, UserRole.OFFICER, UserRole.DEPT_HEAD,
    UserRole.AUTHORITY, UserRole.DISTRICT_AUTHORITY, UserRole.HIGHER_AUTHORITY,
    UserRole.REPRESENTATIVE, UserRole.MINISTER, UserRole.DEPUTY_CM,
    UserRole.CHIEF_MINISTER, UserRole.ADMIN,
)


class AccountStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    SUSPENDED = 'SUSPENDED', 'Suspended'
    DISABLED = 'DISABLED', 'Disabled'
    PENDING = 'PENDING', 'Pending Activation'


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CITIZEN
    )
    phone = models.CharField(max_length=20, blank=True, null=True)
    department = models.ForeignKey(
        'departments.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_members'
    )
    location = models.ForeignKey(
        'locations.Location',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users'
    )
    address = models.TextField(blank=True, null=True)

    # --- Governance hierarchy extensions -----------------------------------
    # Job title within the organisation (e.g. "Sanitation Supervisor",
    # "Municipal Commissioner", "Roads & Buildings Minister"). Kept separate
    # from `role` so the permission model stays small while designations vary.
    designation = models.CharField(max_length=150, blank=True, default='')
    # The jurisdiction this account governs (district / constituency /
    # municipality / state). Leadership visibility is scoped by this field.
    jurisdiction = models.ForeignKey(
        'locations.Jurisdiction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='office_holders'
    )
    # Reporting relationship (supervisor). Self-referential, cycle-safe via
    # null on delete.
    reports_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='direct_reports'
    )
    # Ministerial portfolios: which departments a minister oversees. A plain
    # (non-M2M) `department` remains for operational staff.
    portfolio_departments = models.ManyToManyField(
        'departments.Department',
        blank=True,
        related_name='ministerial_portfolio_holders'
    )
    # Lifecycle status enforced at authentication time (not just Django's
    # is_active, which is also honoured).
    account_status = models.CharField(
        max_length=20, choices=AccountStatus.choices, default=AccountStatus.ACTIVE
    )
    # True for every account created by the demo provisioning command so real
    # user records are never overwritten on reseed.
    is_demo = models.BooleanField(default=False)
    # Safe first-login password change flow.
    must_change_password = models.BooleanField(default=False)
    # Last login is on AbstractUser; recorded_at lets admin see provisioning.
    provisioned_at = models.DateTimeField(null=True, blank=True)
    provisioned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='provisioned_accounts'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_citizen(self):
        return self.role == UserRole.CITIZEN

    def is_field_employee(self):
        return self.role == UserRole.FIELD_EMPLOYEE

    def is_officer(self):
        return self.role in [UserRole.OFFICER, UserRole.DEPT_HEAD] or self.is_superuser

    def is_dept_head(self):
        return self.role == UserRole.DEPT_HEAD or self.is_superuser

    def is_authority(self):
        return self.role == UserRole.AUTHORITY or self.is_superuser

    def is_system_admin(self):
        return self.role == UserRole.ADMIN or self.is_superuser

    # --- Governance helpers ------------------------------------------------

    def is_technical_admin(self):
        """Application administrator (Technical Administrator role).

        Distinct from political / governmental authority: this role manages
        accounts and monitors the application. It does NOT imply real-world
        governmental power.
        """
        return self.role == UserRole.ADMIN or self.is_superuser

    def is_read_oriented_leadership(self):
        return self.role in READ_ORIENTED_LEADERSHIP_ROLES

    def is_governance_staff(self):
        return self.role in STAFF_ROLES

    def has_active_account(self):
        """Account must be ACTIVE and Django-active to authenticate."""
        return (
            self.is_active
            and self.account_status == AccountStatus.ACTIVE
        )

    def jurisdiction_label(self):
        if self.jurisdiction_id:
            return self.jurisdiction.scope_label
        return 'Statewide' if self.role == UserRole.CHIEF_MINISTER else '—'

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class AuditLog(models.Model):
    """Immutable record of privileged / security-relevant operations.

    Written for account provisioning, role and permission changes, suspension,
    password resets, and administrative access to sensitive citizen data.
    """

    class Action(models.TextChoices):
        ACCOUNT_CREATED = 'ACCOUNT_CREATED', 'Account Created'
        ACCOUNT_UPDATED = 'ACCOUNT_UPDATED', 'Account Updated'
        ACCOUNT_SUSPENDED = 'ACCOUNT_SUSPENDED', 'Account Suspended'
        ACCOUNT_REACTIVATED = 'ACCOUNT_REACTIVATED', 'Account Reactivated'
        ACCOUNT_DISABLED = 'ACCOUNT_DISABLED', 'Account Disabled'
        ROLE_CHANGED = 'ROLE_CHANGED', 'Role Changed'
        PERMISSION_CHANGED = 'PERMISSION_CHANGED', 'Permission / Jurisdiction Changed'
        PASSWORD_RESET = 'PASSWORD_RESET', 'Password Reset'
        PASSWORD_FORCED_CHANGE = 'PASSWORD_FORCED_CHANGE', 'Password Change Forced'
        LOGIN_FAILED = 'LOGIN_FAILED', 'Failed Login Attempt'
        LOGIN_BLOCKED = 'LOGIN_BLOCKED', 'Blocked Login (Inactive/Suspended)'
        SENSITIVE_ACCESS = 'SENSITIVE_ACCESS', 'Administrative Access to Sensitive Data'
        EXPORT = 'EXPORT', 'Data Export'
        SEED_RUN = 'SEED_RUN', 'Demo Account Seeding Run'

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='audit_actions'
    )
    actor_username = models.CharField(max_length=150, blank=True, default='')
    action = models.CharField(max_length=40, choices=Action.choices)
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='audit_events'
    )
    target_username = models.CharField(max_length=150, blank=True, default='')
    # Free-form context (old/new role, jurisdiction, etc.). Never store secrets.
    detail = models.TextField(blank=True, default='')
    ip_address = models.CharField(max_length=45, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['action']), models.Index(fields=['created_at'])]

    def __str__(self):
        return f"{self.action} by {self.actor_username or 'system'} -> {self.target_username or '-'}"
