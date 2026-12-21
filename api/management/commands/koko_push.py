"""Koko notifikasaun telemovel (Firebase): python manage.py koko_push <username>
Hatudu tansá notifikasaun la tama: konfigurasaun, telemovel rejistu ona, resposta Firebase. La hatudu segredu."""
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from account.models import tb_device
from Main import push


class Command(BaseCommand):
    help = 'Koko haruka notifikasaun ba telemovel user ida'

    def add_arguments(self, parser):
        parser.add_argument('username')

    def handle(self, *args, **options):
        self.stdout.write(f"1. FCM_PROJECT_ID: {'OK' if settings.FCM_PROJECT_ID else 'MAMUK (.env)'}")
        self.stdout.write(f"2. File service account: {'OK' if Path(settings.FCM_KREDENSIAL).is_file() else 'LA IHA'}")
        user = User.objects.filter(username=options['username']).first() or \
            User.objects.filter(email__iexact=options['username']).first()
        if not user:
            self.stdout.write('3. User la iha.')
            return
        devices = list(tb_device.objects.filter(user=user))
        self.stdout.write(f'3. Telemovel rejistu ona: {len(devices)}')
        if not push.push_ativu() or not devices:
            self.stdout.write('Notifikasaun LA haruka: hadia pontu ne\'ebé la OK iha leten.')
            return
        import requests
        try:
            token = push._token_google()
        except Exception as e:
            self.stdout.write(f'4. Kredensial Google falla: {type(e).__name__}')
            return
        kanal, som = push.kanal_nada(user, 'chat', False)
        for d in devices:
            corpo = push.mensajem_fcm(d.token, 'LIMORIDE', 'Koko notifikasaun chat', 'chat', {'tipu': 'koko'}, False, kanal, som)
            try:
                r = requests.post(push.FCM_URL.format(settings.FCM_PROJECT_ID), json=corpo,
                                  headers={'Authorization': f'Bearer {token}'}, timeout=10)
            except requests.RequestException as e:
                self.stdout.write(f'4. {d.app}/{d.platforma}: rede falla ({type(e).__name__})')
                continue
            self.stdout.write(f"4. {d.app}/{d.platforma}: {'HARUKA ONA' if r.status_code == 200 else f'FALLA {r.status_code}'}")
