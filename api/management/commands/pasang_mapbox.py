"""Pasang token Mapbox (satelite foun liu Esri) iha .env server, token la mosu iha ekran / chat:
    python manage.py pasang_mapbox          -> husu token públiku (pk.)
    python manage.py pasang_mapbox --haree  -> hatudu token ne'ebé iha ona (subar)
    python manage.py pasang_mapbox --hamoos -> hamoos token (fila ba satelite Esri grátis)
Depois: sudo systemctl restart limoride (ka Reload iha PythonAnywhere)."""
import getpass
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from tulahau.settings import token_mapbox_loos

from .pasang_google import lee, rai, subar

NARAN = 'MAPBOX_TOKEN'


class Command(BaseCommand):
    help = "Pasang token Mapbox iha .env (token la mosu iha ekran)"

    def add_arguments(self, parser):
        parser.add_argument('--haree', action='store_true', help="Hatudu token ne'ebé iha ona (subar)")
        parser.add_argument('--hamoos', action='store_true', help='Hamoos token: uza satelite Esri grátis')
        parser.add_argument('--file', help='File .env seluk (default: .env ne\'ebé Django uza)')

    def handle(self, *args, **opt):
        from tulahau.settings import _env_path
        path = Path(opt['file']) if opt['file'] else _env_path
        linha, valor = lee(path)
        self.stdout.write(f'File: {path}')
        agora = valor.get(NARAN, '')
        if opt['haree']:
            nota = '' if not agora or token_mapbox_loos(agora) else "   <- LA LOOS (tenke hahú ho 'pk.'): uza satelite Esri"
            self.stdout.write(f'  {NARAN} = {subar(agora)}{nota}')
            return
        if not path.exists():
            raise CommandError(f"File {path} la iha. Kria .env uluk (haree .env.example).")
        if opt['hamoos']:
            rai(path, linha, {NARAN: ''})
            self.stdout.write(self.style.SUCCESS('  Token hamoos ona: satelite Esri grátis.'))
            return
        self.stdout.write(f"Tempel token públiku Mapbox (hahú ho 'pk.', la mosu iha ekran), depois Enter.\n"
                          f"  Agora: {subar(agora)}")
        for _ in range(3):
            v = getpass.getpass(f'  {NARAN}: ').strip()
            if not v:
                self.stdout.write('La iha buat ida muda.')
                return
            if v.startswith('sk.'):
                self.stdout.write(self.style.ERROR("  Ida ne'e token SEGREDU (sk.): LABELE. Uza 'Default public token' (pk.)."))
            elif token_mapbox_loos(v):
                rai(path, linha, {NARAN: v})
                self.stdout.write(self.style.SUCCESS(f'  Rai ona: {NARAN} = {subar(v)}'))
                self.stdout.write(self.style.WARNING('Agora: sudo systemctl restart limoride (ka Reload iha PythonAnywhere).'))
                return
            else:
                self.stdout.write(self.style.ERROR("  Token la loos (tenke hahú ho 'pk.'). Koko fali."))
        raise CommandError('Token la loos: la muda buat ida.')
