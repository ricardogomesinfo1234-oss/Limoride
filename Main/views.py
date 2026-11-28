import json
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.static import serve
from django.shortcuts import render, redirect
from django.templatetags.static import static
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from django.views.decorators.http import require_POST

from account.decorators import GRUPU_INTERNU, grupu_user
from datetime import timedelta

from django.utils import timezone

from account.models import tb_log
from account.seguransa import kliente_perangkat
from .lian import LISTA_LIAN
from .zona import MEDIA_KLIEN


def home(request):
    """Kliente: mapa ojek ativu. Admin no Driver direta ba pájina servisu. Ema la login: tenke rejistu/login dahuluk."""
    painel = request.zona == 'painel'
    if not request.user.is_authenticated:
        if not painel:
            if request.session.get('konfirma_user') or request.session.get('konfirma_palsu'):
                return redirect('konfirma_kodigu')   # aplikasaun foun instala: tenke konfirma kodigu
            kliente = kliente_perangkat(request)
            if kliente:
                # Perangkat ne'e hatene kliente ona: la husu naran + email fali, kodigu de'it
                request.session['konfirma_user'] = kliente.pk
                return redirect('konfirma_kodigu')
        return redirect('login' if painel else 'rejistu_kliente')
    grupu = grupu_user(request.user)
    if painel:
        # Superadmin mós tama pájina sistema; Django admin liu husi menu ka /admin/ (login rasik)
        if grupu in GRUPU_INTERNU:
            return redirect('mapa_admin')
        if grupu == 'Driver':
            return redirect('driver_dashboard')
        # Kliente ka konta la iha grupu la bele tama painel
        logout(request)
        return redirect('login')
    if grupu != 'Kliente':
        # Staff/driver la tama aplikasaun kliente
        logout(request)
        return redirect('rejistu_kliente')
    return render(request, 'Home/home.html', {
        'tarifa_ba_deit': settings.TARIFA_BA_DEIT_PER_KM,   # ba bokin direta iha mapa (kalkula tarifa)
        'tarifa_ba_fila': settings.TARIFA_BA_FILA_PER_KM,
        'tarifa_minimu': settings.TARIFA_MINIMU,
        'tarifa_aluga': settings.TARIFA_ALUGA_LOROM,
    })


def instala_app(request):
    """Depois kliente rejistu naran + email: pájina ida de'it, instala aplikasaun (la iha menu/mapa).
    Instala hotu -> kodigu konfirmasaun (dala ida kada instalasaun) -> aplikasaun."""
    if request.user.is_authenticated:
        if grupu_user(request.user) != 'Kliente':
            return redirect('home')
    elif not (request.session.get('konfirma_user') or request.session.get('konfirma_palsu')):
        return redirect('rejistu_kliente')
    return render(request, 'Home/instala.html', {'sembunyi_menu': True})


@require_POST
def instala_ok(request):
    """Browser hatudu 'appinstalled' (aplikasaun foun instala ka instala fali): kodigu konfirmasaun presiza fali.
    Sesaun kliente hotu, depois ba pájina kodigu (kodigu haruka ba email iha ne'ebá)."""
    if request.user.is_authenticated:
        if grupu_user(request.user) != 'Kliente':
            return JsonResponse({'ba': reverse('home')})
        kliente, lian = request.user, request.session.get('lian')
        # Foin de'it konfirma kodigu (instala dahuluk, kodigu ho'o iha browser): la husu kodigu fali
        if kliente.last_login and timezone.now() - kliente.last_login < timedelta(minutes=10):
            return JsonResponse({'ba': reverse('home')})
        tb_log.rai(request, 'kliente_instala', 'Aplikasaun instala fali: husu kodigu fali', user=kliente)
        logout(request)
        # Instala fali = kodigu konfirmasaun fali. Naran + email la husu fali: perangkat hatene kliente ona
        # (kookie asina), depois logout 'home' ba pájina kodigu.
        request.session['konfirma_user'] = kliente.pk
        if lian:
            request.session['lian'] = lian
        return JsonResponse({'ba': reverse('konfirma_kodigu')})
    if request.session.get('konfirma_user') or request.session.get('konfirma_palsu'):
        return JsonResponse({'ba': reverse('konfirma_kodigu')})
    return JsonResponse({'ba': reverse('rejistu_kliente')})


def media_aman(request, path):
    """Sirvi file media ho login. Zona kliente haree foto ojek de'it; dokumentu/SIM = painel de'it.
    Produsaun (PythonAnywhere): la tau /media/ iha Static files, tenke liu iha ne'e."""
    if not request.user.is_authenticated:
        raise Http404
    if request.zona != 'painel' and not path.startswith(MEDIA_KLIEN):
        raise Http404
    return serve(request, path, document_root=settings.MEDIA_ROOT)


def troka_lian(request, kodigu):
    """Rai lian ne'ebé hili iha session, depois fila ba pájina molok."""
    if kodigu in dict(LISTA_LIAN):
        request.session['lian'] = kodigu
    tujuan = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(tujuan, allowed_hosts={request.get_host()}):
        tujuan = '/'
    return redirect(tujuan)


def manifest(request):
    """PWA: bele instala aplikasaun ne'e iha telemóvel (Add to Home screen)."""
    painel = request.zona == 'painel'
    return JsonResponse({
        'name': 'LIMORIDE Painel' if painel else 'LIMORIDE',
        'short_name': 'LR Painel' if painel else 'LIMORIDE',
        'description': 'Painel interna LIMORIDE' if painel else 'Ojek online Timor-Leste',
        'start_url': reverse('home'),   # mode jalur: '/painel/' iha painel
        'scope': reverse('home'),
        'display': 'standalone',
        'background_color': '#ffffff',                    # fundu mutin hanesan logo (splash)
        'theme_color': '#1c1c5e',                         # navy logo LIMORIDE (hanesan header)
        'icons': [
            {'src': static('ikon/ikon-192.png'), 'sizes': '192x192', 'type': 'image/png'},
            {'src': static('ikon/ikon-512.png'), 'sizes': '512x512', 'type': 'image/png'},
            {'src': static('ikon/ikon-maskable-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }, content_type='application/manifest+json')


def service_worker(request):
    """Service worker minimu (presiza atu bele instala). La rai pájina iha cache: dadus lokasaun sensivel."""
    js = (
        "self.addEventListener('install', function () { self.skipWaiting(); });\n"
        "self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });\n"
        "self.addEventListener('fetch', function () { /* hotu liuhusi rede */ });\n"
    )
    resposta = HttpResponse(js, content_type='application/javascript')
    resposta['Service-Worker-Allowed'] = '/'
    return resposta




