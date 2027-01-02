import secrets
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from account.decorators import allowed_users, anauthenticated_user, grupu_user, GRUPU_INTERNU, GRUPU_KELOLA, DRIVER
from account.models import tb_log, tb_notifikasaun_staff
from Main.lian import tradus
from .models import *
from .forms import *
from .depozitu import garante_depozitu
from .munisipiu_staff import driver_ka_404, limita, munisipiu_staff
from .distansia import dadus_tarifa_rejistu, kor_foun
from django.urls import reverse


def password_foun():
    """Password aleatóriu ba driver ida-idak (letra no númeru, la iha karakter ne'ebé fasil sala: 0/o, 1/l/i)."""
    letra = 'abcdefghjkmnpqrstuvwxyz23456789'
    return ''.join(secrets.choice(letra) for _ in range(10))


def password_inisial():
    """Password inisiál driver foun / reset: DRIVER_PASSWORD_BASE (.env) se iha, se lae aleatóriu.
    Driver tenke troka uluk molok loke dashboard (troka_password = True)."""
    return settings.DRIVER_PASSWORD_BASE or password_foun()


def _rai_driver(form, ativu):
    """Kria konta (login = email, password inisiál aleatóriu) + grupu Driver + dadus tb_driver ho kór mapa úniku.
    ativu=False: driver rejistu rasik, konta sei ativa bainhira admin aprova.
    driver.password_inisial = password ne'ebé hatudu dala ida de'it ba admin (la rai iha ne'ebé de'it)."""
    password = password_inisial()
    with transaction.atomic():
        user = User.objects.create_user(
            username=form.cleaned_data['email'],
            email=form.cleaned_data['email'],
            password=password,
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
    driver.password_inisial = password
    return driver


def _gurda_kareta_taksi(driver, lista):
    """Kareta tambahan taksi (#2..#N): atualiza ona ka kria foun; hamoos ne'ebé la iha iha lista.
    Kareta ne'ebé hamoos iha klaran: kareta tuir mai hetan numeru foun (husi 'orijinal' = numeru uluk)."""
    existing = {k.numero: k for k in driver.kareta_tambahan.all()}
    mantein = {dadus['orijinal'] for dadus in lista if dadus.get('orijinal')}
    driver.kareta_tambahan.exclude(numero__in=mantein).delete()
    # Orden numeru ki'ik ba boot: numeru foun sempre ki'ik ka hanesan, nune'e la kona (driver, numero)
    for dadus in sorted(lista, key=lambda d: d['numero']):
        kareta = existing.get(dadus.get('orijinal')) or tb_kareta_taksi(driver=driver)
        kareta.numero = dadus['numero']
        kareta.merek_kareta = dadus['merek']
        kareta.kadeira = dadus['kadeira']
        kareta.plat_kareta = dadus['plat']
        kareta.naran_dono = dadus['dono']
        kareta.foto_kareta = dadus['foto']
        kareta.dokumentu_kareta = dadus['dok']
        kareta.save()


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def driver_foun(request):
    """Superadmin/Admin/Staff rejistu driver (ativu kedas). Staff: driver iha nia munisípiu de'it."""
    mun = munisipiu_staff(request.user)
    if limita(request.user) and mun is None:
        messages.error(request, tradus('staff_seidauk_munisipiu'))
        return redirect('lista_driver')
    if request.method == 'POST':
        form = DriverForm(request.POST, request.FILES, munisipiu=mun)
        if form.is_valid():
            # Staff mós rejistu ativu kedas (driver iha nia munisípiu de'it, form la aseita munisípiu seluk)
            driver = _rai_driver(form, ativu=True)
            tb_log.rai(request, 'driver_foun', f'Driver foun: {driver.email}')
            # Password aleatóriu: hatudu dala ida de'it ba admin/staff atu fó ba driver
            messages.warning(request, f"{tradus('password_driver_foun')} {driver.email}: {driver.password_inisial}")
            messages.success(request, 'driver_rejistu_ok')
            # Registu tenki hatama deposito uluk, depois ba lista Driver
            return redirect(reverse('depozitu_tambah', args=[driver.pk]) + '?ba=registu')
    else:
        form = DriverForm(munisipiu=mun)
    return render(request, 'Ojek/driver_form.html', {
        'form': form, 'kareta_initial': form.kareta_initial(), 'maks_kareta': MAKS_KARETA, 'maks_kadeira': MAKS_KADEIRA,
        'tarifa_rejistu': dadus_tarifa_rejistu(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
def driver_edit(request, pk):
    instance = driver_ka_404(request.user, pk)      # Staff: driver munisípiu nian de'it
    mun = munisipiu_staff(request.user)
    if request.method == 'POST':
        form = DriverForm(request.POST, request.FILES, instance=instance, munisipiu=mun)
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
        form = DriverForm(instance=instance, munisipiu=mun)
    return render(request, 'Ojek/driver_form.html', {
        'form': form, 'instance': instance, 'kareta_initial': form.kareta_initial(), 'maks_kareta': MAKS_KARETA,
        'maks_kadeira': MAKS_KADEIRA,
        'tarifa_rejistu': dadus_tarifa_rejistu(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def driver_aprova(request, pk):
    driver = driver_ka_404(request.user, pk)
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
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def driver_hapus(request, pk):
    """Hamoos driver ho nia konta (login), pedidu/viajen no foto/dokumentu. Staff: munisípiu nian de'it."""
    driver = driver_ka_404(request.user, pk)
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
@allowed_users(allowed_roles=GRUPU_INTERNU)
@require_POST
def driver_reset_password(request, pk):
    driver = driver_ka_404(request.user, pk)
    password = password_inisial()
    driver.user.set_password(password)
    driver.user.save(update_fields=['password'])
    driver.troka_password = True          # password husi admin: driver tenke troka fali
    driver.save(update_fields=['troka_password'])
    tb_log.rai(request, 'driver_reset_pw', f'Reset password driver: {driver.email}')
    # Password foun aleatóriu: hatudu dala ida de'it ba admin atu fó ba driver
    messages.warning(request, f"{tradus('password_reset_ok')} {driver.email}: {password}")
    return redirect('driver_admin_detail', pk=pk)


@login_required
@allowed_users(allowed_roles=GRUPU_INTERNU + [DRIVER])
def driver_status(request, pk=None):
    """Driver ubah status sendiri; Superadmin/Admin/Staff bisa ubah status driver mana pun."""
    internu = grupu_user(request.user) != DRIVER
    if internu:
        instance = driver_ka_404(request.user, pk)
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
@allowed_users(allowed_roles=[DRIVER])
@require_POST
def driver_foto(request):
    """Driver troka nia foto profile rasik (kliente haree foto ne'e; kartaun driver mós uza)."""
    form = FotoDriverForm(request.POST, request.FILES, instance=request.user.driver)
    if form.is_valid():
        form.save()
        tb_log.rai(request, 'driver_foto', 'Driver troka foto profile')
        messages.success(request, 'foto_driver_ok')
    else:
        messages.error(request, 'foto_driver_erro')
    return redirect('driver_dashboard')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tarifa_km(request):
    """Tarifa Motor: Admin hatama tarifa tuir KM ba Motor Boot no Motor Kiik. Modu otomátiku (folin 1 km + aumenta)
    ka manuál (folin 1 km, 2 km... + aumenta kada km tan depois km ikus). Kareta: menu Tarifa Kareta (tuir merek)."""
    kategoria_motor = [(jenis, naran) for jenis, naran in KATEGORIA_TARIFA if jenis != 'taksi']
    if request.method == 'POST':
        formularius = [TarifaKmForm(request.POST, jenis=jenis) for jenis, _ in kategoria_motor
                       if f'{jenis}-modu' in request.POST]
        if all(form.is_valid() for form in formularius):
            for form in formularius:
                form.save()
            tb_log.rai(request, 'tarifa', 'Tarifa Motor')
            messages.success(request, 'tarifa_km_rai_ok')
            return redirect('tarifa_km')
    else:
        formularius = []
        for jenis, _ in kategoria_motor:
            aumenta = tb_tarifa_aumenta.objects.filter(jenis_kendaraan=jenis).first()
            km1 = tb_tarifa_km.objects.filter(jenis_kendaraan=jenis, km=1).first()
            formularius.append(TarifaKmForm(jenis=jenis, initial={
                'modu': aumenta.modu if aumenta else 'manual',
                'folin_hahu': km1.folin if km1 else None,
                'aumenta': aumenta.folin_kada_km if aumenta else 0,
                'km_hahu': aumenta.km_hahu if aumenta else 1,
                'metru_hahu': int(aumenta.km_hahu * 1000) if aumenta else 1000,   # 0.50 km = 500 m
                'pasu_metru': aumenta.pasu_metru if aumenta else 1000,
            }))
    # Modu (otomátiku / manuál) ba hatudu seksaun ne'ebé tuir iha template
    seksaun = [{'jenis': form.jenis, 'form': form, 'lista': form.folin_lista(), 'modu': form['modu'].value()}
               for form in formularius]
    return render(request, 'Ojek/tarifa_km.html', {
        'seksaun': seksaun, 'maks_km': MAKS_KM_TARIFA,
        'komisaun_lista': tb_komisaun.objects.all(), 'form_komisaun': KomisaunForm(),
    })


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def komisaun_tambah(request):
    """Tambah regra kurangu aplikasi (kada jenis kendaraan ida de'it)."""
    if request.method == 'POST':
        form = KomisaunForm(request.POST)
        if form.is_valid():
            komisaun = form.save()
            tb_log.rai(request, 'komisaun', str(komisaun))
            messages.success(request, 'komisaun_rai_ok')
            return redirect('tarifa_km')
    else:
        form = KomisaunForm()
    return render(request, 'Ojek/komisaun_form.html', {'form': form})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def komisaun_edit(request, pk):
    instance = get_object_or_404(tb_komisaun, pk=pk)
    if request.method == 'POST':
        form = KomisaunForm(request.POST, instance=instance)
        if form.is_valid():
            komisaun = form.save()
            tb_log.rai(request, 'komisaun', str(komisaun))
            messages.success(request, 'komisaun_rai_ok')
            return redirect('tarifa_km')
    else:
        form = KomisaunForm(instance=instance)
    return render(request, 'Ojek/komisaun_form.html', {'form': form, 'instance': instance})


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def komisaun_hamoos(request, pk):
    komisaun = get_object_or_404(tb_komisaun, pk=pk)
    komisaun.delete()
    tb_log.rai(request, 'komisaun', f'{komisaun} (hamoos)')
    messages.success(request, 'komisaun_hamoos_ok')
    return redirect('tarifa_km')


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def tempu_simu(request):
    """Admin hatama minutu driver tenke simu pedidu. Liu minutu ne'e: pedidu pasa ba driver besik seluk."""
    instance = tb_tempu_simu.atual()
    if request.method == 'POST':
        form = TempuSimuForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            tb_log.rai(request, 'tempu_simu', f'Tempu simu pedidu: minutu {instance.minutu}')
            messages.success(request, 'tempu_simu_rai_ok')
            return redirect('tempu_simu')
    else:
        form = TempuSimuForm(instance=instance)
    return render(request, 'Ojek/tempu_simu.html', {'form': form})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def kontaktu_website(request):
    """Admin hatama telefone, email no fatin LIMORIDE ne'ebé hatudu iha landing page (topbar no rodapé)."""
    instance = tb_kontaktu.atual()
    if request.method == 'POST':
        form = KontaktuForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            tb_log.rai(request, 'kontaktu_website', f'Kontaktu website: {instance.telefone} / {instance.email}')
            messages.success(request, 'kontaktu_rai_ok')
            return redirect('kontaktu_website')
    else:
        form = KontaktuForm(instance=instance)
    return render(request, 'Ojek/kontaktu_website.html', {'form': form})


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def multa_kansela(request):
    """Admin hatama multa kansela kada jenis kendaraan (Motor no Kareta): kliente ka driver ne'ebé kansela
    depois driver simu ona pedidu. Driver: kurangu husi depozitu. Kliente: deve, selu iha viajen tuir mai."""
    instansia = [tb_multa_kansela.objects.get_or_create(jenis_kendaraan=jenis)[0] for jenis, _ in JENIS_KENDARAAN]
    if request.method == 'POST':
        formularius = [MultaKanselaForm(request.POST, instance=i, prefix=i.jenis_kendaraan) for i in instansia]
        if all(form.is_valid() for form in formularius):
            for form in formularius:
                form.save()
            messages.success(request, 'multa_kansela_rai_ok')
            return redirect('multa_kansela')
    else:
        formularius = [MultaKanselaForm(instance=i, prefix=i.jenis_kendaraan) for i in instansia]
    seksaun = [{'jenis': form.instance.jenis_kendaraan, 'form': form} for form in formularius]
    return render(request, 'Ojek/multa_kansela.html', {'seksaun': seksaun})
