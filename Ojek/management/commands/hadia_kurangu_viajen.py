"""Hadia transasaun 'tarifa' antigu: kurangu tenke osan aplikasaun nian kada viajen (Motor $0.25, Kareta $1.00),
la'ós tarifa ne'ebé kliente selu tuir distánsia. Saldo depozitu driver sura fali.

    python manage.py hadia_kurangu_viajen --haree   # hatudu de'it, la muda
    python manage.py hadia_kurangu_viajen           # hadia duni
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from Ojek.depozitu import _base, _sura_fali, folin_kada_viajen
from Ojek.models import tb_depozitu


class Command(BaseCommand):
    help = "Hadia kurangu viajen antigu ba osan aplikasaun fixu (Motor $0.25, Kareta $1.00) no sura fali saldo."

    def add_arguments(self, parser):
        parser.add_argument('--haree', action='store_true', help='Hatudu de\'it saida mak sei muda (la rai).')

    def handle(self, *args, **opsaun):
        haree = opsaun['haree']
        total_trans = 0
        for dep in tb_depozitu.objects.select_related('driver').order_by('driver__naran_kompletu'):
            folin = folin_kada_viajen(dep.driver)
            sala = [t for t in dep.transasaun.filter(tipu='tarifa') if t.montante != -folin]
            if not sala:
                continue
            uluk = sum((-t.montante for t in sala), 0)
            foun = folin * len(sala)
            self.stdout.write(
                f"{dep.driver.naran_kompletu} ({dep.driver.get_jenis_kendaraan_display()}): "
                f"{len(sala)} viajen, kurangu uluk ${uluk} -> foun ${foun} ({len(sala)} x ${folin}). "
                f"Saldo agora ${dep.saldo}")
            total_trans += len(sala)
            if haree:
                continue
            with transaction.atomic():
                dep = tb_depozitu.objects.select_for_update().get(pk=dep.pk)
                base = _base(dep)
                for t in sala:
                    t.montante = -folin
                    t.save(update_fields=['montante'])
                dep = _sura_fali(dep, base)
            self.stdout.write(self.style.SUCCESS(f"   -> hadia ona. Saldo foun ${dep.saldo}"))
        if not total_trans:
            self.stdout.write(self.style.SUCCESS('Transasaun hotu loos ona (kada viajen = osan aplikasaun).'))
        elif haree:
            self.stdout.write(self.style.WARNING(
                f'{total_trans} transasaun sei hadia. Halai fali la ho --haree atu rai.'))
