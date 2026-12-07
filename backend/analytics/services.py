from datetime import timedelta

from django.db.models import Count, Avg, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
import csv

from complaints.models import Complaint, ComplaintStatus, ComplaintPriority, ComplaintCategory
from departments.models import Department
from locations.models import Location
from feedback.models import ComplaintFeedback
from accounts.services import scope_complaints_for, leadership_scope_description
from accounts.models import UserRole

ACTIVE_STATUSES = [
    ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED,
    ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK
]


def _visible(user):
    return scope_complaints_for(user, Complaint.objects.all()) if user else Complaint.objects.all()


def get_trends_data(days=14, user=None):
    """Daily intake vs resolution counts for the last N days (DB-derived,
    SQLite and PostgreSQL compatible via TruncDate)."""
    try:
        days = int(days)
    except (TypeError, ValueError):
        days = 14
    days = max(1, min(days, 90))
    start = timezone.now().date() - timedelta(days=days - 1)

    created_rows = (
        _visible(user).filter(created_at__date__gte=start)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(created=Count('id'))
    )
    created_map = {r['day']: r['created'] for r in created_rows}

    resolved_rows = (
        _visible(user).filter(resolution_date__isnull=False, resolution_date__date__gte=start)
        .annotate(day=TruncDate('resolution_date'))
        .values('day')
        .annotate(resolved=Count('id'))
    )
    resolved_map = {r['day']: r['resolved'] for r in resolved_rows}

    labels, intake, resolved = [], [], []
    for i in range(days):
        day = start + timedelta(days=i)
        labels.append(day.strftime('%b %d'))
        intake.append(created_map.get(day, 0))
        resolved.append(resolved_map.get(day, 0))
    return {'days': days, 'labels': labels, 'intake': intake, 'resolved': resolved}


def get_hotspots_data(limit=10, user=None):
    """Top wards ranked by ACTIVE complaint count (staff-only analytics)."""
    rows = (
        _visible(user).filter(status__in=ACTIVE_STATUSES, location__isnull=False)
        .values('location__ward')
        .annotate(count=Count('id'))
        .order_by('-count')[:limit]
    )
    return {
        'hotspots': [
            {'ward': r['location__ward'], 'active_count': r['count']} for r in rows
        ]
    }


def export_complaints_csv(user=None):
    """Stream a CSV export of operational complaint data.

    Citizen identity is deliberately NOT exported (privacy); the ticket number
    is the join key for authorised lookups.
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="civiclink_complaints.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'ticket_number', 'title', 'category', 'status', 'priority',
        'department', 'ward', 'area', 'is_sla_breached', 'sla_deadline',
        'created_at', 'resolution_date', 'upvotes_count', 'is_public'
    ])
    qs = _visible(user).select_related('department', 'location').order_by('-created_at')
    for c in qs.iterator():
        writer.writerow([
            c.ticket_number, c.title, c.category, c.status, c.priority,
            c.department.name if c.department else '',
            c.location.ward if c.location else '',
            c.location.area if c.location else '',
            c.is_sla_breached,
            c.sla_deadline.isoformat() if c.sla_deadline else '',
            c.created_at.isoformat(),
            c.resolution_date.isoformat() if c.resolution_date else '',
            c.upvotes_count, c.is_public
        ])
    return response

def get_city_pulse_data(user=None):
    base = _visible(user)
    """Aggregates public non-sensitive city statistics"""
    total = base.count()
    resolved = base.filter(status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]).count()
    active = base.filter(status__in=[
        ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED,
        ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK
    ]).count()

    resolution_rate = round((resolved / total * 100), 1) if total > 0 else 100.0
    sla_breached = base.filter(is_sla_breached=True).count()

    # Category Breakdown
    cat_counts = base.values('category').annotate(count=Count('id')).order_by('-count')
    category_breakdown = [{
        'category_code': c['category'],
        'category_name': dict(ComplaintCategory.choices).get(c['category'], c['category']),
        'count': c['count']
    } for c in cat_counts]

    # Department Statistics
    dept_stats = []
    for dept in Department.objects.filter(is_active=True):
        dept_total = base.filter(department=dept).count()
        dept_resolved = base.filter(department=dept, status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]).count()
        rate = round((dept_resolved / dept_total * 100), 1) if dept_total > 0 else 100.0
        dept_stats.append({
            'department': dept.name,
            'code': dept.code,
            'total': dept_total,
            'resolved': dept_resolved,
            'resolution_rate': rate
        })

    # Geo Map Markers (anonymized area location)
    geo_markers = []
    for c in base.filter(is_public=True).select_related('location')[:100]:
        lat = c.latitude or (c.location.latitude if c.location else 12.9716)
        lng = c.longitude or (c.location.longitude if c.location else 77.5946)
        geo_markers.append({
            'id': c.id,
            'ticket_number': c.ticket_number,
            'title': c.title,
            'category': c.get_category_display(),
            'status': c.get_status_display(),
            'priority': c.get_priority_display(),
            'location_area': c.location.area if c.location else 'City Center',
            'latitude': lat,
            'longitude': lng
        })

    return {
        'total_complaints': total,
        'resolved_complaints': resolved,
        'active_complaints': active,
        'resolution_rate': resolution_rate,
        'sla_breached_count': sla_breached,
        'category_breakdown': category_breakdown,
        'department_statistics': dept_stats,
        'map_markers': geo_markers
    }

def _attention_list(qs, limit=15):
    """Open complaints a leader should act on: overdue and urgent ones first."""
    rows = list(qs.exclude(status__in=[ComplaintStatus.CLOSED, ComplaintStatus.REJECTED,
                                       ComplaintStatus.RESOLVED])
                .select_related('department', 'location__jurisdiction')[:200])
    rank = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
    rows.sort(key=lambda c: (not c.is_sla_breached, rank.get(c.priority, 4)))
    return [{
        'id': c.id, 'ticket_number': c.ticket_number, 'title': c.title,
        'department': c.department.name if c.department else '',
        'district': c.location.jurisdiction.district
                    if c.location and c.location.jurisdiction else '',
        'priority': c.priority, 'status': c.get_status_display(),
        'is_sla_breached': c.is_sla_breached,
    } for c in rows[:limit]]


def get_authority_dashboard_data(user=None):
    base = _visible(user)
    """Aggregates high-level authority dashboard metrics"""
    total = base.count()
    resolved = base.filter(status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]).count()
    in_progress = base.filter(status__in=[ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK]).count()
    unassigned = base.filter(status__in=[ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED]).count()
    sla_breached = base.filter(is_sla_breached=True).count()

    sla_compliance_rate = round(((total - sla_breached) / total * 100), 1) if total > 0 else 100.0

    # Status Breakdown
    status_counts = base.values('status').annotate(count=Count('id'))
    status_breakdown = [{
        'status_code': s['status'],
        'status_name': dict(ComplaintStatus.choices).get(s['status'], s['status']),
        'count': s['count']
    } for s in status_counts]

    # Priority Breakdown
    prio_counts = base.values('priority').annotate(count=Count('id'))
    priority_breakdown = [{
        'priority_code': p['priority'],
        'priority_name': dict(ComplaintPriority.choices).get(p['priority'], p['priority']),
        'count': p['count']
    } for p in prio_counts]

    # Sentiment Distribution
    sentiment_counts = base.values('ai_sentiment_label').annotate(count=Count('id'))
    sentiment_breakdown = [{
        'sentiment': s['ai_sentiment_label'] or 'NEUTRAL',
        'count': s['count']
    } for s in sentiment_counts]

    # Feedback Average Rating
    avg_rating = ComplaintFeedback.objects.filter(complaint__in=base).aggregate(avg=Avg('rating'))['avg'] or 0.0

    return {
        'scope': leadership_scope_description(user) if user else '',
        'total_complaints': total,
        'attention': _attention_list(base),
        'resolved_complaints': resolved,
        'in_progress_complaints': in_progress,
        'unassigned_complaints': unassigned,
        'sla_breached_count': sla_breached,
        'sla_compliance_rate': sla_compliance_rate,
        'avg_citizen_satisfaction': round(float(avg_rating), 1),
        'status_breakdown': status_breakdown,
        'priority_breakdown': priority_breakdown,
        'sentiment_breakdown': sentiment_breakdown
    }


def get_leadership_dashboard_data(user):
    """Jurisdiction / portfolio-scoped dashboard for leadership roles.

    Used by District Authority, Higher Authority, Constituency Representative,
    Minister and Chief Minister dashboards. Every figure is computed from the
    complaints the account is actually permitted to see — seniority alone never
    widens access. Read-oriented: no operational mutation data is exposed.
    """
    qs = scope_complaints_for(user, Complaint.objects.all())

    total = qs.count()
    resolved = qs.filter(status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]).count()
    active = qs.filter(status__in=ACTIVE_STATUSES).count()
    overdue = qs.filter(is_sla_breached=True).count()
    escalated = qs.filter(status=ComplaintStatus.ESCALATED).count()
    reopened = qs.filter(status=ComplaintStatus.REOPENED).count()

    resolution_rate = round((resolved / total * 100), 1) if total else 0.0
    sla_compliance = round(((total - overdue) / total * 100), 1) if total else 100.0

    status_breakdown = [
        {'status_code': s['status'],
         'status_name': dict(ComplaintStatus.choices).get(s['status'], s['status']),
         'count': s['count']}
        for s in qs.values('status').annotate(count=Count('id'))
    ]

    category_breakdown = [
        {'category_code': c['category'],
         'category_name': dict(ComplaintCategory.choices).get(c['category'], c['category']),
         'count': c['count']}
        for c in qs.values('category').annotate(count=Count('id')).order_by('-count')
    ]

    # Department-wise performance (ministers see only their portfolio).
    dept_stats = []
    depts = Department.objects.filter(is_active=True)
    if user.role == UserRole.MINISTER:
        depts = depts.filter(id__in=user.portfolio_departments.values_list('id', flat=True))
    for dept in depts:
        d_total = qs.filter(department=dept).count()
        d_resolved = qs.filter(
            department=dept, status__in=[ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]
        ).count()
        d_breached = qs.filter(department=dept, is_sla_breached=True).count()
        dept_stats.append({
            'department': dept.name,
            'code': dept.code,
            'total': d_total,
            'resolved': d_resolved,
            'sla_breached': d_breached,
            'resolution_rate': round((d_resolved / d_total * 100), 1) if d_total else 0.0,
        })
    dept_stats.sort(key=lambda r: r['total'], reverse=True)

    # District / municipal breakdown for accounts that span multiple areas.
    area_breakdown = []
    area_rows = (
        qs.exclude(location__isnull=True)
        .values('location__jurisdiction__name', 'location__city')
        .annotate(count=Count('id'))
        .order_by('-count')[:15]
    )
    for row in area_rows:
        area_breakdown.append({
            'area': row['location__jurisdiction__name'] or row['location__city'] or 'Unassigned',
            'count': row['count'],
        })

    avg_rating = (
        ComplaintFeedback.objects.filter(complaint__in=qs).aggregate(avg=Avg('rating'))['avg'] or 0.0
    )

    # Critical / immediate-priority issues (top escalations for leadership).
    critical = [
        {
            'id': c.id,
            'ticket_number': c.ticket_number,
            'title': c.title,
            'category': c.get_category_display(),
            'priority': c.get_priority_display(),
            'status': c.get_status_display(),
            'department': c.department.name if c.department else None,
            'area': c.location.area if c.location else None,
            'is_sla_breached': c.is_sla_breached,
            'created_at': c.created_at.isoformat(),
        }
        for c in qs.filter(
            Q(is_sla_breached=True) | Q(priority=ComplaintPriority.CRITICAL)
            | Q(status=ComplaintStatus.ESCALATED)
        ).select_related('department', 'location')[:20]
    ]

    return {
        'scope': leadership_scope_description(user),
        'role': user.role,
        'jurisdiction': user.jurisdiction.scope_label if user.jurisdiction_id else (
            'Statewide' if user.role == UserRole.CHIEF_MINISTER else None),
        'total_complaints': total,
        'resolved_complaints': resolved,
        'active_complaints': active,
        'overdue_complaints': overdue,
        'escalated_complaints': escalated,
        'reopened_complaints': reopened,
        'resolution_rate': resolution_rate,
        'sla_compliance_rate': sla_compliance,
        'avg_citizen_satisfaction': round(float(avg_rating), 1),
        'status_breakdown': status_breakdown,
        'category_breakdown': category_breakdown,
        'department_statistics': dept_stats,
        'area_breakdown': area_breakdown,
        'critical_issues': critical,
    }
