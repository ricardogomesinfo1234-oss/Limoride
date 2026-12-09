"""Tarifa Kareta (Admin): folin 1 KM, 2 KM, 3 KM... kada merek / modelu kareta (ex. Toyota Avanza)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from .distansia import tarifa_json
from .forms import MAKS_KM_TARIFA, ModeluKaretaForm
from .models import tb_modelu_kareta


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta(request):
    """Lista Tarifa Kareta: merek / modelu, kór umum, total kadeira no folin 1 KM, 2 KM, 3 KM..."""
    lista = tb_modelu_kareta.objects.prefetch_related('tarifa')
    return render(request, 'Ojek/tarifa_kareta.html', {
        'lista': lista, 'tarifa_jeral_json': tarifa_json('taksi')})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_tambah(request):
    if request.method == 'POST':
        form = ModeluKaretaForm(request.POST)
        if form.is_valid():
            form.save()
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
            form.save()
            messages.success(request, 'tarifa_kareta_rai_ok')
            return redirect('tarifa_kareta')
    else:
        form = ModeluKaretaForm(instance=instance)
    return render(request, 'Ojek/tarifa_kareta_form.html', {'form': form, 'instance': instance, 'maks_km': MAKS_KM_TARIFA})


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_kareta_hamoos(request, pk):
    get_object_or_404(tb_modelu_kareta, pk=pk).delete()
    messages.success(request, 'tarifa_kareta_hamoos_ok')
    return redirect('tarifa_kareta')
