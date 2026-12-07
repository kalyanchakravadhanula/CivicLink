import time

from django.utils import timezone

from accounts.models import User, UserRole
from complaints.models import Complaint, ComplaintStatus, ComplaintTimeline
from notifications.services import create_notification

ACTIVE_STATUSES = [
    ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED, ComplaintStatus.ASSIGNED,
    ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK,
    ComplaintStatus.ESCALATED, ComplaintStatus.REOPENED,
]
CHECK_EVERY_SECONDS = 20
_last_run = 0.0


def run_overdue_check(force=False):
    """Run the overdue scan at most once every few seconds.

    Called whenever a dashboard or complaint list is loaded, so a local demo
    needs no separate scheduler.
    """
    global _last_run
    if not force and time.monotonic() - _last_run < CHECK_EVERY_SECONDS:
        return 0
    _last_run = time.monotonic()
    return update_sla_breach_statuses()


def _escalation_recipients(complaint):
    people = [complaint.assigned_officer, complaint.assigned_field_employee]
    district = (complaint.location.jurisdiction.district
                if complaint.location_id and complaint.location.jurisdiction_id else '')
    if district:
        local = User.objects.filter(jurisdiction__district=district, is_active=True)
        people += list(local.filter(role=UserRole.DEPT_HEAD, department=complaint.department_id))
        people += list(local.filter(role__in=[UserRole.AUTHORITY, UserRole.DISTRICT_AUTHORITY]))
    if complaint.department_id:
        people += list(User.objects.filter(
            role=UserRole.MINISTER, portfolio_departments=complaint.department_id))
    return {p.id: p for p in people if p}.values()


def update_sla_breach_statuses():
    """Flag every open complaint whose deadline has passed and alert the chain."""
    overdue = Complaint.objects.filter(
        status__in=ACTIVE_STATUSES, sla_deadline__lt=timezone.now(), is_sla_breached=False
    ).select_related('location__jurisdiction', 'assigned_officer', 'assigned_field_employee')

    count = 0
    for c in overdue:
        c.is_sla_breached = True
        c.save(update_fields=['is_sla_breached', 'updated_at'])
        ComplaintTimeline.objects.create(
            complaint=c, status_from=c.status, status_to=c.status, actor=None,
            remarks='Deadline missed. Escalated to department head and district authorities.')
        for person in _escalation_recipients(c):
            create_notification(
                person, f'Overdue: {c.ticket_number}',
                f"Complaint '{c.title}' has missed its resolution deadline.",
                'SLA_BREACH', c.id)
        count += 1
    return count
