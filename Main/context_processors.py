import hashlib
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone

from account.decorators import GRUPU_INTERNU, GRUPU_KELOLA, OWNER, SUPERADMIN, grupu_user
from .lian import LISTA_LIAN, LIAN_BASE
from .middleware import tenke_troka_password


ARKIVU_ASET = ('css/tulahau.css', 'css/tema-nakukun.css', 'css/landing.css', 'js/mapa.js', 'js/chat.js',
               'img/logo-limoride.png')   # file hotu ne'ebé uza ?v={{ aset_versi }}
_versi_cache = {}


def versi_aset():
    """Hash badak husi isi CSS/JS: URL troka bainhira file troka, nune'e browser (telemóvel/PWA) la uza CSS antigu."""
    kunci = []
    for rel in ARKIVU_ASET:
        try:
            s = (Path(settings.BASE_DIR) / 'static' / rel).stat()
            kunci.append((rel, s.st_mtime_ns, s.st_size))
        except OSError:
            kunci.append((rel, 0, 0))
    kunci = tuple(kunci)
    if _versi_cache.get('kunci') != kunci:
        h = hashlib.md5()
        for rel, _, _ in kunci:
            try:
                h.update((Path(settings.BASE_DIR) / 'static' / rel).read_bytes())
            except OSError:
                pass
        _versi_cache.update(kunci=kunci, nilai=h.hexdigest()[:8])
    return _versi_cache['nilai']


def _staff_munisipiu(user):
    from Ojek.munisipiu_staff import munisipiu_staff
    return munisipiu_staff(user)


def _nada(user, group):
    """Nada notifikasaun ne'ebé kliente/driver hili (default klasiku/sinu). Layout tau iha <body data-nada-...>."""
    if group not in ('Kliente', 'Driver'):
        return {'nada_pedidu': 'klasiku', 'nada_chat': 'sinu'}
    from account.models import tb_nada
    nada = tb_nada.objects.filter(user=user).first()
    return {'nada_pedidu': nada.nada_pedidu if nada else 'klasiku', 'nada_chat': nada.nada_chat if nada else 'sinu'}


def _menu_chat(user, group):
    if group not in ('Kliente', 'Driver'):
        return False
    from Ojek.chat import menu_chat_hatudu
    return menu_chat_hatudu(user)


def _peta_google(request):
    if not (settings.GOOGLE_TILES_KEY_WEB or settings.MAPBOX_TOKEN):
        return None
    from .google_mapa import peta_konfig
    konfig = peta_konfig('web', request.get_host())
    return konfig if konfig.get('google') else None


def lian(request):
    kodigu = request.session.get('lian', LIAN_BASE)
    group = grupu_user(request.user)
    # Notifikasaun staff: kliente rejistu foun (loron 7 nia laran) ne'ebé seidauk konfirma kodigu
    kliente_foun = 0
    if group in GRUPU_INTERNU:
        kliente_foun = User.objects.filter(
            groups__name='Kliente', last_login__isnull=True,
            date_joined__gte=timezone.now() - timedelta(days=7)).count()
    # Driver: notifikasaun seidauk lee (badge iha menu okos 'Notifikasaun')
    notif_driver_foun = 0
    if group == 'Driver' and hasattr(request.user, 'driver'):
        notif_driver_foun = request.user.driver.notifikasaun.filter(lee_ona=False).count()
    return {
        'aset_versi': versi_aset(),
        'google_mapa': bool(settings.GOOGLE_MAPS_KEY),     # buka / naran / km liu husi server (Google)
        'peta_google': _peta_google(request),            # satelite / mapa Google (mapa.js kriaMapa)
        'kliente_foun': kliente_foun,
        'notif_driver_foun': notif_driver_foun,
        'lian_ativu': kodigu,
        'lista_lian': LISTA_LIAN,
        'group': group,
        'zona': getattr(request, 'zona', 'klien'),
        'internu': group in GRUPU_INTERNU,       # Superadmin / Admin / Staff
        'bele_kelola': group in GRUPU_KELOLA,    # Superadmin / Admin
        # Staff: munisípiu ne'ebé nia kaer (driver, depozitu, mapa no relatoriu munisípiu ne'e de'it)
        'staff_munisipiu': _staff_munisipiu(request.user) if group == 'Staff' else None,
        'superadmin': group == SUPERADMIN,
        'owner': group == OWNER,
        **_nada(request.user, group),
        'menu_chat': _menu_chat(request.user, group),   # Kliente/Driver: menu chat mosu de'it se iha order
        # Driver seidauk troka password husi admin: menu no butaun la ativu (Layout body class)
        'tenke_troka_pw': group == 'Driver' and tenke_troka_password(request.user),
        **_koin(group),
        **_komentariu(group),
    }


def _koin(group):
    """Menu Premiu: kliente / driver haree de'it se admin ativa; admin haree total premiu hein entrega."""
    if group not in ('Kliente', 'Driver') and group not in GRUPU_KELOLA:
        return {}
    from Ojek.models import tb_koin_konfig, tb_premiu_hetan
    if group in GRUPU_KELOLA:
        return {'koin_troka_foun': tb_premiu_hetan.objects.filter(status='pendente').count()}
    return {'koin_ativu': tb_koin_konfig.objects.filter(pk=1, ativu=True).exists()}


def _komentariu(group):
    """Admin / Staff: total komentáriu foun (badge iha menu Komentáriu)."""
    if group not in GRUPU_INTERNU:
        return {}
    from Ojek.models import tb_komentariu
    return {'komentariu_foun': tb_komentariu.objects.filter(status='foun').count()}
