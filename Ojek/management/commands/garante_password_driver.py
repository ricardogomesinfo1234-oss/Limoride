from django.conf import settings
from django.core.management.base import BaseCommand

from Ojek.Fviews import password_foun
from Ojek.models import tb_driver


class Command(BaseCommand):
    help = ("Buka driver ne'ebé sei uza password antigu hanesan (settings.DRIVER_PASSWORD_TUAN). "
            "--troka: troka ba password aleatóriu foun no hatudu lista (fó ba driver ida-idak).")

    def add_arguments(self, parser):
        parser.add_argument('--troka', action='store_true', help="Troka password ba aleatóriu foun")

    def handle(self, *args, **options):
        tuan = [d for d in tb_driver.objects.select_related('user')
                if d.user.check_password(settings.DRIVER_PASSWORD_TUAN)]
        if not tuan:
            self.stdout.write(self.style.SUCCESS('Driver hotu uza password rasik ona.'))
            return
        for driver in tuan:
            if options['troka']:
                password = password_foun()
                driver.user.set_password(password)
                driver.user.save(update_fields=['password'])
                self.stdout.write(f'{driver.email}\t{password}')
            else:
                self.stdout.write(f'{driver.email}\t(sei uza password antigu)')
        if not options['troka']:
            self.stdout.write(self.style.WARNING(
                f'{len(tuan)} driver sei uza password antigu. Halai ho --troka atu troka ba password aleatóriu.'))
