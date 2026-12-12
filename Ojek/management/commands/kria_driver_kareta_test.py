from django.core.management.base import BaseCommand

from Ojek.dadus_test import DRIVER_TEST, hamoos_driver_test, kria_driver_test


class Command(BaseCommand):
    help = ("Kria (ka atualiza) driver KARETA test ho kareta 3 (5, 7, 15 kadeira), status Aktivu, "
            "GPS iha Dili no saldo depozitu, atu test total selu tuir kadeira. --hamoos: hamoos driver test. "
            "Bele mós uza pájina Dadus Test iha menu Admin.")

    def add_arguments(self, parser):
        parser.add_argument('--hamoos', action='store_true', help="Hamoos driver kareta test")

    def handle(self, *args, **options):
        if options['hamoos']:
            hamoos_driver_test('kareta')
            self.stdout.write(self.style.SUCCESS('Driver test hamoos ona.'))
            return
        driver, password = kria_driver_test('kareta')
        self.stdout.write(self.style.SUCCESS('Driver kareta test prontu:'))
        self.stdout.write(f'  Login (email) : {driver.email}')
        self.stdout.write(f'  Password      : {password}')
        kareta = [(DRIVER_TEST['kareta']['merek'], DRIVER_TEST['kareta']['kadeira'])] + [
            (k['merek'], k['kadeira']) for k in DRIVER_TEST['kareta']['kareta_tambahan']]
        self.stdout.write('  Kareta        : ' + ', '.join(f'#{i} {m} {k} kadeira' for i, (m, k) in enumerate(kareta, 1)))
        self.stdout.write(self.style.WARNING(
            "Login iha app Driver (GPS ativu) atu driver online iha mapa kliente. "
            "Hamoos depois test: python manage.py kria_driver_kareta_test --hamoos"))
