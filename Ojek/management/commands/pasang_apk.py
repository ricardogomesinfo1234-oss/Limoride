"""Pasang APK foun direta iha server (la presiza upload iha pájina Admin):
    python manage.py pasang_apk /dalan/LIMORIDE-Kliente.apk
    python manage.py pasang_apk https://github.com/.../LIMORIDE-Driver.apk --mensajem "Saida mak foun" --avizu
Aplikasaun (kliente / driver) no versaun lee husi APK rasik. --avizu = Avizu Update 'loke' (aplikasaun tuan hatudu
avizu), --obrigatoriu = tenke update."""
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from Ojek.apk import ApkSala, lee_apk
from Ojek.models import tb_aplikasaun

PAKOTE = {'tl.limoride.limoride_kliente': 'kliente', 'tl.limoride.limoride_driver': 'driver'}
MAKS = 200 * 1024 * 1024     # APK maksimu 200 MB


def _download(url, destinu):
    """Download APK husi https:// ba file temporáriu."""
    if not url.startswith('https://'):
        raise CommandError("URL tenke hahú ho https://")
    pedidu = urllib.request.Request(url, headers={'User-Agent': 'LIMORIDE-server'})
    total = 0
    with urllib.request.urlopen(pedidu, timeout=120) as r, open(destinu, 'wb') as f:
        while True:
            pedasu = r.read(1024 * 1024)
            if not pedasu:
                break
            total += len(pedasu)
            if total > MAKS:
                raise CommandError('APK boot liu (maks 200 MB).')
            f.write(pedasu)
    return total


class Command(BaseCommand):
    help = "Pasang APK foun (file iha server ka link https) ba Update Aplikasaun"

    def add_arguments(self, parser):
        parser.add_argument('apk', help='Dalan file .apk iha server ka link https://')
        parser.add_argument('--mensajem', default=None, help="Saida mak foun (hatudu iha avizu update)")
        parser.add_argument('--avizu', action='store_true', help="Avizu Update = loke (aplikasaun tuan hetan avizu)")
        parser.add_argument('--obrigatoriu', action='store_true', help='Tenke update')

    def handle(self, *args, **opt):
        fonte = opt['apk']
        with tempfile.TemporaryDirectory() as pasta:
            if fonte.startswith('http://') or fonte.startswith('https://'):
                dalan = Path(pasta) / 'app.apk'
                self.stdout.write(f'Download: {fonte}')
                try:
                    tamanu = _download(fonte, dalan)
                except urllib.error.HTTPError as e:
                    raise CommandError(f'Download falla (HTTP {e.code}): haree link APK ne\'e loos ka lae.')
                except (urllib.error.URLError, OSError) as e:
                    raise CommandError(f'Download falla: {type(e).__name__}. Haree internet server.')
                self.stdout.write(f'  {tamanu / 1024 / 1024:.1f} MB')
            else:
                dalan = Path(fonte).expanduser()
                if not dalan.is_file():
                    raise CommandError(f'File la iha: {dalan}')
            with open(dalan, 'rb') as f:
                try:
                    pakote, versaun = lee_apk(f)
                except ApkSala:
                    raise CommandError("File ne'e la'ós APK LIMORIDE ne'ebé loos.")
            app = PAKOTE.get(pakote)
            if not app:
                raise CommandError(f"APK la'ós LIMORIDE: {pakote}")

            a, _ = tb_aplikasaun.objects.get_or_create(app=app)
            arkivu_tuan = a.arkivu.name if a.arkivu else ''
            with open(dalan, 'rb') as f:
                a.arkivu.save(f'{app}.apk', File(f), save=False)
            a.versaun = versaun
            if opt['mensajem'] is not None:
                a.mensajem = opt['mensajem'][:300]
            if opt['avizu']:
                a.status = 'loke'
            if opt['obrigatoriu']:
                a.obrigatoriu = True
            a.save()
            if arkivu_tuan and arkivu_tuan != a.arkivu.name:      # APK tuan: poupa disku server
                try:
                    a.arkivu.storage.delete(arkivu_tuan)
                except OSError:
                    pass
        self.stdout.write(self.style.SUCCESS(
            f'Rai ona: {app} versaun {versaun} | avizu update: {a.status} | tenke update: {a.obrigatoriu}'))
        self.stdout.write(f'Link download: /aplikasaun/{app}/')
