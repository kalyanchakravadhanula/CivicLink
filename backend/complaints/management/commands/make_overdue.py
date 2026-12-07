"""Demonstration helper: move a complaint's deadline into the past and run the
overdue check, so escalation can be shown without waiting two days.

    python manage.py make_overdue CLK-1A2B3C4D
"""
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from complaints.models import Complaint
from sla.services import run_overdue_check


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('ticket')

    def handle(self, *args, ticket, **opts):
        complaint = Complaint.objects.filter(ticket_number__iexact=ticket).first()
        if not complaint:
            raise CommandError(f'No complaint with ticket {ticket}')
        complaint.sla_deadline = timezone.now() - timedelta(hours=1)
        complaint.is_sla_breached = False
        complaint.save(update_fields=['sla_deadline', 'is_sla_breached'])
        run_overdue_check(force=True)
        self.stdout.write(f'{complaint.ticket_number} is now marked overdue.')
