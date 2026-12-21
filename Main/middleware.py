from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import Resolver404, resolve
from django.utils import translation

from .lian import LIAN_BASE, KODIGU_DJANGO, lian_request


class LianMiddleware:
    """Ativa lian ne'ebé uza-na'in hili (husi session) ba requisisaun ida-idak."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # API aplikasaun Flutter: lian husi header 'X-Lian' (tet / id / en / pt), la uza session
        if request.path_info.startswith('/api/'):
            kodigu = request.headers.get('X-Lian', LIAN_BASE)
        else:
            kodigu = request.session.get('lian', LIAN_BASE)
        if kodigu not in KODIGU_DJANGO:
            kodigu = LIAN_BASE
        token = lian_request.set(kodigu)
        translation.activate(KODIGU_DJANGO[kodigu])
        request.LANGUAGE_CODE = kodigu
        try:
            return self.get_response(request)
        finally:
            translation.deactivate()
            lian_request.reset(token)


# Pájina ne'ebé driver bele loke molok troka password (seluk hotu: redirect ba troka password)
BELE_MOLOK_TROKA = {'troka_password', 'logout', 'login', 'troka_lian', 'aplikasaun', 'aplikasaun_download'}


def tenke_troka_password(user):
    """Driver ho password husi admin (foun ka reset) seidauk troka ba password rasik."""
    if not user.is_authenticated:
        return False
    driver = getattr(user, 'driver', None)
    return bool(driver and driver.troka_password)


class TrokaPasswordMiddleware:
    """Driver tenke troka password dahuluk: menu no butaun hotu la ativu (pájina hotu redirect ba troka password,
    endpoint JSON simu 403). Tenke iha depois AuthenticationMiddleware no MessageMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if path.startswith((settings.STATIC_URL, settings.MEDIA_URL)) or not tenke_troka_password(request.user):
            return self.get_response(request)
        try:
            naran = resolve(path).url_name
        except Resolver404:
            return self.get_response(request)
        if naran in BELE_MOLOK_TROKA:
            return self.get_response(request)
        from .zona import NAME_JSON
        if naran in NAME_JSON or naran.endswith('_json') or request.headers.get('Accept', '').startswith('application/json'):
            return JsonResponse({'erro': 'tenke troka password'}, status=403)
        return redirect('troka_password')
