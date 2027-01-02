"""Tarifa Kareta (Admin): folin 1 KM, 2 KM, 3 KM... kada merek / modelu kareta (ex. Toyota Avanza)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_log
from .distansia import tarifa_json
from .forms import MAKS_KM_TARIFA, ModeluKaretaForm
from Main.lian import tradus
from .models import tb_modelu_kareta


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta(request):
    """Lista Tarifa Kareta: tuir total kadeira (uluk) no tuir merek / modelu, ho folin 1 KM, 2 KM, 3 KM..."""
    lista = tb_modelu_kareta.objects.prefetch_related('tarifa').order_by('tipu', 'kadeira_hahu', 'merek_modelu')
    return render(request, 'Ojek/tarifa_kareta.html', {
        'lista': lista, 'tarifa_jeral_json': tarifa_json('taksi')})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_tambah(request):
    if request.method == 'POST':
        form = ModeluKaretaForm(request.POST)
        if form.is_valid():
            kareta = form.save()
            tb_log.rai(request, 'tarifa', f'Tarifa Kareta: {kareta}')
            messages.success(request, 'tarifa_kareta_rai_ok')
            return redirect('tarifa_kareta')
    else:
        form = ModeluKaretaForm()
    return render(request, 'Ojek/tarifa_kareta_form.html', {'form': form, 'maks_km': MAKS_KM_TARIFA})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_edit(request, pk):
    instance = get_object_or_404(tb_modelu_kareta, pk=pk)
    if request.method == 'POST':
        form = ModeluKaretaForm(request.POST, instance=instance)
        if form.is_valid():
            kareta = form.save()
            tb_log.rai(request, 'tarifa', f'Tarifa Kareta: {kareta}')
            messages.success(request, 'tarifa_kareta_rai_ok')
            return redirect('tarifa_kareta')
    else:
        form = ModeluKaretaForm(instance=instance)
    return render(request, 'Ojek/tarifa_kareta_form.html', {'form': form, 'instance': instance, 'maks_km': MAKS_KM_TARIFA})


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_hamoos(request, pk):
    kareta = get_object_or_404(tb_modelu_kareta, pk=pk)
    kareta.delete()
    tb_log.rai(request, 'tarifa', f'Tarifa Kareta: {kareta} (hamoos)')
    messages.success(request, 'tarifa_kareta_hamoos_ok')
    return redirect('tarifa_kareta')


# ---------- Eksporta / Importa (Excel .xlsx ka CSV) ----------
# Kadeira husi / to'o: prense = tarifa tuir total kadeira (ex. 7 / 9); mamuk = tarifa tuir merek / modelu
KOLUNA_CSV = ['Merek / Modelu', 'Modu', 'Distansia Dahuluk (km)', 'Aumenta kada KM ($)', 'KM', 'Folin ($)',
              'Kadeira husi', "Kadeira to'o"]


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_eksporta(request):
    """Download Tarifa Kareta hotu hanesan Excel .xlsx (liña ida = merek ida + KM ida).
    Lista mamuk = modelu (header de'it). ?formatu=csv = download CSV."""
    from django.http import HttpResponse
    liña_sira = [[m.merek_modelu, m.modu, m.km_hahu, m.aumenta_kada_km, r.km, r.folin,
                  m.kadeira_hahu or '', m.kadeira_to or '']
                 for m in tb_modelu_kareta.objects.prefetch_related('tarifa').order_by('tipu', 'kadeira_hahu', 'merek_modelu')
                 for r in m.tarifa.all()]

    if request.GET.get('formatu') == 'csv':
        import csv
        resposta = HttpResponse(content_type='text/csv; charset=utf-8')
        resposta['Content-Disposition'] = 'attachment; filename="tarifa_kareta.csv"'
        resposta.write('﻿')     # BOM: Excel lee letra (á, ñ) loos
        eskreve = csv.writer(resposta)
        eskreve.writerow(KOLUNA_CSV)
        eskreve.writerows(liña_sira)
        return resposta

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    livru = Workbook()
    folha = livru.active
    folha.title = 'Tarifa Kareta'
    folha.append(KOLUNA_CSV)
    for selula in folha[1]:
        selula.font = Font(bold=True, color='FFFFFF')
        selula.fill = PatternFill('solid', fgColor='1F4E79')
    for liña in liña_sira:
        folha.append([liña[0], liña[1]] + [float(x) for x in liña[2:6]] + [x or None for x in liña[6:]])
    for kol, largura in zip('ABCDEFGH', [28, 12, 22, 20, 10, 12, 13, 13]):
        folha.column_dimensions[kol].width = largura
    for liña in folha.iter_rows(min_row=2, min_col=3, max_col=6):
        for selula in liña:
            selula.number_format = '0.00'
    folha.freeze_panes = 'A2'
    resposta = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resposta['Content-Disposition'] = 'attachment; filename="tarifa_kareta.xlsx"'
    livru.save(resposta)
    return resposta


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_importa(request):
    """Upload CSV (formatu hanesan Eksporta). Merek iha ona: troka nia folin; merek foun: aumenta.
    Erru iha liña ruma: la rai buat ida (hatudu liña ne'ebé sala)."""
    from .importa_tarifa import importa_csv
    if request.method == 'POST' and request.FILES.get('arkivu'):
        foun, atualiza, erros = importa_csv(request.FILES['arkivu'])
        if erros:
            for e in erros[:10]:
                messages.error(request, e)
        else:
            tb_log.rai(request, 'tarifa', f'Tarifa Kareta importa: {foun} + {atualiza}')
            messages.success(request, f"{tradus('importa_ok')}: {foun} {tradus('importa_foun')}, {atualiza} {tradus('importa_atualiza')}")
    else:
        messages.error(request, tradus('importa_hili_arkivu'))
    return redirect('tarifa_kareta')
