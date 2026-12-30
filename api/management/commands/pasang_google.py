"""Pasang key Google Maps iha .env server (la presiza nano, key la mosu iha ekran / chat):
    python manage.py pasang_google          -> husu key 3 (Enter = la troka)
    python manage.py pasang_google --haree  -> hatudu key ne'ebé iha ona (subar)
Depois: Reload iha tab Web (PythonAnywhere)."""
import getpass
import os
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

KEY = [
    ('GOOGLE_MAPS_KEY', 'Key server (Places + Geocoding + Routes: buka fatin, naran fatin, km tarifa)'),
    ('GOOGLE_TILES_KEY_ANDROID', 'Key peta Android (Map Tiles API, kunci ba aplikasaun LIMORIDE)'),
    ('GOOGLE_TILES_KEY_WEB', 'Key peta Web (Map Tiles API, kunci ba website)'),
]
FORMA = re.compile(r'^AIza[0-9A-Za-z_\-]{35}$')     # key Google: 39 karakter, hahú ho AIza


def subar(valor):
    return f'{valor[:6]}...{valor[-4:]}' if len(valor) > 12 else ('(iha)' if valor else '(mamuk)')


def lee(path):
    if not path.exists():
        return [], {}
    linha = path.read_text(encoding='utf-8').splitlines()
    valor = {}
    for l in linha:
        if '=' in l and not l.lstrip().startswith('#'):
            naran, _, v = l.partition('=')
            valor[naran.strip()] = v.strip().strip('"').strip("'")
    return linha, valor


def rai(path, linha, foun):
    """Troka liña NARAN=... ne'ebé iha ona (la'ós komentáriu), ka aumenta iha okos. Liña seluk la muda."""
    hela = dict(foun)
    rezultadu = []
    for l in linha:
        naran = l.partition('=')[0].strip()
        if '=' in l and not l.lstrip().startswith('#') and naran in hela:
            rezultadu.append(f'{naran}={hela.pop(naran)}')
        else:
            rezultadu.append(l)
    if hela:
        rezultadu += ['', '# Google Maps (python manage.py pasang_google)'] + [f'{n}={v}' for n, v in hela.items()]
    path.write_text('\n'.join(rezultadu) + '\n', encoding='utf-8')
    try:
        os.chmod(path, 0o600)       # ema seluk iha server la bele lee
    except OSError:
        pass


class Command(BaseCommand):
    help = "Pasang key Google Maps iha .env (key la mosu iha ekran)"

    def add_arguments(self, parser):
        parser.add_argument('--haree', action='store_true', help="Hatudu key ne'ebé iha ona (subar)")
        parser.add_argument('--file', help='File .env seluk (default: .env ne\'ebé Django uza)')

    def handle(self, *args, **opt):
        from tulahau.settings import _env_path
        path = Path(opt['file']) if opt['file'] else _env_path
        linha, valor = lee(path)
        self.stdout.write(f'File: {path}')
        if opt['haree']:
            for naran, desk in KEY:
                v = valor.get(naran, '')
                nota = '' if not v or FORMA.match(v) else "   <- LA LOOS (la'ós key Google): sistema uza mapa grátis"
                self.stdout.write(f'  {naran} = {subar(v)}   ({desk}){nota}')
            return
        if not path.exists():
            raise CommandError(f"File {path} la iha. Kria .env uluk (haree .env.example).")
        self.stdout.write("Tempel key ida-idak (la mosu iha ekran), depois Enter. Enter mamuk = la troka.\n")
        foun = {}
        for naran, desk in KEY:
            self.stdout.write(f'{desk}\n  Agora: {subar(valor.get(naran, ""))}')
            for _ in range(3):
                v = getpass.getpass(f'  {naran}: ').strip()
                if not v or FORMA.match(v):
                    break
                self.stdout.write(self.style.ERROR("  Key la loos (tenke hahú ho 'AIza', karakter 39). Koko fali."))
            else:
                v = ''
            if v:
                foun[naran] = v
        if not foun:
            self.stdout.write('La iha buat ida muda.')
            return
        rai(path, linha, foun)
        for naran, v in foun.items():
            self.stdout.write(self.style.SUCCESS(f'  Rai ona: {naran} = {subar(v)}'))
        self.stdout.write(self.style.WARNING('Agora klik Reload iha tab Web (PythonAnywhere) atu key ativu.'))
