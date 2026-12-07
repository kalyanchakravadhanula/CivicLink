from django.utils import timezone
from datetime import timedelta
from .models import Complaint, ComplaintTimeline, ComplaintStatus, ComplaintPriority
from notifications.services import create_notification
from realtime.consumers import send_realtime_complaint_update

def calculate_sla_deadline(complaint):
    """Calculates SLA deadline based on priority or department default"""
    base_hours = 48
    if complaint.department and complaint.department.default_sla_hours:
        base_hours = complaint.department.default_sla_hours

    # Adjust based on priority
    if complaint.priority == ComplaintPriority.CRITICAL:
        hours = min(12, base_hours // 2)
    elif complaint.priority == ComplaintPriority.HIGH:
        hours = min(24, base_hours)
    elif complaint.priority == ComplaintPriority.MEDIUM:
        hours = base_hours
    else: # LOW
        hours = base_hours * 2

    return timezone.now() + timedelta(hours=hours)

class InvalidTransitionError(Exception):
    """Raised when a requested status change violates the complaint state machine."""


# Valid complaint lifecycle transitions (single source of truth).
# SUBMITTED → AI_ANALYZED → ASSIGNED → IN_PROGRESS → FIELD_WORK → RESOLVED
#   → CITIZEN_FEEDBACK → CLOSED, with REJECTED / ESCALATED / REOPENED branches.
VALID_TRANSITIONS = {
    ComplaintStatus.SUBMITTED: [ComplaintStatus.AI_ANALYZED, ComplaintStatus.ASSIGNED, ComplaintStatus.REJECTED],
    ComplaintStatus.AI_ANALYZED: [ComplaintStatus.ASSIGNED, ComplaintStatus.FIELD_WORK, ComplaintStatus.REJECTED],
    ComplaintStatus.ASSIGNED: [ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK, ComplaintStatus.REJECTED, ComplaintStatus.ESCALATED],
    ComplaintStatus.IN_PROGRESS: [ComplaintStatus.FIELD_WORK, ComplaintStatus.RESOLVED, ComplaintStatus.ESCALATED, ComplaintStatus.REJECTED],
    ComplaintStatus.FIELD_WORK: [ComplaintStatus.RESOLVED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.ESCALATED],
    ComplaintStatus.RESOLVED: [ComplaintStatus.CITIZEN_FEEDBACK, ComplaintStatus.CLOSED, ComplaintStatus.REOPENED],
    ComplaintStatus.CITIZEN_FEEDBACK: [ComplaintStatus.CLOSED, ComplaintStatus.REOPENED],
    ComplaintStatus.CLOSED: [ComplaintStatus.REOPENED],
    ComplaintStatus.REJECTED: [ComplaintStatus.REOPENED],
    ComplaintStatus.ESCALATED: [ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK, ComplaintStatus.RESOLVED],
    ComplaintStatus.REOPENED: [ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK, ComplaintStatus.REJECTED],
}


def transition_complaint_status(complaint, new_status, actor, remarks):
    """
    Executes a VALID status transition, appends a timeline entry,
    calculates resolution data, sends notifications & WebSocket updates.

    Raises InvalidTransitionError when `new_status` is not a legal successor of
    the complaint's current status (the state machine is now enforced).
    """
    old_status = complaint.status

    if new_status == old_status:
        raise InvalidTransitionError(
            f"Complaint is already in status {old_status}."
        )
    allowed = VALID_TRANSITIONS.get(old_status, [])
    if new_status not in allowed:
        raise InvalidTransitionError(
            f"Invalid transition {old_status} → {new_status}. "
            f"Allowed from {old_status}: {', '.join(allowed) or 'none'}."
        )

    complaint.status = new_status
    if new_status == ComplaintStatus.REOPENED:
        # The citizen must be able to rate the next resolution too.
        from feedback.models import ComplaintFeedback
        ComplaintFeedback.objects.filter(complaint_id=complaint.pk).delete()
        complaint.__dict__.pop('feedback', None)
        complaint.resolution_date = None
        complaint.resolution_summary = ''
        complaint.sla_deadline = calculate_sla_deadline(complaint)
        complaint.is_sla_breached = False
    if new_status == ComplaintStatus.RESOLVED:
        complaint.resolution_date = timezone.now()
        complaint.resolution_summary = remarks
    complaint.save()

    # Record timeline
    ComplaintTimeline.objects.create(
        complaint=complaint,
        status_from=old_status,
        status_to=new_status,
        actor=actor,
        remarks=remarks
    )

    # Trigger notifications
    title = f"Complaint Status Updated: {complaint.ticket_number}"
    msg = f"Your complaint '{complaint.title}' status has changed from {old_status} to {new_status}."
    create_notification(complaint.citizen, title, msg, 'STATUS_UPDATE', complaint.id)

    if complaint.assigned_officer:
        create_notification(complaint.assigned_officer, title, f"Ticket {complaint.ticket_number} changed to {new_status}.", 'STATUS_UPDATE', complaint.id)

    if complaint.assigned_field_employee:
        create_notification(complaint.assigned_field_employee, title, f"Task {complaint.ticket_number} status: {new_status}.", 'STATUS_UPDATE', complaint.id)

    # Real-time WebSocket broadcast
    send_realtime_complaint_update(complaint.id, {
        'ticket_number': complaint.ticket_number,
        'old_status': old_status,
        'new_status': new_status,
        'actor': actor.username if actor else 'System',
        'remarks': remarks,
        'updated_at': str(complaint.updated_at)
    })

    return complaint
