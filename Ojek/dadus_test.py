"""Dadus Test (Admin): kria / hamoos driver test (Kareta 5-7-12 kadeira, Motor Kiik, Motor Boot) no kliente test
ho butaun,
no haree tarifa ne'ebé sistema uza ba kareta test ida-idak (1, 5, 10 km). Komandu
`kria_driver_kareta_test` uza funsaun hanesan."""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.core import signing
from django.core.cache import cache
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.decorators import GRUPU_KELOLA, allowed_users
from account.models import tb_kliente, tb_kodigu, tb_log
from Main.lian import tradus
from .depozitu import aumenta_depozitu, garante_depozitu
from .distansia import folin_tuir_tabela, tabela_tarifa, tarifa_kareta_ba
from .Fviews import password_foun
from .mapa_driver import ONLINE_SEGUNDU
from .models import kategoria_tarifa, tb_driver, tb_kareta_taksi, tb_munisipiu

KM_TEST = [1, 2, 3, 5, 10]        # distánsia ezemplu ba tabela tarifa
SALDO_TEST = Decimal('50')

# Driver test: kareta #1 hela iha tb_driver; kareta #2.. iha tb_kareta_taksi
DRIVER_TEST = {
    'kareta': {
        'naran': 'Driver Kareta Test', 'email': 'driver.kareta.test@limoride.tl',
        'jenis': 'taksi', 'tipu_motor': 'kiik', 'merek': 'Toyota Agya', 'kadeira': 5, 'plat': 'TEST-K1',
        'lat': -8.5569, 'lng': 125.5603,
        'kareta_tambahan': [
            {'numero': 2, 'merek': 'Toyota Avanza', 'kadeira': 7, 'plat': 'TEST-K2'},
            {'numero': 3, 'merek': 'Toyota Hiace', 'kadeira': 12, 'plat': 'TEST-K3'},
        ],
    },
    'motor_kiik': {
        'naran': 'Driver Motor Kiik Test', 'email': 'driver.motor.kiik.test@limoride.tl',
        'jenis': 'ojek', 'tipu_motor': 'kiik', 'merek': 'Honda Beat', 'kadeira': None, 'plat': 'TEST-M1',
        'lat': -8.5590, 'lng': 125.5740, 'kareta_tambahan': [],
    },
    'motor_boot': {
        'naran': 'Driver Motor Boot Test', 'email': 'driver.motor.boot.test@limoride.tl',
        'jenis': 'ojek', 'tipu_motor': 'boot', 'merek': 'Yamaha NMAX', 'kadeira': None, 'plat': 'TEST-M2',
        'lat': -8.5530, 'lng': 125.5680, 'kareta_tambahan': [],
    },
}


KLIENTE_TEST = {'naran': 'Kliente Test', 'email': 'kliente.test@limoride.tl', 'telefone': '77000001'}


def kliente_test():
    return User.objects.filter(username=KLIENTE_TEST['email'], groups__name='Kliente').first()


def kria_kliente_test():
    """Kria ka atualiza kliente test (grupu Kliente + telefone). Login kliente = email + kodigu (haree kodigu_kliente_test)."""
    with transaction.atomic():
        user, _ = User.objects.get_or_create(username=KLIENTE_TEST['email'], defaults={'email': KLIENTE_TEST['email']})
        user.email = KLIENTE_TEST['email']
        user.first_name = KLIENTE_TEST['naran']
        user.is_active = True
        user.set_unusable_password()
        user.save()
        user.groups.add(Group.objects.get_or_create(name='Kliente')[0])
        tb_kliente.objects.update_or_create(user=user, defaults={
            'nasaun': 'Timor-Leste', 'kodigu_nasaun': '+670', 'numeru_telefone': KLIENTE_TEST['telefone']})
    return user


def kodigu_kliente_test():
    """Kodigu login foun ba kliente test (email test la iha duni, entaun kodigu hatudu iha pájina Dadus Test).
    Kodigu ativu = sistema la haruka kodigu foun bainhira kliente hakerek email iha app / web."""
    user = kliente_test()
    return tb_kodigu.kria(user) if user else None


def _dadus(tipu):
    dadus = DRIVER_TEST.get(tipu)
    if dadus is None:
        raise Http404
    return dadus


def driver_test(tipu):
    return tb_driver.objects.filter(email=_dadus(tipu)['email']).first()


def kria_driver_test(tipu):
    """Kria ka atualiza driver test (bele halai dala barak, la duplika). Retorna (driver, password foun)."""
    d = _dadus(tipu)
    password = password_foun()
    with transaction.atomic():
        user, _ = User.objects.get_or_create(username=d['email'], defaults={'email': d['email']})
        user.email = d['email']
        user.first_name = d['naran']
        user.is_active = True
        user.set_password(password)
        user.save()
        user.groups.add(Group.objects.get_or_create(name='Driver')[0])

        driver = tb_driver.objects.filter(user=user).first() or tb_driver(user=user)
        driver.naran_kompletu = d['naran']
        driver.data_moris = date(1990, 1, 1)
        driver.municipiu = tb_munisipiu.objects.filter(nome__iexact='Dili').first()
        driver.hela_fatin = 'Dili'
        driver.email = d['email']
        driver.numeru_telefone = '77000000'
        driver.jenis_kendaraan = d['jenis']
        driver.tipu_motor = d['tipu_motor']
        driver.merek_motor = driver.naran_motor = d['merek']
        driver.plat_motor = d['plat']
        driver.tipu_sim = 'A2'
        if d['jenis'] == 'taksi':
            driver.merek_kareta = d['merek']
            driver.naran_dono_kareta = d['naran']
            driver.kadeira_kareta = d['kadeira']
        driver.status = 'aktivu'
        driver.latitude, driver.longitude = d['lat'], d['lng']
        driver.lokasaun_data = timezone.now()
        driver.troka_password = False
        driver.save()

        numeru = [k['numero'] for k in d['kareta_tambahan']]
        driver.kareta_tambahan.exclude(numero__in=numeru).delete()
        for k in d['kareta_tambahan']:
            tb_kareta_taksi.objects.update_or_create(
                driver=driver, numero=k['numero'],
                defaults={'merek_kareta': k['merek'], 'kadeira': k['kadeira'], 'plat_kareta': k['plat'],
                          'naran_dono': d['naran'], 'dokumentu_kareta': 'test/stnk.pdf'})

        if garante_depozitu(driver).saldo < Decimal('10'):
            aumenta_depozitu(driver, SALDO_TEST)
    return driver, password


def hamoos_driver_test(tipu):
    """Hamoos konta + driver test (pedidu, depozitu, kareta mós hamoos tuir CASCADE)."""
    return User.objects.filter(username=_dadus(tipu)['email']).delete()[0] > 0


def online_driver_test(tipu):
    """Driver test online agora (GPS = agora iha Dili) atu kliente haree iha mapa minutu 3 nia laran."""
    driver = driver_test(tipu)
    if driver is None:
        return False
    d = _dadus(tipu)
    driver.status = 'aktivu'
    driver.latitude, driver.longitude, driver.lokasaun_data = d['lat'], d['lng'], timezone.now()
    driver.save(update_fields=['status', 'latitude', 'longitude', 'lokasaun_data'])
    return True


def _veikulu(tipu):
    """Lista veíkulu driver test ho tarifa ne'ebé sistema uza (naran kategoria + folin 1/5/10 km)."""
    d = _dadus(tipu)
    if d['jenis'] == 'taksi':
        lista = [{'numero': 1, 'merek': d['merek'], 'kadeira': d['kadeira'], 'plat': d['plat']}] + d['kareta_tambahan']
        rezultadu = []
        for k in lista:
            naran, tabela = tarifa_kareta_ba(k['merek'], k['kadeira'])
            rezultadu.append({**k, 'tarifa': naran or tradus('tarifa_jeral_kareta'),
                              'folin': [folin_tuir_tabela(km, tabela) for km in KM_TEST]})
        return rezultadu
    kategoria = kategoria_tarifa(d['jenis'], d['tipu_motor'])
    tabela = tabela_tarifa(kategoria)
    return [{'numero': 1, 'merek': d['merek'], 'kadeira': None, 'plat': d['plat'],
             'tarifa': tradus('kategoria_' + kategoria),
             'folin': [folin_tuir_tabela(km, tabela) for km in KM_TEST]}]


@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def dadus_test(request):
    agora = timezone.now()
    lista = []
    for tipu, d in DRIVER_TEST.items():
        driver = driver_test(tipu)
        online = bool(driver and driver.lokasaun_data
                      and (agora - driver.lokasaun_data).total_seconds() <= ONLINE_SEGUNDU)
        saldo = driver.depozitu.saldo if driver and hasattr(driver, 'depozitu') else None
        lista.append({'tipu': tipu, 'dadus': d, 'driver': driver, 'online': online, 'saldo': saldo,
                      'veikulu': _veikulu(tipu)})
    kliente = kliente_test()
    return render(request, 'Ojek/dadus_test.html', {
        'lista': lista, 'km_test': KM_TEST, 'kliente_dadus': KLIENTE_TEST, 'kliente': kliente,
        'kliente_pedidu': kliente.pedidu.count() if kliente else 0, 'kodigu_minutu': settings.KODIGU_VALIDU_MINUTU})


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def dadus_test_kria(request, tipu):
    driver, password = kria_driver_test(tipu)
    tb_log.rai(request, 'dadus_test', f'Kria driver test: {driver.email}')
    # Password foun: hatudu dala ida de'it (kria fali = password foun)
    messages.warning(request, f"{tradus('dadus_test_login')} {driver.email} / Password: {password}")
    messages.success(request, 'dadus_test_kria_ok')
    return redirect('dadus_test')


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def dadus_test_hamoos(request, tipu):
    if hamoos_driver_test(tipu):
        tb_log.rai(request, 'dadus_test', f"Hamoos driver test: {_dadus(tipu)['email']}")
        messages.success(request, 'dadus_test_hamoos_ok')
    return redirect('dadus_test')


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def dadus_test_online(request, tipu):
    if online_driver_test(tipu):
        messages.success(request, 'dadus_test_online_ok')
    return redirect('dadus_test')


@require_POST
@login_required
@allowed_users(allowed_roles=GRUPU_KELOLA)
def dadus_test_kliente(request, aksaun):
    """Kliente test: kria (ka reset), kodigu login foun, ka hamoos."""
    if aksaun == 'kria':
        kria_kliente_test()
        tb_log.rai(request, 'dadus_test', f"Kria kliente test: {KLIENTE_TEST['email']}")
        messages.success(request, 'dadus_test_kliente_ok')
    elif aksaun == 'kodigu':
        kodigu = kodigu_kliente_test()
        if kodigu:
            tb_log.rai(request, 'dadus_test', f"Kodigu login kliente test: {KLIENTE_TEST['email']}")
            messages.warning(request, f"{tradus('dadus_test_kodigu')} {KLIENTE_TEST['email']}: {kodigu} "
                                      f"({settings.KODIGU_VALIDU_MINUTU} min)")
    elif aksaun == 'loke':
        # Loke pájina kliente (tab foun) ho konta kliente test, la presiza kodigu email
        user = kliente_test() or kria_kliente_test()
        token = signing.dumps(user.pk, salt=SALT_TAMA)
        tb_log.rai(request, 'dadus_test', f"Loke pájina kliente test: {KLIENTE_TEST['email']}")
        return redirect(_url_klien(request, reverse('dadus_test_tama', args=[token])))
    elif aksaun == 'hamoos':
        if User.objects.filter(username=KLIENTE_TEST['email'], groups__name='Kliente').delete()[0]:
            tb_log.rai(request, 'dadus_test', f"Hamoos kliente test: {KLIENTE_TEST['email']}")
            messages.success(request, 'dadus_test_hamoos_ok')
    else:
        raise Http404
    return redirect('dadus_test')


SALT_TAMA = 'dadus_test_tama'
TAMA_SEGUNDU = 120      # link loke pájina kliente test validu minutu 2, uza dala ida de'it


def _url_klien(request, path):
    """URL zona kliente husi painel: '/painel/...' -> '/...', 'painel.host' -> 'host', porta 8001 -> 8000."""
    from Main.zona import JALUR_PAINEL
    if path.startswith(JALUR_PAINEL + '/'):
        path = path[len(JALUR_PAINEL):]
    host = request.get_host()
    if getattr(settings, 'ZONA_FIXU', '') != 'jalur' and getattr(settings, 'ZONA_PISAH', True):
        if host.lower().startswith(settings.PREFIX_PAINEL):
            host = host[len(settings.PREFIX_PAINEL):]
        elif host.endswith(':' + settings.PORTA_PAINEL):
            host = host[:-len(settings.PORTA_PAINEL)] + '8000'
    return f'{request.scheme}://{host}{path}'


def dadus_test_tama(request, token):
    """Zona kliente: tama ho konta KLIENTE TEST de'it (token husi Admin, minutu 2, dala ida), depois ba mapa."""
    from account.views import tama_perangkat
    from account.seguransa import tau_perangkat
    try:
        pk = signing.loads(token, salt=SALT_TAMA, max_age=TAMA_SEGUNDU)
    except signing.BadSignature:
        raise Http404
    user = kliente_test()
    if user is None or user.pk != pk or not user.is_active or not cache.add(f'{SALT_TAMA}:{token}', 1, TAMA_SEGUNDU * 2):
        raise Http404
    tama_perangkat(request, user)
    return tau_perangkat(redirect('home'), user)
