"""Diagnóstiku OTP ba email ida (la troka dadus, la hatudu kodigu):
    python manage.py cek_otp email@gmail.com
Hatudu: konta iha ka lae, grupu, ativu, kodigu ikus (oras kria / hotu / uza ona) no konfigurasaun email."""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from account.models import tb_kodigu


class Command(BaseCommand):
    help = 'Diagnóstiku OTP ba email ida'

    def add_arguments(self, parser):
        parser.add_argument('email')

    def handle(self, *args, **opts):
        email = opts['email'].strip().lower()
        agora = timezone.localtime()
        self.stdout.write(f'Oras server agora : {agora:%d/%m/%Y %H:%M:%S}')
        self.stdout.write(f'EMAIL_BACKEND     : {settings.EMAIL_BACKEND}')
        self.stdout.write(f'Google Script URL : {"iha" if getattr(settings, "GOOGLE_SCRIPT_URL", "") else "LA IHA"}')
        self.stdout.write(f'KODIGU validu     : {settings.KODIGU_VALIDU_MINUTU} minutu')
        user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
        if user is None:
            self.stdout.write(self.style.WARNING(f'Konta ba {email}: LA IHA (rejistu seidauk to\'o server)'))
            return
        grupu = ', '.join(user.groups.values_list('name', flat=True)) or '(la iha grupu)'
        self.stdout.write(f'Konta             : id={user.pk} grupu={grupu} ativu={user.is_active}')
        self.stdout.write(f'Rejistu           : {timezone.localtime(user.date_joined):%d/%m/%Y %H:%M:%S}')
        if not user.is_active or 'Kliente' not in grupu:
            self.stdout.write(self.style.ERROR("PROBLEMA: konta la ativu ka la'os Kliente -> server LA haruka kodigu"))
        kodigu = tb_kodigu.objects.filter(user=user).order_by('-data_kria')[:5]
        if not kodigu:
            self.stdout.write(self.style.ERROR('Kodigu: LA IHA -> server seidauk kria kodigu ba konta ne\'e'))
        for k in kodigu:
            self.stdout.write(f'Kodigu kria {timezone.localtime(k.data_kria):%d/%m %H:%M:%S}'
                              f' | hotu {timezone.localtime(k.data_hotu):%H:%M:%S} | uza_ona={k.uza_ona}')
