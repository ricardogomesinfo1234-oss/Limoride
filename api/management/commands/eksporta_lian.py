"""Kopia disionáriu web (Main/disionariu.py) ba aplikasaun Flutter (testu hanesan web maske la iha internet).
Hala'o bainhira disionáriu muda, depois build fali APK:  python manage.py eksporta_lian"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from Main.lian import DISIONARIU, LIAN_BASE, LISTA_LIAN


class Command(BaseCommand):
    help = 'Eksporta disionáriu 4 lian ba mobile/limoride_core/assets/lian/disionariu.json'

    def handle(self, *args, **opsi):
        saida = {k: {x: (l.get(k) or l[LIAN_BASE]) for x, l in DISIONARIU.items()} for k, _ in LISTA_LIAN}
        dalan = Path(settings.BASE_DIR) / 'mobile' / 'limoride_core' / 'assets' / 'lian' / 'disionariu.json'
        dalan.parent.mkdir(parents=True, exist_ok=True)
        dalan.write_text(json.dumps(saida, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f'{len(DISIONARIU)} xave -> {dalan}'))
