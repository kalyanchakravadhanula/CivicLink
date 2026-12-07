"""Create the districts, departments and every government account.

    python manage.py setup_civiclink                  create what is missing
    python manage.py setup_civiclink --reset-passwords  also restore demo passwords

Safe to run repeatedly. Citizens are never created here: they register
themselves. A credential sheet is written to <project>/demo_credentials/.
"""
import csv
import os
from itertools import count
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts import org
from accounts.models import AccountStatus, User, UserRole
from departments.models import Department
from locations.models import Jurisdiction, JurisdictionKind, Location


class Command(BaseCommand):
    help = 'Create the CivicLink organisation and its government accounts.'

    def add_arguments(self, parser):
        parser.add_argument('--reset-passwords', action='store_true')
        parser.add_argument('--output', help='Folder for the credential sheet.')

    @transaction.atomic
    def handle(self, *args, **opts):
        password = os.getenv('CIVICLINK_DEMO_PASSWORD')
        if not password:
            raise CommandError(
                'Set CIVICLINK_DEMO_PASSWORD before creating or resetting demo accounts.'
            )
        reset = opts['reset_passwords']
        numbers = count()
        rows = []

        departments = {}
        for code, name, sla, description, _ in org.DEPARTMENTS:
            departments[code], _ = Department.objects.get_or_create(
                code=code, defaults={'name': name, 'default_sla_hours': sla,
                                     'description': description})

        state, _ = Jurisdiction.objects.get_or_create(
            code=org.STATE[0], defaults={'kind': JurisdictionKind.STATE, 'name': org.STATE[1]})
        districts, constituencies = {}, {}
        for code, name, (lat, lng), areas in org.DISTRICTS:
            district, _ = Jurisdiction.objects.get_or_create(code=code, defaults={
                'kind': JurisdictionKind.DISTRICT, 'name': name,
                'district': name, 'parent': state})
            districts[code] = district
            for i, (constituency, localities) in enumerate(areas):
                seat, _ = Jurisdiction.objects.get_or_create(code=f'{code}_AC{i + 1}', defaults={
                    'kind': JurisdictionKind.CONSTITUENCY, 'name': constituency,
                    'district': name, 'constituency': constituency, 'parent': district})
                constituencies[(code, i)] = seat
                for j, area in enumerate(localities):
                    Location.objects.get_or_create(area=area, city=name, defaults={
                        'region': org.STATE[1], 'zone': constituency,
                        'ward': f'Ward {i * 2 + j + 1}', 'jurisdiction': seat,
                        'latitude': lat + 0.012 * i, 'longitude': lng + 0.012 * j})

        def account(username, role, designation, jurisdiction=None, dept=None,
                    portfolio=None, group='', boss=None):
            n = next(numbers)
            first = org.FIRST_NAMES[n % len(org.FIRST_NAMES)]
            # A different surname each time a first name comes round again,
            # so no two people share a full name.
            round_no, slot = divmod(n, len(org.FIRST_NAMES))
            last = org.SURNAMES[(slot * 5 + round_no * 3) % len(org.SURNAMES)]
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User(username=username, first_name=first, last_name=last,
                            email=f'{username}@civiclink.example', role=role,
                            designation=designation, jurisdiction=jurisdiction,
                            department=departments.get(dept), reports_to=boss,
                            account_status=AccountStatus.ACTIVE, is_demo=True,
                            provisioned_at=timezone.now())
                user.set_password(password)
                user.save()
                if portfolio:
                    user.portfolio_departments.set([departments[portfolio]])
                note = password
            elif reset and user.is_demo:
                user.set_password(password)
                user.save(update_fields=['password'])
                note = password
            else:
                note = password if user.check_password(password) else '(changed)'
            rows.append({
                'group': group, 'username': user.username, 'password': note,
                'name': user.get_full_name(), 'designation': user.designation,
                'district': user.jurisdiction.name if user.jurisdiction else 'Statewide',
                'department': user.department.name if user.department else '',
                'login_card': LOGIN_CARD[user.role],
            })
            return user

        A, O, F = '1 Government Authority', '2 Government Official', '3 Government Officer'
        account('admin', UserRole.ADMIN, 'Technical Administrator', group='0 Administrator')
        cm = account('cm', UserRole.CHIEF_MINISTER, 'Chief Minister', state, group=A)
        account('dycm', UserRole.DEPUTY_CM, 'Deputy Chief Minister', state, group=A, boss=cm)
        account('chief.secretary', UserRole.HIGHER_AUTHORITY, 'Chief Secretary (IAS)', state, group=A, boss=cm)
        account('dgp', UserRole.HIGHER_AUTHORITY, 'Director General of Police (IPS)', state, group=A, boss=cm)
        ministers = {}
        for code, _, _, _, portfolio_title in org.DEPARTMENTS:
            ministers[code] = account(f'minister.{code.lower()}', UserRole.MINISTER,
                                      f'Minister for {portfolio_title}', state,
                                      portfolio=code, group=A, boss=cm)
        for code, name, _, areas in org.DISTRICTS:
            slug = name.lower()
            for i, (constituency, _) in enumerate(areas):
                account(f'mla.{slug}{i + 1}', UserRole.REPRESENTATIVE, f'MLA, {constituency}',
                        constituencies[(code, i)], group=A)
            district = districts[code]
            collector = account(f'collector.{slug}', UserRole.DISTRICT_AUTHORITY,
                                f'District Collector (IAS), {name}', district, group=A)
            account(f'sp.{slug}', UserRole.DISTRICT_AUTHORITY,
                    f'Superintendent of Police (IPS), {name}', district, group=A)
            commissioner = account(f'commissioner.{slug}', UserRole.AUTHORITY,
                                   f'Municipal Commissioner, {name}', district,
                                   group=O, boss=collector)
            for dcode, dname, *_ in org.DEPARTMENTS:
                d = dcode.lower()
                head = account(f'head.{d}.{slug}', UserRole.DEPT_HEAD,
                               f'Department Head, {dname}', district, dcode,
                               group=O, boss=commissioner)
                officer = account(f'officer.{d}.{slug}', UserRole.OFFICER,
                                  f'Ward Officer, {dname}', district, dcode,
                                  group=F, boss=head)
                for k in (1, 2):
                    account(f'field{k}.{d}.{slug}', UserRole.FIELD_EMPLOYEE,
                            f'Field Worker, {dname}', district, dcode, group=F, boss=officer)

        folder = Path(opts['output'] or settings.BASE_DIR.parent / 'demo_credentials')
        folder.mkdir(parents=True, exist_ok=True)
        rows.sort(key=lambda r: (r['group'], r['district'], r['department']))
        with open(folder / 'demo_credentials.csv', 'w', newline='', encoding='utf-8-sig') as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        write_sheet(folder / 'demo_credentials.txt', rows)
        self.stdout.write(self.style.SUCCESS(
            f'Ready: {len(rows)} government accounts, {len(districts)} districts, '
            f'{len(departments)} departments.\nCredential sheet: {folder}'))


LOGIN_CARD = {
    UserRole.ADMIN: 'Technical Admin',
    UserRole.CHIEF_MINISTER: 'Senior Authority', UserRole.DEPUTY_CM: 'Senior Authority',
    UserRole.MINISTER: 'Senior Authority', UserRole.HIGHER_AUTHORITY: 'Senior Authority',
    UserRole.DISTRICT_AUTHORITY: 'Senior Authority', UserRole.REPRESENTATIVE: 'Senior Authority',
    UserRole.AUTHORITY: 'Department Head', UserRole.DEPT_HEAD: 'Department Head',
    UserRole.OFFICER: 'Officer / Field', UserRole.FIELD_EMPLOYEE: 'Officer / Field',
    UserRole.CITIZEN: 'Citizen',
}


def write_sheet(path, rows):
    lines = ['CIVICLINK DEMO ACCOUNTS (fictional people). Keep this file private.',
             'Citizens are not listed: register them on the website.', '']
    group = None
    for r in rows:
        if r['group'] != group:
            group = r['group']
            lines += ['', f'=== {group[2:].upper()} ===',
                      f"{'USERNAME':<28}{'PASSWORD':<17}{'LOGIN CARD':<18}NAME - DESIGNATION"]
        lines.append(f"{r['username']:<28}{r['password']:<17}{r['login_card']:<18}"
                     f"{r['name']} - {r['designation']}"
                     + (f" ({r['district']})" if r['district'] not in r['designation'] else ''))
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
