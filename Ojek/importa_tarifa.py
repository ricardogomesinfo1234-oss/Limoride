"""Importa Tarifa Kareta husi CSV (Excel). Formatu: Merek / Modelu, Modu, Distansia Dahuluk (km),
Aumenta kada KM ($), KM, Folin ($) — liña ida kada KM. Merek hanesan iha liña barak = folin 1 KM, 2 KM..."""
import csv
import io
from decimal import Decimal, InvalidOperation

from django.db import transaction

from Main.lian import tradus
from .models import tb_modelu_kareta, tb_modelu_kareta_km

MODU_TEKS = {'otomatiku': 'otomatiku', 'otomátiku': 'otomatiku', 'automatic': 'otomatiku', 'otomatis': 'otomatiku',
             'manual': 'manual', 'manuál': 'manual', 'hatama kada km': 'manual'}


def _desimal(teks):
    teks = (teks or '').strip().replace('$', '').replace(',', '.')
    return Decimal(teks).quantize(Decimal('0.01')) if teks else None


def importa_csv(arkivu):
    """Fila (merek foun, merek atualiza, lista erru). Erru ruma = la rai buat ida."""
    try:
        teks = arkivu.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        return 0, 0, [tradus('importa_erro_arkivu')]
    try:
        dialeto = csv.Sniffer().sniff(teks.splitlines()[0] if teks else ',', delimiters=',;\t')
    except csv.Error:
        dialeto = csv.excel
    liña_sira = list(csv.reader(io.StringIO(teks), dialeto))
    if len(liña_sira) < 2:
        return 0, 0, [tradus('importa_erro_mamuk')]

    merek = {}       # naran (lower) -> dadus
    erros = []
    for n, liña in enumerate(liña_sira[1:], start=2):
        if not any(c.strip() for c in liña):
            continue
        liña = (liña + [''] * 6)[:6]
        naran = ' '.join(liña[0].split())
        modu = MODU_TEKS.get(liña[1].strip().lower(), '') if liña[1].strip() else 'manual'
        try:
            km_hahu, aumenta, km, folin = (_desimal(x) for x in liña[2:6])
        except InvalidOperation:
            erros.append(f"{tradus('importa_erro_liña')} {n}: {tradus('erro_tarifa_km')}")
            continue
        if not naran or not modu or km is None or folin is None or km <= 0 or folin <= 0:
            erros.append(f"{tradus('importa_erro_liña')} {n}: {tradus('erro_tarifa_km')}")
            continue
        d = merek.setdefault(naran.lower(), {'naran': naran, 'modu': modu, 'km_hahu': km_hahu or Decimal('1'),
                                             'aumenta': aumenta or Decimal('0'), 'lista': []})
        if d['lista'] and km <= d['lista'][-1][0]:
            erros.append(f"{tradus('importa_erro_liña')} {n}: {tradus('erro_tarifa_km_kareta')}")
            continue
        d['lista'].append((km, folin))
    if erros:
        return 0, 0, erros
    if not merek:
        return 0, 0, [tradus('importa_erro_mamuk')]

    foun = atualiza = 0
    with transaction.atomic():
        for d in merek.values():
            m = tb_modelu_kareta.objects.filter(merek_modelu__iexact=d['naran']).first()
            if m:
                atualiza += 1
            else:
                m = tb_modelu_kareta(merek_modelu=d['naran'])
                foun += 1
            lista = d['lista'][:1] if d['modu'] == 'otomatiku' else d['lista']
            m.modu = d['modu']
            m.km_hahu = lista[0][0] if d['modu'] == 'otomatiku' else d['km_hahu']
            m.aumenta_kada_km = d['aumenta']
            m.save()
            m.tarifa.all().delete()
            tb_modelu_kareta_km.objects.bulk_create(
                [tb_modelu_kareta_km(modelu=m, km=km, folin=folin) for km, folin in lista])
    return foun, atualiza, []
