"""API autentikasaun no komun (kliente no driver).
Kliente: rejistu / tama ho email -> kodigu 6 dígitu ba email -> token. Driver: email + password -> token.
Token: header 'Authorization: Token <token>' iha pedidu hotu tuir mai."""
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.db import transaction
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from account.decorators import DRIVER, KLIENTE, grupu_user
from account.forms import KlienteForm, TrokaPasswordForm
from account.models import tb_device, tb_kliente, tb_kodigu, tb_log, tb_notifikasaun_staff
from account.seguransa import email_reservadu, konta_tentativa, liu_limite
from account.views import _haruka_kodigu
from Main.kodigu_nasaun import NASAUN_KODIGU
from Main.lian import tradus
from Ojek.depozitu import driver_bloku
from Ojek.models import tb_depozitu
from Ojek.rankin import bintang, total_driver, total_kliente
from .erro import erro, erro_form
from .serializers import (DeviceSerializer, DriverLoginSerializer, KlienteKonfirmaSerializer, KlienteTamaSerializer,
                          naran_user, telefone_kliente, url_foto_driver)

TELEFONE_FOUN = 'api_telefone_foun:{}'     # telefone foun rai to'o kliente konfirma kodigu (cache)


def _token(user):
    return Token.objects.get_or_create(user=user)[0].key


def _kliente_email(email):
    user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
    if (user is None or not user.is_active or email_reservadu(email)
            or not user.groups.filter(name=KLIENTE).exists()):
        return None
    return user


def _resposta_kodigu(email, user):
    """Resposta hanesan ba email iha/la iha (ema la bele hatene email ida rejistu ona ka lae)."""
    return Response({
        'ok': True, 'email': email,
        'espera': tb_kodigu.sei_espera(user) if user else settings.KODIGU_ESPERA_SEGUNDU,
        'validu': tb_kodigu.segundu_sei(user) if user else settings.KODIGU_VALIDU_MINUTU * 60,
    })


def _email_falha(email, user):
    """Email kodigu la sai. KODIGU_HATUDU_PAINEL=1: kodigu hatudu iha Lista Kliente (painel) -> app ba ekran kodigu
    nafatin ho mensajem 'husu kodigu ba Admin/Staff'. Lae: erro 503 (hanesan uluk)."""
    if not settings.KODIGU_HATUDU_PAINEL:
        return erro('email_kodigu_falha', 503)
    resposta = _resposta_kodigu(email, user)
    resposta.data.update({'email_falha': True, 'mensajem': tradus('kodigu_husu_admin')})
    return resposta


def _haruka_se_presiza(user):
    """Haruka kodigu foun se seidauk iha kodigu ativu. False = email la sai."""
    if user and not tb_kodigu.segundu_sei(user):
        return _haruka_kodigu(user)
    return True


# ---------- Kliente ----------

@api_view(['GET'])
@permission_classes([AllowAny])
def nasaun_lista(request):
    """Lista kodigu telefone nasaun ba formuláriu rejistu (Timor-Leste uluk)."""
    return Response({'nasaun': [{'naran': n, 'kodigu': k, 'iso': iso} for n, k, iso in NASAUN_KODIGU]})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def kliente_rejistu(request):
    """Rejistu kliente: naran kompletu, email, nasaun, numeru telefone -> kodigu ba email."""
    if liu_limite(request, 'rejistu', 10, 60 * 60):
        return erro('erro_limite', 429)
    form = KlienteForm(request.data)
    if not form.is_valid():
        return erro_form(form)
    email = form.cleaned_data['email']
    telefone = {'nasaun': form.cleaned_data['nasaun'], 'kodigu_nasaun': form.kodigu_nasaun,
                'numeru_telefone': form.cleaned_data['numeru_telefone']}
    user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
    if user is None:
        with transaction.atomic():
            user = User.objects.create_user(username=email, email=email,
                                            first_name=form.cleaned_data['naran_kompletu'][:150])
            user.groups.add(Group.objects.get_or_create(name=KLIENTE)[0])
            tb_notifikasaun_staff.objects.create(kliente=user)
            tb_kliente.objects.create(user=user, **telefone)
    elif not user.groups.filter(name=KLIENTE).exists() or not user.is_active:
        return _resposta_kodigu(email, None)        # konta seluk: resposta palsu (la haruka kodigu)
    else:
        cache.set(TELEFONE_FOUN.format(user.pk), telefone, 30 * 60)   # rai depois kodigu loos de'it
    if not _haruka_se_presiza(user):
        return _email_falha(email, user)
    return _resposta_kodigu(email, user)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def kliente_tama(request):
    """Kliente iha konta ona (telemovel foun): email -> kodigu ba email."""
    if liu_limite(request, 'tama', 10, 60 * 60):
        return erro('erro_limite', 429)
    s = KlienteTamaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    email = s.validated_data['email']
    user = _kliente_email(email)
    if user and not _haruka_se_presiza(user):
        return _email_falha(email, user)
    return _resposta_kodigu(email, user)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def kliente_haruka_fali(request):
    """Haruka kodigu foun (depois segundu 60)."""
    s = KlienteTamaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    email = s.validated_data['email']
    user = _kliente_email(email)
    if user is None:
        return _resposta_kodigu(email, None)
    if tb_kodigu.sei_espera(user) or liu_limite(request, 'haruka_fali', 10, 60 * 60):
        return erro('kodigu_hein', 429)
    if not _haruka_kodigu(user):
        return _email_falha(email, user)
    if not request.data.get('auto'):        # auto = aplikasaun haruka rasik bainhira kodigu hotu: la notifika staff
        tb_notifikasaun_staff.objects.create(jenis='kodigu', kliente=user)
    return _resposta_kodigu(email, user)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def kliente_konfirma(request):
    """Kodigu loos -> token (kliente la presiza tama fali iha telemovel ne'e)."""
    if liu_limite(request, 'konfirma', 30, 15 * 60):
        return erro('erro_limite', 429)
    s = KlienteKonfirmaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    user = _kliente_email(s.validated_data['email'])
    if user is None or not tb_kodigu.verifika(user, s.validated_data['kodigu']):
        return erro('erro_kodigu', 400, 'kodigu_sala')
    telefone = cache.get(TELEFONE_FOUN.format(user.pk))
    if telefone:
        tb_kliente.objects.update_or_create(user=user, defaults=telefone)
        cache.delete(TELEFONE_FOUN.format(user.pk))
    tb_log.rai(request, 'login_kliente', 'Kliente tama (app)', user=user)
    return Response({'token': _token(user), 'rola': 'kliente', 'user': _ime_dict(request, user)})


# ---------- Driver ----------

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def driver_login(request):
    """Driver: email + password (hanesan painel). Limite tentativa sala; driver de'it."""
    s = DriverLoginSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    email = s.validated_data['email'].strip().lower()
    kunci = f'login_sala:app:{email}'
    if konta_tentativa(kunci, settings.LOGIN_BLOKU_SEGUNDU, tambah=False) >= settings.LOGIN_TENTATIVA_MAKS:
        return erro('erro_limite', 429)
    user = authenticate(request._request, username=email, password=s.validated_data['password'])
    if user is None or grupu_user(user) != DRIVER or not hasattr(user, 'driver'):
        konta_tentativa(kunci, settings.LOGIN_BLOKU_SEGUNDU)
        tb_log.rai(request, 'login_sala', 'Login sala (app driver)', naran=email[:150])
        return erro('login_sala', 400, 'login_sala')
    cache.delete(kunci)
    tb_log.rai(request, 'login', 'Login Driver (app)', user=user)
    return Response({'token': _token(user), 'rola': 'driver', 'user': _ime_dict(request, user)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def troka_password(request):
    """Driver troka password (obrigatoriu bainhira admin foin kria / reset)."""
    form = TrokaPasswordForm(request.user, {
        'old_password': request.data.get('password_tuan', ''),
        'new_password1': request.data.get('password_foun', ''),
        'new_password2': request.data.get('password_foun2', request.data.get('password_foun', '')),
    })
    if not form.is_valid():
        return erro_form(form)
    form.save()
    driver = getattr(request.user, 'driver', None)
    if driver and driver.troka_password:
        driver.troka_password = False
        driver.save(update_fields=['troka_password'])
    tb_log.rai(request, 'troka_password', 'Troka password rasik (app)')
    return Response({'ok': True, 'mensajem': tradus('password_troka_ok')})


# ---------- Komun ----------

def _ime_dict(request, user):
    grupu = grupu_user(user)
    from Ojek.koin import koin_ativu
    dadus = {'id': user.pk, 'naran': naran_user(user), 'email': user.email,
             'rola': 'driver' if grupu == DRIVER else 'kliente',
             'koin_ativu': koin_ativu()}      # menu Koin mosu de'it se admin ativa
    if grupu == DRIVER:
        d = user.driver
        n = total_driver(d)
        dep = tb_depozitu.objects.filter(driver=d).first()
        dadus.update({
            'telefone': d.numeru_telefone, 'jenis': d.jenis_kendaraan, 'plat': d.plat_motor, 'kor': d.kor,
            'tipu_motor': d.tipu_motor if d.jenis_kendaraan == 'ojek' else '',
            'foto': url_foto_driver(request, d),
            'status': d.status, 'deskrisaun_halangan': d.deskrisaun_halangan,
            'saldo': float(dep.saldo) if dep else None, 'bloku': driver_bloku(d),
            'troka_password': d.troka_password, 'viajen_tinan': n, 'bintang': bintang(n),
        })
    else:
        from Ojek.multa import total_deve
        n = total_kliente(user)
        dadus.update({'telefone': telefone_kliente(user), 'viajen_tinan': n, 'bintang': bintang(n),
                      'multa_deve': float(total_deve(user))})
    return dadus


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ime(request):
    """Dadus uza-na'in ne'ebé tama (kliente ka driver)."""
    if grupu_user(request.user) not in (KLIENTE, DRIVER):
        return erro('api_la_bele', 403, 'la_bele')
    return Response(_ime_dict(request, request.user))


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def device(request):
    """Rai token Firebase (FCM) telemovel ne'e: notifikasaun pedidu/chat maske aplikasaun taka.
    DELETE {token}: hamoos (logout)."""
    if request.method == 'DELETE':
        tb_device.objects.filter(user=request.user, token=request.data.get('token', '')).delete()
        return Response({'ok': True})
    s = DeviceSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    app = 'driver' if grupu_user(request.user) == DRIVER else 'kliente'
    tb_device.objects.update_or_create(token=s.validated_data['token'], defaults={
        'user': request.user, 'platforma': s.validated_data['platforma'], 'app': app})
    return Response({'ok': True})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """Sai husi aplikasaun: hamoos token FCM telemovel ne'e (notifikasaun la tama tan). Token login rai iha
    telemovel seluk nafatin."""
    tb_device.objects.filter(user=request.user, token=request.data.get('device', '')).delete()
    tb_log.rai(request, 'logout', 'Logout (app)')
    return Response({'ok': True})
