"""Pisah aplikasaun iha zona rua husi domain/porta ida-idak:
  - 'klien'  : aplikasaun públiku ba kliente (rejistu + mapa + bokin) de'it.
  - 'painel' : aplikasaun interna ba Superadmin, Admin, Staff no Driver.

Zona hatene husi naran host (painel.localhost:8000) ka husi porta (localhost:8001).
URL ne'ebé la tuir zona simu 404 (la 403), nune'e ema la hatene iha pájina seluk.
"""
from django.conf import settings
from django.http import Http404, JsonResponse
from django.shortcuts import redirect
from django.urls import Resolver404, get_script_prefix, resolve, reverse, set_script_prefix

KLIEN = 'klien'
PAINEL = 'painel'

# Naran url ne'ebé bele asesu iha zona ida-idak. Ne'ebé la lista = 404 (fail-closed).
BELE_KLIEN = {
    'home', 'troka_lian', 'logout',
    'rejistu_kliente', 'tama_kliente', 'konfirma_kodigu', 'haruka_kodigu_fali',
    'mapa_json', 'driver_detail', 'bokin',
    'lista_pedidu', 'pedidu_detail', 'pedidu_json', 'pedidu_kansela', 'pedidu_kliente_json',
    'chat_json', 'chat_haruka', 'chat_arkivu', 'chat_lista', 'chat_pajina', 'chat_foun_json',
    'nada_konfigurasaun',
    'driver_online_kliente',
    'koin_hau', 'koin_foti',     # Premiu tuir fitun (kliente)
    'komentariu_hau', 'komentariu_foto',     # Komentáriu / keixa (kliente)
    'fatin_json', 'chat_hamoos', 'fatin_naran_json', 'distansia_json',
    'aplikasaun', 'aplikasaun_download',     # link download / update aplikasaun
    'dadus_test_tama',      # Admin loke pájina kliente ho konta kliente test (Ojek/dadus_test.py)
}
BELE_PAINEL = {
    'home', 'troka_lian', 'logout',
    'login', 'troka_password', 'login_hein', 'login_hein_json', 'login_konfirma',
    'mapa_json', 'lista_pedidu', 'pedidu_detail', 'pedidu_json',
    'chat_json', 'chat_haruka', 'chat_arkivu', 'chat_lista', 'chat_pajina', 'chat_foun_json',
    'nada_konfigurasaun',
    # Driver
    'driver_dashboard', 'driver_mapa', 'driver_mapa_hotu', 'driver_mapa_hotu_json', 'driver_notifikasaun', 'driver_lokasaun', 'driver_gps_erro', 'driver_pedidu_json', 'driver_status', 'notifikasaun_loke',
    'driver_bloku', 'driver_depozitu',
    'pedidu_simu', 'pedidu_rejeita', 'pedidu_kaer', 'pedidu_remata', 'pedidu_kansela_driver', 'pedidu_multa_lunas',
    # Superadmin, Admin, Staff
    'mapa_admin', 'lista_driver', 'driver_admin_detail', 'driver_status_admin', 'driver_foun',
    'driver_edit', 'driver_aprova', 'driver_hapus', 'driver_reset_password', 'relatoriu',
    'lista_kliente', 'kliente_bloku', 'kliente_detail', 'kliente_haruka_kodigu',
    'notifikasaun_staff_json', 'notifikasaun_staff_lee',
    'lista_konta', 'konta_foun', 'konta_toggle', 'konta_reset_password', 'konta_munisipiu', 'lista_log',
    # Lokasaun administrativu & dashboard driver online (Superadmin, Admin, Staff)
    'lokasaun_lista', 'lokasaun_aumenta', 'lokasaun_hasai',
    'online_dashboard', 'online_tipu', 'online_relatoriu', 'rankin', 'owner_dashboard',
    'depozitu_lista', 'depozitu_tambah', 'transasaun_edit', 'rekap_selu', 'transasaun_hamoos', 'tarifa_km', 'tarifa_kareta', 'tarifa_kareta_tambah', 'tarifa_kareta_edit', 'tarifa_kareta_hamoos', 'tarifa_kareta_eksporta', 'tarifa_kareta_importa', 'multa_kansela', 'tempu_simu', 'kontaktu_website',
    'komisaun_tambah', 'komisaun_edit', 'komisaun_hamoos',
    'kartaun_lista', 'kartaun_imprime',
    'dadus_test', 'dadus_test_kria', 'dadus_test_hamoos', 'dadus_test_online', 'dadus_test_kliente',
    # Koin no Premiu: admin + pájina Koin driver
    'koin_admin', 'koin_konfig', 'premiu_tambah', 'premiu_edit', 'premiu_hamoos', 'premiu_responde', 'premiu_foti_admin',
    'koin_hau', 'koin_foti',
    # Komentáriu / keixa: driver haruka, Admin / Staff hatán
    'komentariu_hau', 'komentariu_foto', 'komentariu_lista', 'komentariu_detail',
    'chat_hamoos', 'driver_foto',
    'fatin_lista', 'fatin_json', 'fatin_naran_json', 'distansia_json', 'fatin_tambah', 'fatin_edit', 'fatin_hamoos',
    'aplikasaun_admin', 'aplikasaun_edit', 'aplikasaun_haruka', 'aplikasaun', 'aplikasaun_download',
}
# Ema la login bele asesu (halo la presiza login)
PUBLIKU_KLIEN = {'home', 'troka_lian', 'aplikasaun', 'aplikasaun_download',
                 'rejistu_kliente', 'tama_kliente', 'konfirma_kodigu', 'haruka_kodigu_fali',
                 'dadus_test_tama'}   # link token husi Admin (validu minutu 2, dala ida, kliente test de'it)
PUBLIKU_PAINEL = {'home', 'troka_lian', 'aplikasaun', 'aplikasaun_download', 'login', 'login_hein', 'login_hein_json', 'login_konfirma'}
# Endpoint JSON: ema la login simu 403 JSON, la redirect
NAME_JSON = {'mapa_json', 'pedidu_json', 'pedidu_kliente_json', 'driver_lokasaun', 'driver_gps_erro', 'driver_pedidu_json', 'notifikasaun_staff_json', 'notifikasaun_staff_lee',
             'chat_json', 'chat_haruka', 'chat_hamoos', 'fatin_json', 'aplikasaun_haruka', 'fatin_naran_json', 'distansia_json'}

# Media ne'ebé kliente bele haree (foto ojek de'it). Foto SIM, dokumentu = painel de'it.
MEDIA_KLIEN = ('driver/foto/', 'driver/motor/', 'driver/kareta/', 'premiu/')   # premiu/: foto premiu


def bele_haree_media(user, relativu):
    """Se mak bele loke file iha /media/. Foto ojek/motor/kareta: ema hotu ne'ebé login.
    Dokumentu pesoál (SIM, STNK, dokumentu motor): Admin/Staff ka driver na'in rasik de'it
    (driver seluk no kliente la bele, maske hatene naran file)."""
    from account.decorators import GRUPU_INTERNU, grupu_user
    if not user.is_authenticated:
        return False
    if relativu.startswith(MEDIA_KLIEN):
        return True
    if grupu_user(user) in GRUPU_INTERNU:
        return True
    driver = getattr(user, 'driver', None)
    if driver is None:
        return False
    rasik = {driver.foto_sim.name, driver.dokumentu_motor.name, driver.dokumentu_kareta.name}
    rasik.update(k.dokumentu_kareta.name for k in driver.kareta_tambahan.all())
    return relativu in (rasik - {'', None})

KOOKIE_PAINEL = ('sessionid', 'messages', 'csrftoken')

# Mode domain ida (ZONA_FIXU = 'jalur'): painel iha '/painel/', kliente iha '/'
JALUR_PAINEL = '/painel'


def zona_request(request):
    fixu = getattr(settings, 'ZONA_FIXU', '')
    if fixu in (KLIEN, PAINEL):
        return fixu
    if not getattr(settings, 'ZONA_PISAH', True):
        return PAINEL if request.META.get('HTTP_X_ZONA') == PAINEL else KLIEN
    host = request.get_host().lower()
    porta = host.rsplit(':', 1)[1] if ':' in host and not host.endswith(']') else ''
    if host.startswith(settings.PREFIX_PAINEL) or (porta and porta == settings.PORTA_PAINEL):
        return PAINEL
    return KLIEN


class ZonaKookieMiddleware:
    """Tenke iha molok SessionMiddleware. Kookie zona painel hetan naran 'painel_...' nune'e
    sesaun kliente no staff la bolu malu (kookie la hatene porta, mesmu host 'localhost')."""

    def __init__(self, get_response):
        self.get_response = get_response

    def _jalur(self, request):
        """Domain ida de'it: '/painel/...' = zona painel (hasai prefix ne'e husi path), seluk = kliente.
        Media ('/media/') la iha prefix: painel se iha kookie sesaun painel (de'it staff/driver mak iha)."""
        path = request.path_info
        if path == JALUR_PAINEL or path.startswith(JALUR_PAINEL + '/'):
            request.path_info = path[len(JALUR_PAINEL):] or '/'
            request.META['SCRIPT_NAME'] = request.META.get('SCRIPT_NAME', '').rstrip('/') + JALUR_PAINEL
            set_script_prefix(JALUR_PAINEL + '/')   # reverse()/redirect() hatama '/painel' automátiku
            return PAINEL
        if path.startswith(settings.MEDIA_URL) and 'painel_sessionid' in request.COOKIES:
            return PAINEL
        return KLIEN

    def __call__(self, request):
        prefix_lama = get_script_prefix()
        try:
            return self._proses(request)
        finally:
            set_script_prefix(prefix_lama)   # prefix thread-local la bele bocor ba request tuir mai

    def _proses(self, request):
        if getattr(settings, 'ZONA_FIXU', '') == 'jalur':
            request.zona = self._jalur(request)
        else:
            request.zona = zona_request(request)
        painel = request.zona == PAINEL and getattr(settings, 'ZONA_PISAH', True)
        if painel:
            kookie = request.COOKIES
            for naran in KOOKIE_PAINEL:
                nilai = kookie.pop(f'painel_{naran}', None)
                kookie.pop(naran, None)
                if nilai is not None:
                    kookie[naran] = nilai
        response = self.get_response(request)
        if painel:
            for naran in KOOKIE_PAINEL:
                if naran in response.cookies:
                    morsel = response.cookies.pop(naran)
                    morsel.set(f'painel_{naran}', morsel.value, morsel.coded_value)
                    response.cookies[f'painel_{naran}'] = morsel
            response['X-Robots-Tag'] = 'noindex, nofollow'
            response['Cache-Control'] = 'no-store'
        return response


class ZonaMiddleware:
    """Tenke iha depois AuthenticationMiddleware. Haree url husi zona ne'ebé loos;
    ema la login ba pájina ne'ebé presiza login -> haruka ba pájina tama zona nia."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, 'ZONA_PISAH', True):
            return self.get_response(request)
        # API aplikasaun Flutter (/api/): autentikasaun rasik ho token DRF (la uza zona/sesaun)
        if request.path_info.startswith('/api/'):
            return self.get_response(request)
        zona = request.zona
        path = request.path_info

        if path.startswith(settings.MEDIA_URL):
            return self._media(request, zona, path)
        if path.startswith(settings.STATIC_URL):
            return self.get_response(request)

        try:
            match = resolve(path)
        except Resolver404:
            return self.get_response(request)  # 404 normal

        if 'admin' in match.namespaces:
            # Django admin: painel de'it (Superadmin de'it mak bele tama, haree account/admin.py)
            if zona != PAINEL:
                raise Http404
            return self.get_response(request)

        naran = match.url_name
        bele = BELE_PAINEL if zona == PAINEL else BELE_KLIEN
        if naran not in bele:
            raise Http404

        publiku = PUBLIKU_PAINEL if zona == PAINEL else PUBLIKU_KLIEN
        if naran not in publiku and not request.user.is_authenticated:
            if naran in NAME_JSON:
                return JsonResponse({'erro': 'tenke login'}, status=403)
            if zona == PAINEL:
                # Ex: klik notifikasaun push molok login: depois login ba direta pájina ne'ebé loke (pedidu/mapa)
                from django.utils.http import urlencode
                return redirect(reverse('login') + '?' + urlencode({'next': request.get_full_path()}))
            return redirect('rejistu_kliente')
        return self.get_response(request)

    def _media(self, request, zona, path):
        relativu = path[len(settings.MEDIA_URL):]
        if zona == KLIEN and not relativu.startswith(MEDIA_KLIEN):
            raise Http404
        if not bele_haree_media(request.user, relativu):
            raise Http404
        return self.get_response(request)





