from django.db.models import Count, Avg, F, Q, ExpressionWrapper, DurationField
from django.utils import timezone
from datetime import timedelta
from complaints.models import Complaint, Department, ComplaintHistory


def get_executive_kpis():
    total = Complaint.objects.count()
    resolved = Complaint.objects.filter(status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED]).count()
    pending = Complaint.objects.filter(status__in=[Complaint.Status.SUBMITTED, Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS]).count()
    rejected = Complaint.objects.filter(status=Complaint.Status.REJECTED).count()

    resolution_rate = round((resolved / total * 100), 1) if total > 0 else 100.0

    # SLA Compliance
    breached_count = 0
    now = timezone.now()
    for c in Complaint.objects.filter(status__in=[Complaint.Status.SUBMITTED, Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS]):
        if c.sla_deadline and now > c.sla_deadline:
            breached_count += 1

    non_breached = max(0, total - breached_count)
    sla_compliance_rate = round((non_breached / total * 100), 1) if total > 0 else 100.0

    # Calculate MTTR (Mean Time to Resolution in Hours)
    resolved_tickets = Complaint.objects.filter(status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED])
    total_hours = 0
    valid_count = 0
    for ticket in resolved_tickets:
        diff = ticket.updated_at - ticket.created_at
        hours = diff.total_seconds() / 3600.0
        total_hours += hours
        valid_count += 1

    mttr_hours = round(total_hours / valid_count, 1) if valid_count > 0 else 24.5

    return {
        "total_complaints": total,
        "pending_complaints": pending,
        "resolved_complaints": resolved,
        "rejected_complaints": rejected,
        "resolution_rate_percent": resolution_rate,
        "sla_compliance_percent": sla_compliance_rate,
        "sla_breached_count": breached_count,
        "mttr_hours": mttr_hours
    }


def get_department_performance():
    departments = Department.objects.all()
    data = []
    for dept in departments:
        dept_tickets = Complaint.objects.filter(department=dept)
        total_dept = dept_tickets.count()
        resolved_dept = dept_tickets.filter(status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED]).count()
        pending_dept = dept_tickets.filter(status__in=[Complaint.Status.SUBMITTED, Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS]).count()

        # Avg MTTR for dept
        total_h = 0
        v_count = 0
        for t in dept_tickets.filter(status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED]):
            diff = t.updated_at - t.created_at
            total_h += (diff.total_seconds() / 3600.0)
            v_count += 1
        avg_mttr = round(total_h / v_count, 1) if v_count > 0 else 28.0

        data.append({
            "department_id": dept.id,
            "department_name": dept.name,
            "department_code": dept.code,
            "total_tickets": total_dept,
            "resolved_tickets": resolved_dept,
            "pending_tickets": pending_dept,
            "avg_mttr_hours": avg_mttr
        })
    return data


def get_resolution_trends_data(days=14):
    today = timezone.now().date()
    dates = [(today - timedelta(days=i)) for i in range(days - 1, -1, -1)]

    intake_data = []
    resolution_data = []
    labels = []

    for d in dates:
        labels.append(d.strftime("%b %d"))
        intake_count = Complaint.objects.filter(created_at__date=d).count()
        res_count = Complaint.objects.filter(status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED], updated_at__date=d).count()
        intake_data.append(intake_count)
        resolution_data.append(res_count)

    return {
        "labels": labels,
        "intake": intake_data,
        "resolved": resolution_data
    }


def get_geographic_hotspots():
    complaints = Complaint.objects.all()
    hotspots = []
    for c in complaints:
        hotspots.append({
            "id": c.id,
            "tracking_id": c.tracking_id,
            "title": c.title,
            "priority": c.priority,
            "status": c.status,
            "latitude": float(c.latitude),
            "longitude": float(c.longitude),
            "address": c.address,
            "department": c.department.name
        })
    return hotspots
