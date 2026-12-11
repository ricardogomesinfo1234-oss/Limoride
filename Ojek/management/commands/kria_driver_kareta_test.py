from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from Ojek.depozitu import aumenta_depozitu, garante_depozitu
from Ojek.Fviews import password_foun
from Ojek.models import tb_driver, tb_kareta_taksi, tb_munisipiu

EMAIL_TEST = 'driver.kareta.test@limoride.tl'

# Kareta #1 hela iha tb_driver; #2, #3 iha tb_kareta_taksi (kadeira la hanesan ba test tarifa)
KARETA_TEST = [
    {'numero': 2, 'merek': 'Toyota Avanza', 'kadeira': 7, 'plat': 'TEST-K2'},
    {'numero': 3, 'merek': 'Toyota Hiace', 'kadeira': 15, 'plat': 'TEST-K3'},
]


class Command(BaseCommand):
    help = ("Kria (ka atualiza) driver KARETA test ho kareta 3 (5, 7, 15 kadeira), status Aktivu, "
            "GPS iha Dili no saldo depozitu, atu test total selu tuir kadeira. --hamoos: hamoos driver test.")

    def add_arguments(self, parser):
        parser.add_argument('--hamoos', action='store_true', help="Hamoos driver kareta test")

    def handle(self, *args, **options):
        if options['hamoos']:
            hamoos = User.objects.filter(username=EMAIL_TEST).delete()[0]
            self.stdout.write(self.style.SUCCESS(f'Driver test hamoos ona ({hamoos} rejistu).'))
            return

        password = password_foun()
        with transaction.atomic():
            user, _ = User.objects.get_or_create(username=EMAIL_TEST, defaults={'email': EMAIL_TEST})
            user.email = EMAIL_TEST
            user.first_name = 'Driver Kareta Test'
            user.is_active = True
            user.set_password(password)
            user.save()
            user.groups.add(Group.objects.get_or_create(name='Driver')[0])

            mun = tb_munisipiu.objects.filter(nome__iexact='Dili').first()
            driver = tb_driver.objects.filter(user=user).first() or tb_driver(user=user)
            driver.naran_kompletu = 'Driver Kareta Test'
            driver.data_moris = date(1990, 1, 1)
            driver.municipiu = mun
            driver.hela_fatin = 'Dili'
            driver.email = EMAIL_TEST
            driver.numeru_telefone = '77000000'
            driver.jenis_kendaraan = 'taksi'
            driver.merek_motor = 'Toyota Agya'      # kareta #1
            driver.naran_motor = 'Toyota Agya'
            driver.plat_motor = 'TEST-K1'
            driver.tipu_sim = 'A2'
            driver.merek_kareta = 'Toyota Agya'
            driver.naran_dono_kareta = 'Driver Kareta Test'
            driver.kadeira_kareta = 5
            driver.status = 'aktivu'
            driver.latitude, driver.longitude = -8.5569, 125.5603   # Dili sentru
            driver.lokasaun_data = timezone.now()
            driver.troka_password = False
            driver.save()

            driver.kareta_tambahan.exclude(numero__in=[k['numero'] for k in KARETA_TEST]).delete()
            for k in KARETA_TEST:
                tb_kareta_taksi.objects.update_or_create(
                    driver=driver, numero=k['numero'],
                    defaults={'merek_kareta': k['merek'], 'kadeira': k['kadeira'], 'plat_kareta': k['plat'],
                              'naran_dono': 'Driver Kareta Test', 'dokumentu_kareta': 'test/stnk.pdf'})

            if garante_depozitu(driver).saldo < Decimal('10'):
                aumenta_depozitu(driver, Decimal('50'))

        self.stdout.write(self.style.SUCCESS('Driver kareta test prontu:'))
        self.stdout.write(f'  Login (email) : {EMAIL_TEST}')
        self.stdout.write(f'  Password      : {password}')
        self.stdout.write('  Kareta        : #1 Toyota Agya 5 kadeira, #2 Toyota Avanza 7 kadeira, '
                          '#3 Toyota Hiace 15 kadeira')
        self.stdout.write(self.style.WARNING(
            "Login iha app Driver (GPS ativu) atu driver online iha mapa kliente. "
            "Hamoos depois test: python manage.py kria_driver_kareta_test --hamoos"))
