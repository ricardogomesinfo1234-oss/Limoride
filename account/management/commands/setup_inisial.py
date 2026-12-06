import secrets

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Kria grupu (Superadmin, Admin, Staff, Driver, Kliente, Owner) no konta Superadmin dahuluk.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin')
        parser.add_argument('--password', default=None, help='Se mamuk, password kria aleatóriu no hatudu dala ida de\'it.')

    def handle(self, *args, **opsi):
        for naran in ('Superadmin', 'Admin', 'Staff', 'Driver', 'Kliente', 'Owner'):
            Group.objects.get_or_create(name=naran)

        username = opsi['username']
        user = User.objects.filter(username=username).first()
        if user:
            self.stdout.write(f'Konta "{username}" iha ona, password la troka.')
        else:
            password = opsi['password'] or secrets.token_urlsafe(9)
            user = User.objects.create_user(username=username, password=password, email='')
            self.stdout.write(self.style.SUCCESS(f'Superadmin kria ona: {username} / {password}'))
        # Superadmin = superuser + staff Django (bele tama /admin/ iha painel). Grupu ida de'it.
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True
        user.save(update_fields=['is_superuser', 'is_staff', 'is_active'])
        user.groups.set([Group.objects.get(name='Superadmin')])
        self.stdout.write(self.style.SUCCESS('Grupu prontu: Superadmin, Admin, Staff, Driver, Kliente'))
