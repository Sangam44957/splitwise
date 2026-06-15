"""
Idempotent seed command — creates household users, group, memberships, and exchange rates.
Reference: AI_CONTEXT.md Section 2.1 (Users), Section 17 (Seed Data), Section 9.2 (Exchange Rates)

Password for all seeded users: SplitTest@123
"""
from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.users.models import User
from apps.groups.models import Group, GroupMembership
from apps.expenses.models import ExchangeRate


# ── Seed data from AI_CONTEXT.md Section 2.1 and Section 17 ─────────────────

SEED_PASSWORD = 'SplitTest@123'

SEED_USERS = [
    {'email': 'aisha@splitwise.dev', 'name': 'Aisha'},
    {'email': 'rohan@splitwise.dev', 'name': 'Rohan'},
    {'email': 'priya@splitwise.dev', 'name': 'Priya'},
    {'email': 'meera@splitwise.dev', 'name': 'Meera'},
    {'email': 'dev@splitwise.dev', 'name': 'Dev'},
    {'email': 'sam@splitwise.dev', 'name': 'Sam'},
]

SEED_MEMBERSHIPS = [
    # (user_name, joined_at, left_at)
    ('Aisha', date(2026, 2, 1), None),
    ('Rohan', date(2026, 2, 1), None),
    ('Priya', date(2026, 2, 1), None),
    ('Meera', date(2026, 2, 1), date(2026, 3, 31)),
    ('Dev',   date(2026, 3, 1), date(2026, 3, 31)),
    ('Sam',   date(2026, 4, 15), None),
]


class Command(BaseCommand):
    help = 'Seed the database with household users, group, memberships, and exchange rates (idempotent).'

    def handle(self, *args, **options):
        self._seed_users()
        self._seed_group_and_memberships()
        self._seed_exchange_rates()
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✓ Seed complete.'))

    def _seed_users(self):
        self.stdout.write(self.style.MIGRATE_HEADING('Seeding users...'))
        created = 0
        for user_data in SEED_USERS:
            user, was_created = User.objects.get_or_create(
                email=user_data['email'],
                defaults={'name': user_data['name']},
            )
            if was_created:
                user.set_password(SEED_PASSWORD)
                user.save()
                self.stdout.write(self.style.SUCCESS(f'  ✓ Created: {user.name} ({user.email})'))
                created += 1
            else:
                self.stdout.write(f'  – Skipped (exists): {user.name} ({user.email})')
        self.stdout.write(f'  Users created: {created}')

    def _seed_group_and_memberships(self):
        self.stdout.write(self.style.MIGRATE_HEADING('Seeding group & memberships...'))
        aisha = User.objects.get(email='aisha@splitwise.dev')

        group, created = Group.objects.get_or_create(
            name='Flat Expenses',
            defaults={
                'description': 'Shared household expenses for the flat',
                'currency': 'INR',
                'created_by': aisha,
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'  ✓ Created group: {group.name}'))
        else:
            self.stdout.write(f'  – Skipped (exists): {group.name}')

        for user_name, joined_at, left_at in SEED_MEMBERSHIPS:
            user = User.objects.get(name=user_name)
            membership, was_created = GroupMembership.objects.get_or_create(
                group=group,
                user=user,
                joined_at=joined_at,
                defaults={'left_at': left_at},
            )
            if was_created:
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ Membership: {user_name} ({joined_at} → {left_at or "active"})'
                ))
            else:
                self.stdout.write(
                    f'  – Skipped (exists): {user_name} ({joined_at} → {left_at or "active"})'
                )

    def _seed_exchange_rates(self):
        self.stdout.write(self.style.MIGRATE_HEADING('Seeding exchange rates...'))
        rate, created = ExchangeRate.objects.get_or_create(
            from_currency='USD',
            to_currency='INR',
            effective_date=date(2026, 1, 1),
            defaults={
                'rate': Decimal('86.750000'),
                'source': 'fixed_for_import',
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'  ✓ USD→INR = {rate.rate} (effective {rate.effective_date})'
            ))
        else:
            self.stdout.write(
                f'  – Skipped (exists): USD→INR = {rate.rate} (effective {rate.effective_date})'
            )
