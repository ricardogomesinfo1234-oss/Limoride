from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from account.decorators import allowed_users, anauthenticated_user, grupu_user, GRUPU_INTERNU, GRUPU_KELOLA, DRIVER
from account.models import tb_log, tb_notifikasaun_staff
from .models import *
from .forms import *
from .depozitu import garante_depozitu
from .distansia import kor_foun
from django.urls import reverse


def _rai_driver(form, ativu):
    """Kria konta (login = email, password inisiál) + grupu Driver + dadus tb_driver ho kór mapa úniku.
    ativu=False: driver rejistu rasik, konta sei ativa bainhira admin aprova."""
    with transaction.atomic():
        user = User.objects.create_user(
            username=form.cleaned_data['email'],
            email=form.cleaned_data['email'],
            password=settings.DRIVER_PASSWORD_BASE,
            first_name=form.cleaned_data['naran_kompletu'][:150],
            is_active=ativu,
        )
        grupu, _ = Group.objects.get_or_create(name='Driver')
        user.groups.add(grupu)
        driver = form.save(commit=False)
        driver.user = user
        # Admin rejistu = ativu: status Aktivu kedas (la'ós La Aktivu, ne'ebé la tama mapa kliente).
        # Staff rejistu = hein aprova: La Aktivu to'o Admin aprova (depois Aktivu automátiku).
        driver.status = 'aktivu' if ativu else 'la_aktivu'
        driver.kor = kor_foun(set(tb_driver.objects.values_list('kor', flat=True)))
        driver.save()
        _gurda_kareta_taksi(driver, form.kareta_tambahan)
        garante_depozitu(driver)  # saldo 0 = bloku te hatama deposito
    return driver


def _gurda_kareta_taksi(driver, lista):
    """Kareta tambahan taksi (#2..#N): atualiza ona ka kria foun; hamoos ne'ebé la iha iha lista."""
    existing = {k.numero: k for k in driver.kareta_tambahan.all()}
    numeros = set()
    for dadus in lista:
        kareta = existing.get(dadus['numero']) or tb_kareta_taksi(driver=driver, numero=dadus['numero'])
        kareta.merek_kareta = dadus['merek']
        kareta.kadeira = dadus['kadeira']
        kareta.plat_kareta = dadus['plat']
        kareta.naran_dono = dadus['dono']
        kareta.foto_kareta = dadus['foto']
        kareta.dokumentu_kareta = dadus['dok']
        kareta.save()
        numeros.add(dadus['numero'])
    driver.kareta_tambahan.exclude(numero__in=numeros).delete()


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def driver_foun(request):
    """Superadmin/Admin rejistu driver (ativu). Staff mós bele rejistu, maibé konta hein aprovasaun Admin."""
    if request.method == 'POST':
        form = DriverForm(request.POST, request.FILES)
        if form.is_valid():
            ativu = grupu_user(request.user) in GRUPU_KELOLA
            driver = _rai_driver(form, ativu=ativu)
            tb_log.rai(request, 'driver_foun', f'Driver foun: {driver.email}' + ('' if ativu else ' (hein aprova)'))
            if not ativu:
                # Staff rejistu driver: notifikasaun ba Superadmin/Admin atu aprova (JS iha painel hatudu kedas)
                tb_notifikasaun_staff.objects.create(
                    jenis='driver', driver_id=driver.pk, naran=driver.naran_kompletu, email=driver.email)
            messages.success(request, 'driver_rejistu_ok' if ativu else 'driver_hein_aprova')
            # Registu tenki hatama deposito uluk, depois ba lista Driver
            return redirect(reverse('depozitu_tambah', args=[driver.pk]) + '?ba=registu')
    else:
        form = DriverForm()
    return render(request, 'Ojek/driver_form.html', {
        'form': form, 'password_base': settings.DRIVER_PASSWORD_BASE, 'kareta_initial': form.kareta_initial(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def driver_edit(request, pk):
    instance = get_object_or_404(tb_driver, pk=pk)
    if request.method == 'POST':
        form = DriverForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                driver = form.save()
                _gurda_kareta_taksi(driver, form.kareta_tambahan)
                # Login = email: konta tenke tuir bainhira email troka
                user = driver.user
                user.username = user.email = driver.email
                user.first_name = driver.naran_kompletu[:150]
                user.save(update_fields=['username', 'email', 'first_name'])
            return redirect('driver_admin_detail', pk=pk)
    else:
        form = DriverForm(instance=instance)
    return render(request, 'Ojek/driver_form.html', {
        'form': form, 'instance': instance, 'kareta_initial': form.kareta_initial(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def driver_aprova(request, pk):
    driver = get_object_or_404(tb_driver, pk=pk)
    hein_aprova = not driver.user.is_active
    driver.user.is_active = True
    driver.user.save(update_fields=['is_active'])
    if hein_aprova:
        # Aprova dahuluk: status automátiku Aktivu, nune'e ojek tama lista/mapa kliente kedas (hijau bainhira GPS ativu)
        driver.status = 'aktivu'
        driver.deskrisaun_halangan = ''
        driver.save(update_fields=['status', 'deskrisaun_halangan'])
    tb_notifikasaun_staff.objects.filter(jenis='driver', driver_id=driver.pk).delete()  # aprova ona: notifikasaun hotu
    tb_log.rai(request, 'driver_aprova', f'Aprova driver: {driver.email}')
    messages.success(request, 'driver_aprova_ok')
    return redirect('driver_admin_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def driver_hapus(request, pk):
    """Hamoos driver ho nia konta (login), pedidu/viajen no foto/dokumentu. Superadmin no Admin de'it."""
    driver = get_object_or_404(tb_driver, pk=pk)
    email = driver.email
    arkivu = [f.name for f in (
        driver.foto_driver, driver.foto_motor, driver.foto_sim, driver.dokumentu_motor,
        driver.foto_kareta, driver.dokumentu_kareta) if f]
    storage = driver.foto_driver.storage
    with transaction.atomic():
        tb_notifikasaun_staff.objects.filter(jenis='driver', driver_id=driver.pk).delete()
        driver.user.delete()   # cascade: tb_driver, pedidu, notifikasaun driver
    for naran in arkivu:        # hamoos file depois database susesu
        try:
            storage.delete(naran)
        except OSError:
            pass
    tb_log.rai(request, 'driver_hapus', f'Hamoos driver: {email}')
    messages.success(request, 'driver_hapus_ok')
    return redirect('lista_driver')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
@require_POST
def driver_reset_password(request, pk):
    driver = get_object_or_404(tb_driver, pk=pk)
    driver.user.set_password(settings.DRIVER_PASSWORD_BASE)
    driver.user.save(update_fields=['password'])
    tb_log.rai(request, 'driver_reset_pw', f'Reset password driver: {driver.email}')
    messages.success(request, 'password_reset_ok')
    return redirect('driver_admin_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU + [DRIVER])
def driver_status(request, pk=None):
    """Driver ubah status sendiri; Superadmin/Admin/Staff bisa ubah status driver mana pun."""
    internu = grupu_user(request.user) != DRIVER
    if internu:
        instance = get_object_or_404(tb_driver, pk=pk)
    else:
        instance = request.user.driver
    if request.method == 'POST':
        form = StatusDriverForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'status_ok')
            if internu:
                return redirect('driver_admin_detail', pk=instance.pk)
            return redirect('driver_dashboard')
    else:
        form = StatusDriverForm(instance=instance)
    return render(request, 'Ojek/driver_status.html', {'form': form, 'driver': instance})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_aluga(request):
    """Admin determina folin aluga kareta kada loron. Total = folin x loron (kalkula fali automátiku)."""
    instance = tb_tarifa.objects.first() or tb_tarifa(aluga_loron=settings.TARIFA_ALUGA_LOROM)
    if request.method == 'POST':
        form = TarifaForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Folin aluga rai ona.')
            return redirect('tarifa_aluga')
    else:
        form = TarifaForm(instance=instance)
    folin = float(instance.aluga_loron or 0)
    ezemplu = [(n, round(folin * n, 2)) for n in (1, 2, 3, 4, 5, 7)]
    return render(request, 'Ojek/tarifa.html', {'form': form, 'ezemplu': ezemplu})

