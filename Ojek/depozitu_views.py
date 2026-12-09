from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from account.decorators import GRUPU_INTERNU, allowed_users
from Main.lian import tradus
from .depozitu import folin_kada_viajen, marka_lunas, rekap_loron
from .depozitu import aumenta_depozitu, driver_bloku as estadu_bloku, edit_transasaun, garante_depozitu, hamoos_transasaun
from .models import tb_depozitu, tb_driver, tb_pedidu, tb_transasaun
from .munisipiu_staff import driver_ka_404, filtra_driver


class DepozituForm(forms.Form):
    montante = forms.DecimalField(
        label='Kuantia Deposito ($)', max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
    )


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def depozitu_lista(request):
    """Lista driver ho saldo depozitu no estadu bloku/ativu."""
    cari = request.GET.get('cari', '').strip()
    drivers = filtra_driver(tb_driver.objects.select_related('depozitu').order_by('naran_kompletu'), request.user)
    if cari:
        drivers = drivers.filter(Q(naran_kompletu__icontains=cari) | Q(plat_motor__icontains=cari))
    # select_related('depozitu') sudah muat data; la iha query foun ba driver ida-idak
    linhas = []
    for d in drivers:
        dep = getattr(d, 'depozitu', None)
        linhas.append({'driver': d, 'saldo': dep.saldo if dep else None, 'bloku': dep.bloku if dep else False,
                       'tenke_setor': dep.tenke_setor if dep else 0})
    return render(request, 'Ojek/depozitu_lista.html', {'linhas': linhas, 'cari': cari, 'tipu': 'depozitu'})


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def depozitu_tambah(request, pk):
    """Hatama deposito ba driver. Husi registu: depois tama lista Driver; husi menu: fila ba lista depozitu."""
    driver = driver_ka_404(request.user, pk)
    ba_registu = request.GET.get('ba') == 'registu' or request.POST.get('ba') == 'registu'
    if request.method == 'POST' and request.POST.get('modu_selu') in ('depozitu', 'setor'):
        # Admin hili modu selu ba driver ne'e: Depozitu (selu uluk) ka Setor (selu depois viajen)
        driver.modu_selu = request.POST['modu_selu']
        driver.save(update_fields=['modu_selu'])
        messages.success(request, f"{tradus('modu_selu_troka')}: {driver.get_modu_selu_display()}")
        return redirect(request.get_full_path())
    if request.method == 'POST':
        form = DepozituForm(request.POST)
        if form.is_valid():
            dep = aumenta_depozitu(driver, form.cleaned_data['montante'])
            messages.success(request, f'Deposito ${form.cleaned_data["montante"]} rejistu ona. Saldo: ${dep.saldo}')
            return redirect('lista_driver' if ba_registu else 'depozitu_lista')
    else:
        dep = garante_depozitu(driver)
        # Setor: montante prense ho deve tomak -> depois setor saldo fila ba $0
        form = DepozituForm(initial={'montante': dep.tenke_setor} if dep.tenke_setor else None)
    dep = garante_depozitu(driver)
    return render(request, 'Ojek/depozitu_tambah.html', {
        'driver': driver,
        'depozitu': dep,
        'form': form,
        'ba_registu': ba_registu,
        'historiku': marka_lunas(dep, dep.transasaun.all()[:50]),
        'rekap': rekap_loron(dep),
        'rekap_bele_selu': True,      # Admin: butaun Selu kada loron iha rekap
        'folin_viajen': folin_kada_viajen(driver),
        'tipu': 'depozitu',
    })


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def transasaun_edit(request, pk):
    """Edit montante transasaun (deposito / setor / tarifa / multa). Saldo no 'saldo depois' sura fali."""
    transasaun = get_object_or_404(filtra_driver(
        tb_transasaun.objects.select_related('depozitu__driver'), request.user, 'depozitu__driver__'), pk=pk)
    driver = transasaun.depozitu.driver
    if request.method == 'POST':
        form = DepozituForm(request.POST)
        if form.is_valid():
            dep = edit_transasaun(transasaun, form.cleaned_data['montante'])
            messages.success(request, f"{tradus('transasaun_edit_ok')} Saldo: ${dep.saldo}")
            return redirect('depozitu_tambah', pk=driver.pk)
    else:
        form = DepozituForm(initial={'montante': abs(transasaun.montante)})
    form.fields['montante'].label = tradus('montante')
    return render(request, 'Ojek/transasaun_edit.html', {
        'driver': driver, 'transasaun': transasaun, 'form': form, 'tipu': 'depozitu'})


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def rekap_selu(request, pk):
    """Rekap kada loron: Admin rejista setor ba deve loron ida (POST). Montante padraun = deve tomak loron ne'e
    -> restu loron ne'e sai $0 (Lunas, matak). Montante ki'ik liu: restu sei mean (deve). Edit/hamoos iha Istóriku."""
    from datetime import date
    driver = driver_ka_404(request.user, pk)
    if request.method == 'POST':
        try:
            loron = date.fromisoformat(request.POST.get('loron', ''))
            montante = Decimal(request.POST.get('montante', '')).quantize(Decimal('0.01'))
        except (ValueError, ArithmeticError):
            messages.error(request, tradus('rekap_selu_erro'))
            return redirect('depozitu_tambah', pk=driver.pk)
        if montante <= 0:
            messages.error(request, tradus('rekap_selu_erro'))
            return redirect('depozitu_tambah', pk=driver.pk)
        dep = aumenta_depozitu(driver, montante, loron_selu=loron)
        messages.success(request, f"{tradus('rekap_selu_ok')} {loron:%d/%m/%Y}: ${montante}. Saldo: ${dep.saldo}")
    return redirect('depozitu_tambah', pk=driver.pk)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def transasaun_hamoos(request, pk):
    """Hamoos transasaun ne'ebé hatama sala (POST de'it). Saldo sura fali."""
    transasaun = get_object_or_404(filtra_driver(
        tb_transasaun.objects.select_related('depozitu__driver'), request.user, 'depozitu__driver__'), pk=pk)
    driver = transasaun.depozitu.driver
    if request.method == 'POST':
        dep = hamoos_transasaun(transasaun)
        messages.success(request, f"{tradus('transasaun_hamoos_ok')} Saldo: ${dep.saldo}")
    return redirect('depozitu_tambah', pk=driver.pk)


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_bloku(request):
    """Pájina bloku: driver la bele haree pájina seluk to'o depozitu hatama."""
    driver = getattr(request.user, 'driver', None)
    if not estadu_bloku(driver):
        return redirect('driver_dashboard')
    return render(request, 'Ojek/driver_bloku.html', {
        'driver': driver, 'saldo': driver.depozitu.saldo, 'depozitu': driver.depozitu})


@login_required
@allowed_users(allowed_roles=['Driver'])
def driver_depozitu(request):
    """Driver haree ninia depozitu: saldo, istóriku, no kliente hira ona nia tula (viajen remata).
    Ladi'a bloku: driver tenki bele haree saldo bainhira hatán ona."""
    driver = get_object_or_404(tb_driver, user=request.user)
    dep = tb_depozitu.objects.filter(driver=driver).first()  # la kria foun (driver antigu la bloku)
    viajen = tb_pedidu.objects.filter(driver=driver, status='remata')
    total = viajen.aggregate(km=Sum('distansia_total_km'), tarifa=Sum('tarifa'))
    return render(request, 'Ojek/driver_depozitu.html', {
        'driver': driver,
        'depozitu': dep,
        'bloku': dep.bloku if dep else False,
        'historiku': marka_lunas(dep, dep.transasaun.all()[:100]) if dep else [],
        'rekap': rekap_loron(dep),
        'folin_viajen': folin_kada_viajen(driver),
        'viajen_n': viajen.count(),
        'viajen_km': total['km'] or Decimal('0'),
        'viajen_tarifa': total['tarifa'] or Decimal('0'),
    })
