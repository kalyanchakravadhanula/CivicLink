"""Rule-based routing: category -> department, location -> district.

Deliberately simple and predictable. The AI model offers a suggestion that is
shown to people, but it never decides where a complaint goes.
"""
from accounts.models import User, UserRole
from departments.models import Department
from notifications.services import create_notification

CATEGORY_DEPARTMENT = {
    'POTHOLE': 'ROAD',
    'GARBAGE': 'SANI',
    'DRAINAGE': 'WATR',
    'STREETLIGHT': 'ELEC',
    'WATER_SUPPLY': 'WATR',
    'PUBLIC_HEALTH': 'HLTH',
    'PARK_MAINTENANCE': 'PARK',
    'OTHER': 'GRIE',
}


def department_for_category(category):
    code = CATEGORY_DEPARTMENT.get(category)
    return Department.objects.filter(code=code, is_active=True).first() if code else None


def district_heads(complaint):
    heads = User.objects.filter(
        role=UserRole.DEPT_HEAD, department=complaint.department_id, is_active=True)
    location = complaint.location
    if location and location.jurisdiction and location.jurisdiction.district:
        heads = heads.filter(jurisdiction__district=location.jurisdiction.district)
    return heads if complaint.department_id else User.objects.none()


def notify_department(complaint, title=None, message=None, kind='NEW_COMPLAINT'):
    for head in district_heads(complaint):
        create_notification(
            head, title or f'New complaint: {complaint.ticket_number}',
            message or f"'{complaint.title}' is waiting for assignment.", kind, complaint.id)
