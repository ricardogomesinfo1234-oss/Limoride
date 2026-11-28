from django.utils import translation

from .lian import LIAN_BASE, KODIGU_DJANGO, lian_request


class LianMiddleware:
    """Ativa lian ne'ebé uza-na'in hili (husi session) ba requisisaun ida-idak."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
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
