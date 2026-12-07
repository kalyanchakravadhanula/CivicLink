"""Audit logging + jurisdiction scoping helpers.

Single source of truth for:
- writing `AuditLog` rows for privileged operations, and
- restricting complaint visibility to a leadership account's jurisdiction.
"""
from django.db.models import Q

from locations.models import Jurisdiction, JurisdictionKind
from .models import AuditLog, UserRole


def client_ip(request):
    """Best-effort client IP (behind a proxy this is the proxy address)."""
    if request is None:
        return ''
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '') or ''


def log_audit(action, *, actor=None, target=None, detail='', request=None):
    """Create an AuditLog row. Never raises — auditing must not break requests."""
    try:
        return AuditLog.objects.create(
            actor=actor if (actor and actor.is_authenticated) else None,
            actor_username=getattr(actor, 'username', '') or ('system' if actor is None else ''),
            action=action,
            target_user=target if (target and target.is_authenticated) else None,
            target_username=getattr(target, 'username', '') or '',
            detail=(detail or '')[:4000],
            ip_address=client_ip(request),
        )
    except Exception:
        # Auditing is best-effort; swallow to avoid cascading request failures.
        return None


def scope_q_for_jurisdiction(jurisdiction):
    """Build a Q filtering complaints to a jurisdiction's geographic scope.

    Complaints carry scope through `location.jurisdiction`, whose denormalised
    `district` / `constituency` / `municipality` fields make this a simple
    indexed filter.

    Returns None when the jurisdiction is statewide (no restriction) or unset.
    """
    if jurisdiction is None:
        return None

    kind = jurisdiction.kind
    if kind in (JurisdictionKind.STATE, JurisdictionKind.METROPOLITAN):
        # Statewide / metropolitan planning scope: no geographic restriction.
        return None

    q = Q(location__jurisdiction=jurisdiction)

    # Also include any child jurisdictions (e.g. a district sees its
    # constituencies and municipalities).
    children = jurisdiction.children.filter(is_active=True)
    if children.exists():
        q |= Q(location__jurisdiction__in=children)

    # Denormalised fallback for locations not linked to a jurisdiction record
    # but carrying matching scope keys.
    if kind == JurisdictionKind.DISTRICT and jurisdiction.district:
        q |= Q(location__jurisdiction__district=jurisdiction.district)
    elif kind == JurisdictionKind.CONSTITUENCY and jurisdiction.constituency:
        q |= Q(location__jurisdiction__constituency=jurisdiction.constituency)
    elif kind == JurisdictionKind.MUNICIPALITY and jurisdiction.municipality:
        q |= Q(location__jurisdiction__municipality=jurisdiction.municipality)
    elif kind == JurisdictionKind.ZONE and jurisdiction.name:
        # Municipal zones map onto the existing Location.zone text field.
        q |= Q(location__zone=jurisdiction.name)
    elif kind == JurisdictionKind.WARD and jurisdiction.name:
        q |= Q(location__ward=jurisdiction.name)

    return q


def scope_complaints_for(user, queryset):
    """Restrict `queryset` to what `user` may see, by role + jurisdiction.

    - Technical admins: no restriction (application monitoring scope).
    - CHIEF_MINISTER: statewide, no restriction (read-only enforced elsewhere).
    - MINISTER: scoped to their portfolio departments (if any declared).
    - DISTRICT / HIGHER AUTHORITY and REPRESENTATIVE: jurisdiction-scoped.
    - Everyone else: unchanged (caller decides operational scoping).
    """
    from complaints.models import Complaint  # local import to avoid cycles

    if user is None or not user.is_authenticated:
        return queryset.none()

    role = user.role

    if role == UserRole.ADMIN or user.is_superuser:
        return queryset

    if role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM):
        return queryset

    # Municipal commissioner: limited to the district they are posted to.
    if role == UserRole.AUTHORITY:
        q = scope_q_for_jurisdiction(user.jurisdiction)
        return queryset if q is None else queryset.filter(q).distinct()

    if role == UserRole.MINISTER:
        # Portfolio-scoped: only departments the minister is responsible for.
        dept_ids = list(user.portfolio_departments.values_list('id', flat=True))
        if dept_ids:
            return queryset.filter(department_id__in=dept_ids)
        return queryset.none()

    if role in (UserRole.DISTRICT_AUTHORITY, UserRole.HIGHER_AUTHORITY,
                UserRole.REPRESENTATIVE):
        q = scope_q_for_jurisdiction(user.jurisdiction)
        if q is None:
            # No jurisdiction configured: a higher authority may be statewide,
            # but a district/representative must not silently see everything.
            if role == UserRole.HIGHER_AUTHORITY:
                return queryset
            return queryset.none()
        return queryset.filter(q).distinct()

    return queryset


def leadership_scope_description(user):
    """Human-readable description of a leadership account's data scope."""
    if user is None:
        return ''
    if user.is_technical_admin():
        return 'Application-wide (technical administration)'
    if user.role in (UserRole.CHIEF_MINISTER, UserRole.DEPUTY_CM):
        return 'Statewide overview'
    if user.role == UserRole.MINISTER:
        depts = list(user.portfolio_departments.values_list('name', flat=True))
        if depts:
            return 'Portfolio: ' + ', '.join(depts)
        return 'No portfolio configured'
    if user.jurisdiction_id:
        return user.jurisdiction.scope_label
    return 'No jurisdiction configured'


def staff_scope_q(user):
    """Complaints a department officer / head works on: own department, and
    (when the account is posted to a district) only that district."""
    if not user.department_id:
        return None
    q = Q(department=user.department_id) | Q(department__isnull=True)
    area = scope_q_for_jurisdiction(user.jurisdiction)
    if area is not None:
        q &= area
    return q


def staff_covers(staff, complaint):
    """True when `staff` belongs to the complaint's department and district."""
    from complaints.models import Complaint
    if complaint.department_id and staff.department_id != complaint.department_id:
        return False
    area = scope_q_for_jurisdiction(staff.jurisdiction)
    if area is None or not complaint.location_id:
        return True
    return Complaint.objects.filter(area, pk=complaint.pk).exists()
