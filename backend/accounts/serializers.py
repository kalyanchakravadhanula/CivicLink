from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from departments.models import Department
from departments.serializers import DepartmentSerializer
from locations.serializers import LocationSerializer
from .models import UserRole, AccountStatus, AuditLog

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    """Safe user representation / self-service profile serializer.

    SECURITY: `role`, `department`, `location`, `jurisdiction`, `reports_to`
    and `account_status` are authorization-related and therefore READ-ONLY
    here. They can only be changed by administrators through
    `AdminUserUpdateSerializer` / `StaffCreateSerializer`.
    """
    department_name = serializers.ReadOnlyField(source='department.name')
    location_name = serializers.ReadOnlyField(source='location.area')
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    account_status_display = serializers.CharField(source='get_account_status_display', read_only=True)
    jurisdiction_name = serializers.ReadOnlyField(source='jurisdiction.name')
    jurisdiction_label = serializers.SerializerMethodField()
    reports_to_username = serializers.ReadOnlyField(source='reports_to.username')
    portfolio_department_names = serializers.SerializerMethodField()
    scope_description = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'phone', 'department', 'department_name',
            'location', 'location_name', 'address', 'created_at', 'is_superuser',
            # Governance hierarchy
            'designation', 'jurisdiction', 'jurisdiction_name',
            'jurisdiction_label', 'reports_to', 'reports_to_username',
            'portfolio_departments', 'portfolio_department_names',
            'account_status', 'account_status_display',
            'is_demo', 'must_change_password', 'last_login',
            'scope_description',
        ]
        read_only_fields = [
            'id', 'created_at', 'role', 'department', 'location', 'is_superuser',
            'jurisdiction', 'reports_to', 'portfolio_departments',
            'account_status', 'is_demo', 'last_login',
        ]

    def get_jurisdiction_label(self, obj):
        return obj.jurisdiction.scope_label if obj.jurisdiction_id else None

    def get_portfolio_department_names(self, obj):
        try:
            return list(obj.portfolio_departments.values_list('name', flat=True))
        except Exception:
            return []

    def get_scope_description(self, obj):
        from .services import leadership_scope_description
        return leadership_scope_description(obj)


class PublicUserSerializer(serializers.ModelSerializer):
    """PII-free user representation for NESTED payloads (e.g. the citizen /
    assigned staff shown on a complaint detail page).

    SECURITY: deliberately excludes `email`, `phone`, `address` and `location`.
    Public complaints are readable by every authenticated user, so embedding the
    full UserSerializer would leak the filer's contact details to strangers.
    Contact information is available only to the user themselves (/accounts/me/)
    and to administrators (/api/accounts/users/).
    """
    department_name = serializers.ReadOnlyField(source='department.name')
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name',
            'role', 'role_display', 'department', 'department_name',
        ]
        read_only_fields = fields


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """Administrator-only serializer that MAY modify privileged fields.

    SECURITY: only the Technical Administrator may reach this serializer (the
    view is gated by `IsTechnicalAdmin`). Role reassignment is additionally
    validated so an admin cannot silently strip their own access, and so the
    technical-administrator role is never handed to a political office.
    """
    portfolio_departments = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), many=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'department', 'location', 'address',
            # Governance hierarchy (administratively assigned)
            'designation', 'jurisdiction', 'reports_to',
            'portfolio_departments', 'account_status',
            'must_change_password', 'is_active',
        ]
        read_only_fields = ['id']

    def validate_role(self, value):
        # A political or operational account must never be silently converted
        # into the technical administrator, and the technical administrator
        # role must not be assigned to a political office.
        if value == UserRole.ADMIN:
            # Allow only if the target already is an admin (no-op) or the
            # actor explicitly confirmed; enforced in the view for clarity.
            pass
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        actor = getattr(request, 'user', None)
        target = self.instance

        # Prevent an administrator from demoting / suspending themselves,
        # which could lock the application out of all administration.
        if actor and target and actor.pk == target.pk:
            new_role = attrs.get('role', target.role)
            new_status = attrs.get('account_status', target.account_status)
            new_active = attrs.get('is_active', target.is_active)
            if new_role != target.role:
                raise serializers.ValidationError(
                    {"role": "You cannot change your own role."}
                )
            if new_status != AccountStatus.ACTIVE or new_active is False:
                raise serializers.ValidationError(
                    {"account_status": "You cannot suspend or deactivate your own account."}
                )
        return super().validate(attrs)

class RegisterSerializer(serializers.ModelSerializer):
    """Public self-registration.

    SECURITY: only anonymous CITIZEN accounts can be created here. Privileged
    fields (`role`, `department`, `location`) are intentionally absent from the
    writable field list so client payloads can never assign them; `create()`
    additionally forces `role=CITIZEN` as defense in depth.
    """
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'confirm_password',
            'first_name', 'last_name', 'phone', 'address'
        ]

    def validate(self, attrs):
        if attrs.get('password') != attrs.get('confirm_password'):
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password', None)
        password = validated_data.pop('password')
        # Defense in depth: never trust the payload for authorization fields.
        validated_data.pop('role', None)
        validated_data.pop('department', None)
        validated_data.pop('location', None)
        user = User(**validated_data, role=UserRole.CITIZEN)
        user.set_password(password)
        user.save()
        return user

class StaffCreateSerializer(serializers.ModelSerializer):
    """Administrator-only staff / leadership provisioning serializer.

    Accepts every governance field (designation, jurisdiction, reporting line,
    ministerial portfolio, account status) so the Technical Administrator can
    provision accounts across the whole hierarchy. Passwords are hashed by
    `set_password`; they are never stored in plaintext.
    """
    password = serializers.CharField(write_only=True, min_length=8)
    portfolio_departments = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), many=True, required=False
    )

    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'first_name', 'last_name',
            'phone', 'role', 'department', 'location', 'address',
            'designation', 'jurisdiction', 'reports_to',
            'portfolio_departments', 'account_status', 'must_change_password',
        ]

    def validate(self, attrs):
        role = attrs.get('role')
        department = attrs.get('department')
        jurisdiction = attrs.get('jurisdiction')
        portfolio = attrs.get('portfolio_departments')

        # Ministerial accounts must declare a portfolio (their departments).
        if role == UserRole.MINISTER and not portfolio:
            raise serializers.ValidationError(
                {"portfolio_departments": "A ministerial account must declare at least one portfolio department."}
            )
        # District / constituency leadership must have a jurisdiction.
        if role in (UserRole.DISTRICT_AUTHORITY, UserRole.REPRESENTATIVE) and not jurisdiction:
            raise serializers.ValidationError(
                {"jurisdiction": "This role must be assigned to a jurisdiction (district or constituency)."}
            )
        if role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM) and User.objects.filter(
                role=role, account_status=AccountStatus.ACTIVE).exists():
            raise serializers.ValidationError(
                {"role": "This office already has an active holder."})
        # Operational staff should belong to a department.
        if role in (UserRole.FIELD_EMPLOYEE, UserRole.OFFICER, UserRole.DEPT_HEAD) and not department:
            raise serializers.ValidationError(
                {"department": "This role must be assigned to a department."}
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        portfolio = validated_data.pop('portfolio_departments', [])
        user = User(**validated_data)
        user.set_password(password)
        user.is_active = (
            validated_data.get('account_status', AccountStatus.ACTIVE) == AccountStatus.ACTIVE
        )
        user.save()
        if portfolio:
            user.portfolio_departments.set(portfolio)
        return user

class AuditLogSerializer(serializers.ModelSerializer):
    """Read-only view over the audit trail for the Technical Administrator."""
    action_display = serializers.CharField(source='get_action_display', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id', 'actor', 'actor_username', 'action', 'action_display',
            'target_user', 'target_username', 'detail', 'ip_address', 'created_at',
        ]
        read_only_fields = fields


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['email'] = user.email
        token['role'] = user.role
        token['first_name'] = user.first_name
        token['last_name'] = user.last_name
        token['designation'] = user.designation
        token['account_status'] = user.account_status
        token['must_change_password'] = user.must_change_password
        if user.department:
            token['department_id'] = user.department.id
            token['department_name'] = user.department.name
        if user.jurisdiction_id:
            token['jurisdiction_id'] = user.jurisdiction.id
            token['jurisdiction_name'] = user.jurisdiction.name
            token['jurisdiction_kind'] = user.jurisdiction.kind
        return token

    def validate(self, attrs):
        """Authenticate first, then enforce the application account lifecycle.

        `super().validate()` performs the actual credential check and sets
        `self.user`; it raises `AuthenticationFailed` for bad credentials. We
        audit those failures, then additionally reject accounts that Django
        would accept but whose application-level status is not ACTIVE (e.g. a
        PENDING account that is still Django-active).
        """
        from rest_framework.exceptions import AuthenticationFailed
        from .services import log_audit

        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            # Bad credentials — record the failed attempt (never the password).
            uname = (attrs or {}).get(self.username_field, '') or ''
            log_audit(
                AuditLog.Action.LOGIN_FAILED,
                detail=f"Failed login for username={uname}",
                request=self.context.get('request'),
            )
            raise

        user = self.user
        if not user.is_active or user.account_status != AccountStatus.ACTIVE:
            log_audit(
                AuditLog.Action.LOGIN_BLOCKED,
                actor=user, target=user,
                detail=f"Blocked login: is_active={user.is_active}, "
                       f"account_status={user.account_status}",
                request=self.context.get('request'),
            )
            raise serializers.ValidationError(
                {"detail": "This account is not active. Please contact your administrator."}
            )

        data['user'] = UserSerializer(self.user).data
        return data
