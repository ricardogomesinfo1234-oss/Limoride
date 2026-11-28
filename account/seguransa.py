"""Ferramenta seguransa: IP kliente loos (iha proxy PythonAnywhere) no limite tentativa."""
import time

from django.conf import settings
from django.contrib.auth.models import User
from django.core import signing
from django.core.cache import cache


def ip_kliente(request):
    """IP loos husi header proxy (PythonAnywhere hatama X-Real-IP). Local: REMOTE_ADDR.
    Header uza de'it bainhira DEBUG=False (iha laptop ema bele fo header ne'e rasik)."""
    if not settings.DEBUG:
        ip = request.META.get('HTTP_X_REAL_IP')
        if not ip:
            ip = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
        if ip:
            return ip
    return request.META.get('REMOTE_ADDR') or ''


KOOKIE_PERANGKAT = 'tl_perangkat'
PERANGKAT_SEGUNDU = 2 * 365 * 24 * 60 * 60
KOOKIE_SAI = 'tl_sai'      # kliente klik logout: tenke konfirma kodigu fali


def tau_perangkat(response, user):
    """Perangkat ne'e hatene kliente ida ona (kookie asina, tinan 2): depois logout/instala fali la husu naran + email
    fali, ba pájina kodigu de'it."""
    response.set_cookie(
        KOOKIE_PERANGKAT, signing.dumps(user.pk, salt='perangkat'), max_age=PERANGKAT_SEGUNDU,
        httponly=True, secure=not settings.DEBUG, samesite='Lax')
    return response


def kliente_perangkat(request):
    """Kliente ne'ebé rejistu ona iha perangkat ne'e (husi kookie asina), ka None."""
    nilai = request.COOKIES.get(KOOKIE_PERANGKAT)
    if not nilai:
        return None
    try:
        pk = signing.loads(nilai, salt='perangkat', max_age=PERANGKAT_SEGUNDU)
    except signing.BadSignature:
        return None
    return User.objects.filter(pk=pk, is_active=True, groups__name='Kliente').first()


def konta_tentativa(kunci, segundu, tambah=True):
    """Kontador janela fixu: reset kada 'segundu'. Cache.incr la uza (FileBasedCache reset prazu ba 5 minutu
    kada incr, nune'e kontador la hotu nunka). Fila total tentativa iha janela ne'e."""
    sekarang = time.time()
    n, mulai = cache.get(kunci) or (0, sekarang)
    if sekarang - mulai >= segundu:
        n, mulai = 0, sekarang
    if tambah:
        n += 1
        cache.set(kunci, (n, mulai), timeout=max(1, int(segundu - (sekarang - mulai)) + 1))
    return n


def liu_limite(request, naran, maks, segundu, konta=True):
    """True se IP ne'e liu ona 'maks' tentativa iha 'segundu' nia laran. konta=True: tentativa ida ne'e konta."""
    kunci = f'limite:{naran}:{ip_kliente(request)}'
    if konta_tentativa(kunci, segundu, tambah=False) >= maks:
        return True
    if konta:
        konta_tentativa(kunci, segundu)
    return False


def email_reservadu(email):
    """True se email ne'e email sistema nian (settings.EMAIL_RESERVADU): la bele rejistu hanesan kliente/driver/staff."""
    return (email or '').strip().lower() in settings.EMAIL_RESERVADU
